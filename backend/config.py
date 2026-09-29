"""Central project configuration, overridable through environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data"))
IMAGE_DIR = DATA_DIR / "images"
AUDIO_DIR = DATA_DIR / "audio"
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", DATA_DIR / "database" / "vision_assistive.db"))
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", str(8 * 1024 * 1024)))
MAX_IMAGE_WIDTH = int(os.getenv("MAX_IMAGE_WIDTH", "1280"))
MAX_IMAGE_HEIGHT = int(os.getenv("MAX_IMAGE_HEIGHT", "960"))
OCR_LANGUAGE = os.getenv("OCR_LANGUAGE", "por+eng")
TTS_VOICE = os.getenv("TTS_VOICE", "pt-BR-AntonioNeural")
OCR_COOLDOWN = int(os.getenv("OCR_COOLDOWN", "30"))
IMAGE_RETENTION_HOURS = int(os.getenv("IMAGE_RETENTION_HOURS", "24"))
ANALYSIS_INTERVAL = float(os.getenv("ANALYSIS_INTERVAL", "1.0"))

for directory in (IMAGE_DIR, AUDIO_DIR, DATABASE_PATH.parent):
    directory.mkdir(parents=True, exist_ok=True)
