"""Create synthetic samples with the same local TTS that the app uses."""
from io import BytesIO
from pathlib import Path
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.config import Config  # noqa: E402
from backend.app.speech import Speech  # noqa: E402

FIXTURES = {
    "en-paper": ("en", "Paper twenty five kilos. Container two kilos. Rate twenty rupees."),
    "en-correction": ("en", "No. Rate eighteen rupees, not twenty."),
    "en-rate-eighteen": ("en", "Eighteen rupees per kilogram."),
    "en-rate-digits": ("en", "One. Eight."),
    "en-confirm": ("en", "Yes, confirm."),
    "hi-plastic": ("hi", "प्लास्टिक पंद्रह किलो। डिब्बा एक किलो। भाव तीस रुपये।"),
    "kn-paper": ("kn", "ಕಾಗದ ಇಪ್ಪತ್ತೈದು ಕಿಲೋ. ಡಬ್ಬಾ ಎರಡು ಕಿಲೋ. ದರ ಇಪ್ಪತ್ತು ರೂಪಾಯಿ."),
}

speech = Speech(Config())
root = Path(__file__).resolve().parents[1] / "fixtures" / "audio"
root.mkdir(parents=True, exist_ok=True)
for filename, (language, text) in FIXTURES.items():
    audio = speech.speak(text, language, 151)
    with wave.open(BytesIO(audio)) as source, wave.open(str(root / (filename + ".wav")), "wb") as target:
        target.setparams(source.getparams())
        target.writeframes(source.readframes(source.getnframes()))

