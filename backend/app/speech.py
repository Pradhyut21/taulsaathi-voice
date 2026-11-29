from array import array
from dataclasses import dataclass, field as list_field
import json
import logging
import math
import shutil
import subprocess
import sys
from threading import Lock, Thread
from time import sleep

from .config import Config, ROOT
from .parser import FIELDS, NUMERIC_FIELDS, NUMBER, digit, parse, tokens
from .store import Problem

SAMPLE_RATE = 16000
MAX_SECONDS = 16
LOGGER = logging.getLogger(__name__)
VERIFIERS = {"en": "vosk-model-small-en-in-0.4", "hi": "vosk-model-small-hi-0.22"}
PRIMARY_FILES = ("model.bin", "tokenizer.json", "config.json")
VERIFIER_FILES = ("am/final.mdl", "graph/Gr.fst", "graph/HCLr.fst")
INSTALLABLE_MODELS = {"small", "base", "kannada"}
HOTWORDS = {
    "en": "paper plastic iron glass copper aluminium cardboard gross container tare kilogram grams rate rupees paise "
          "zero one two fifteen eighteen twenty twenty-five thirty fifty hundred",
    "hi": "paper plastic kilo rate डिब्बा वजन किलो ग्राम भाव रुपये पैसे कागज प्लास्टिक लोहा काँच "
          "शून्य एक दो पंद्रह अठारह बीस पच्चीस तीस चालीस पचास सौ dhai tees chalis rupaye",
    "kn": "paper plastic kilo rate ಕಾಗದ ಪ್ಲಾಸ್ಟಿಕ್ ಕಬ್ಬಿಣ ಗಾಜು ಒಟ್ಟು ಡಬ್ಬಾ ಕಿಲೋ ಗ್ರಾಂ ದರ ರೂಪಾಯಿ ಪೈಸೆ "
          "ಸೊನ್ನೆ ಒಂದು ಎರಡು ಹದಿನೈದು ಹದಿನೆಂಟು ಇಪ್ಪತ್ತು ಇಪ್ಪತ್ತೈದು ಮೂವತ್ತು ಐವತ್ತು ನೂರು rupayi",
}
GRAMMAR = {
    "en": ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "zero", "ten", "eleven",
           "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
           "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety", "hundred", "point",
           "kilograms", "kilo", "grams", "rupees", "rate", "weight", "gross", "container", "box",
           "paper", "plastic", "iron", "glass", "copper", "aluminium", "cardboard", "no container", "[unk]"],
    "hi": ["एक", "दो", "तीन", "चार", "पाँच", "छह", "सात", "आठ", "नौ", "शून्य", "दस", "ग्यारह",
           "बारह", "तेरह", "चौदह", "पंद्रह", "सोलह", "सत्रह", "अठारह", "उन्नीस", "बीस", "पच्चीस", "तीस",
           "चालीस", "पचास", "साठ", "सत्तर", "अस्सी", "नब्बे", "सौ", "किलो", "ग्राम", "रुपये", "पैसा",
           "वजन", "कुल", "डब्बा", "डिब्बा", "भाव", "रेट", "कागज", "प्लास्टिक", "लोहा", "काँच", "[unk]"],
}


class AudioIssue(Exception):
    def __init__(self, kind: str):
        self.kind = kind


@dataclass
class Recognition:
    text: str
    words: list[tuple[str, float]] = list_field(default_factory=list)
    second: str = ""
    verifier: str = "unavailable"


def decode(data: bytes, command: str, *, validate: bool = True) -> tuple[bytes, array]:
    try:
        process = subprocess.run(
            [command, "-nostdin", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "pipe",
             "-i", "pipe:0", "-map", "0:a:0", "-t", str(MAX_SECONDS + 1), "-ac", "1", "-ar", str(SAMPLE_RATE),
             "-f", "s16le", "pipe:1"],
            input=data, capture_output=True, timeout=12, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise AudioIssue("audio") from None
    if process.returncode or not process.stdout or len(process.stdout) > MAX_SECONDS * SAMPLE_RATE * 2:
        raise AudioIssue("audio")
    samples = array("h", process.stdout)
    if validate:
        if len(samples) < SAMPLE_RATE // 8:
            raise AudioIssue("silence")
        peak = max(abs(value) for value in samples)
        if peak < 125:
            raise AudioIssue("silence")
        chunks = [samples[i:i + 800] for i in range(0, len(samples), 800)]
        best_rms = max(math.sqrt(sum(s * s for s in chunk) / len(chunk)) for chunk in chunks)
        if best_rms < 190:
            raise AudioIssue("quiet")
        if sum(abs(value) >= 32750 for value in samples) / len(samples) > 0.015:
            raise AudioIssue("clipped")
    return process.stdout, samples


class Speech:
    def __init__(self, config: Config):
        self.config = config
        self.primary = None
        self.verifiers: dict = {}
        self.gate = Lock()
        self.status = "missing"
        self.verifier_status = {code: "missing" if config.use_vosk else "disabled" for code in VERIFIERS}
        self.espeak = shutil.which(config.espeak)
        self.ffmpeg = shutil.which(config.ffmpeg)

    def find(self, name: str, required: tuple[str, ...]):
        for root in (self.config.cache, self.config.image_models):
            path = root / name
            if all((path / file).is_file() for file in required):
                return path
        return None

    def start(self):
        if not self.ffmpeg:
            self.status = "error"
            return
        if self.status in {"loading", "downloading", "ready"}:
            return
        model = self.find(self.config.model, PRIMARY_FILES)
        if model:
            self.status = "loading"
        elif self.config.auto_download_models and self.config.model in INSTALLABLE_MODELS:
            self.status = "downloading"
        else:
            return
        Thread(target=self._prepare, args=(model,), daemon=True, name="local-speech-models").start()

    def _download(self, *args):
        command = [sys.executable, str(ROOT / "scripts" / "download-model.py"), "--cache", str(self.config.cache), *args]
        for attempt in range(2):
            if attempt:
                sleep(12)
            try:
                subprocess.run(command, timeout=1200, check=True)
                return
            except (OSError, subprocess.SubprocessError) as error:
                LOGGER.warning("Model download attempt %s failed: %s", attempt + 1, error)

    def _prepare(self, path):
        if not path:
            option = ["--kannada"] if self.config.model == "kannada" else ["--model", self.config.model]
            self._download(*option)
            path = self.find(self.config.model, PRIMARY_FILES)
            if not path:
                self.status = "missing"
                return
            self.status = "loading"
        self._load(path)

    def _load(self, path):
        try:
            from faster_whisper import WhisperModel
            self.primary = WhisperModel(str(path), device="cpu", compute_type=self.config.compute,
                                        cpu_threads=self.config.cpu_threads, local_files_only=True)
        except Exception:
            LOGGER.exception("Could not initialize the local speech model %s", self.config.model)
            self.status = "error"
            return
        if not self.config.use_vosk:
            self.status = "ready"
            return
        try:
            from vosk import Model, SetLogLevel
            SetLogLevel(-1)
        except (ImportError, OSError):
            self.verifier_status = dict.fromkeys(VERIFIERS, "error")
            self.status = "ready"
            return
        missing = [code for code, name in VERIFIERS.items() if not self.find(name, VERIFIER_FILES)]
        for code in VERIFIERS:
            self.verifier_status[code] = "missing" if code in missing else "loading"
        if missing and self.config.auto_download_models:
            for code in missing:
                self.verifier_status[code] = "downloading"
        self.status = "ready"
        self._load_verifiers(Model, [code for code in VERIFIERS if code not in missing])
        if missing and self.config.auto_download_models:
            self._download("--vosk-only")
            self._load_verifiers(Model, missing)

    def _load_verifiers(self, model_type, codes):
        for code in codes:
            model = self.find(VERIFIERS[code], VERIFIER_FILES)
            if not model:
                self.verifier_status[code] = "missing"
                continue
            self.verifier_status[code] = "loading"
            try:
                self.verifiers[code] = model_type(str(model))
                self.verifier_status[code] = "ready"
            except Exception:
                LOGGER.exception("Could not initialize the local Vosk model for %s", code)
                self.verifier_status[code] = "error"

    def capabilities(self):
        return {
            "stt": {"provider": "faster-whisper", "model": self.config.model, "location": "local", "status": self.status,
                    "recovery": "docker compose exec app python scripts/download-model.py --vosk && docker compose restart app"},
            "verifier": {"provider": "Vosk", "languages": {**self.verifier_status, "kn": "single-engine"}},
            "tts": {"provider": "eSpeak NG" if self.espeak else "Browser voice", "status": "ready" if self.espeak else "browser",
                    "location": "local" if self.espeak else "browser-dependent"},
            "version": "1.0.0",
        }

    def recognize(self, data: bytes, locale: str, active: str | None, *, verify: bool = True) -> Recognition:
        if self.status != "ready" or self.primary is None or not self.ffmpeg:
            raise Problem(503, "SPEECH_UNAVAILABLE", "Local speech is still unavailable.",
                          "Check model status or use the guided demo.")
        if not self.gate.acquire(blocking=False):
            raise Problem(503, "SPEECH_BUSY", "Speech processing is busy.", "Wait briefly and try again.")
        try:
            pcm, samples = decode(data, self.ffmpeg)
            import numpy as np
            audio = np.asarray(samples, dtype=np.float32) / 32768.0
            try:
                segments, _ = self.primary.transcribe(
                    audio, language=locale, task="transcribe", vad_filter=True, beam_size=3,
                    temperature=0.0, hotwords=HOTWORDS.get(locale, HOTWORDS["en"]),
                    word_timestamps=True, condition_on_previous_text=False, max_new_tokens=96,
                    vad_parameters={"min_silence_duration_ms": 500},
                )
                output = list(segments)
            except RuntimeError as error:
                if any(marker in str(error).casefold() for marker in ("allocat", "memory", "bad_alloc")):
                    raise Problem(503, "SPEECH_MEMORY", "The local speech model ran out of memory.",
                                  "Close memory-heavy apps or try the smaller base model.") from None
                raise
            text = " ".join(segment.text.strip() for segment in output).strip()
            if not text:
                raise AudioIssue("silence")
            words = [(token, item.probability) for segment in output for item in segment.words or []
                     for token in tokens(item.word)]
            verifier = "not-used" if not verify else "unavailable"
            second = ""
            if verify and locale in VERIFIERS and parse(text, active).intent in {"provide", "correct"}:
                model = self.verifiers.get(locale)
                if model:
                    try:
                        from vosk import KaldiRecognizer
                        recognizer = KaldiRecognizer(model, SAMPLE_RATE, json.dumps(GRAMMAR[locale], ensure_ascii=False))
                        recognizer.AcceptWaveform(pcm)
                        second = json.loads(recognizer.FinalResult()).get("text", "")
                        verifier = "applied" if active in NUMERIC_FIELDS else "full-utterance"
                    except (RuntimeError, ValueError):
                        verifier = "error"
            return Recognition(text, words, second.replace("[unk]", " "), verifier)
        finally:
            self.gate.release()

    def speak(self, text: str, locale: str, speed: int) -> bytes:
        if not self.espeak:
            raise Problem(503, "TTS_UNAVAILABLE", "Server voice is unavailable.", "Select an installed browser voice.")
        try:
            result = subprocess.run(
                [self.espeak, "-b", "1", "-v", locale, "-s", str(speed), "--stdout", "--stdin"],
                input=text.encode("utf-8"), capture_output=True, timeout=10, check=True,
            )
        except (OSError, subprocess.SubprocessError):
            raise Problem(503, "TTS_UNAVAILABLE", "The local voice could not play this line.") from None
        if len(result.stdout) < 44:
            raise Problem(503, "TTS_UNAVAILABLE", "The local voice returned no audio.")
        return result.stdout


def digit_count(spans: list[str]) -> int:
    # A decoder that hears only "one" did not provide a full alternative for "one eight".
    words = " ".join(spans).split()
    return sum(len(word.replace(".", "")) if NUMBER.fullmatch(word) else int(digit(word) is not None)
               for word in words)


def compare(recognition: Recognition, active: str | None, digits_mode: bool, threshold: float) -> tuple[dict, dict]:
    primary = parse(recognition.text, active, digits_mode=digits_mode)
    if primary.intent == "confirm" and any(confidence < threshold for _, confidence in recognition.words):
        return {"verifier": "uncertain-confirmation"}, {}
    if primary.intent in {"confirm", "repeat", "cancel", "reject"}:
        return {"verifier": "not-needed"}, {}
    second = parse(recognition.second, active, digits_mode=digits_mode)
    outcomes: dict = {"verifier": recognition.verifier}
    forced: dict = {}
    for field in FIELDS:
        value = primary.values.get(field)
        if value is None:
            continue
        spans = {word for span in primary.spans.get(field, []) for word in span.split()}
        weak = any(word in spans and confidence < threshold for word, confidence in recognition.words)
        other = second.values.get(field)
        targeted = field == active and recognition.verifier == "applied"
        mapped = (recognition.verifier == "full-utterance" and other is not None and
                  field in NUMERIC_FIELDS and primary.units.get(field) == second.units.get(field) and
                  (field != "gross" or ("material" in second.values and "tare" in second.values)))
        if targeted or mapped:
            if (digits_mode and other is not None and other != value
                    and digit_count(second.spans.get(field, [])) < digit_count(primary.spans.get(field, []))):
                other = None
            if other is not None and other != value and field not in second.issues:
                forced[field] = {"reason": "conflict", "values": [value, other]}
                outcomes[field] = "disagreement"
            elif other is None or field in second.issues:
                if not digits_mode:
                    forced[field] = {"reason": "single"}
                outcomes[field] = "digit-readback" if digits_mode else "single-candidate"
            else:
                outcomes[field] = "agreement"
        if weak and field not in forced:
            forced[field] = {"reason": "weak"}
            outcomes[field] = "weak-primary"
    return outcomes, forced

