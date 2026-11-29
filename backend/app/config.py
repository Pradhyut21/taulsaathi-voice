from dataclasses import dataclass, field
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class Config:
    database: Path = field(default_factory=lambda: Path(os.getenv("DATABASE_PATH", ROOT / "data" / "taulsaathi.sqlite")))
    static_dir: Path = field(default_factory=lambda: Path(os.getenv("STATIC_DIR", ROOT / "frontend" / "dist")))
    cache: Path = field(default_factory=lambda: Path(os.getenv("MODEL_CACHE", ROOT / "model-cache")))
    image_models: Path = field(default_factory=lambda: Path(os.getenv("IMAGE_MODELS", "/opt/taulsaathi-models")))
    model: str = field(default_factory=lambda: os.getenv("WHISPER_MODEL", "small"))
    compute: str = field(default_factory=lambda: os.getenv("WHISPER_COMPUTE_TYPE", "int8"))
    cpu_threads: int = field(default_factory=lambda: max(1, int(os.getenv("STT_CPU_THREADS", "4"))))
    use_vosk: bool = field(default_factory=lambda: os.getenv("VOSK_ENABLED", "true").lower() == "true")
    auto_download_models: bool = field(default_factory=lambda: os.getenv("AUTO_DOWNLOAD_MODELS", "false").lower() == "true")
    word_threshold: float = field(default_factory=lambda: float(os.getenv("WORD_PROB_THRESHOLD", "0.6")))
    asr_timeout: float = field(default_factory=lambda: float(os.getenv("ASR_TIMEOUT_SECONDS", "50")))
    audio_limit: int = field(default_factory=lambda: int(os.getenv("MAX_AUDIO_MB", "5")) * 1024 * 1024)
    ffmpeg: str = field(default_factory=lambda: os.getenv("FFMPEG_BIN", "ffmpeg"))
    espeak: str = field(default_factory=lambda: os.getenv("ESPEAK_BIN", "espeak-ng"))

