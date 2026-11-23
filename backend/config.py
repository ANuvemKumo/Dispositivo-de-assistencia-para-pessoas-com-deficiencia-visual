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
KOKORO_VOICE = os.getenv("KOKORO_VOICE", "pf_dora")
KOKORO_MODEL_PATH = Path(os.getenv("KOKORO_MODEL_PATH", "/app/models/kokoro-v1.0.int8.onnx"))
KOKORO_VOICES_PATH = Path(os.getenv("KOKORO_VOICES_PATH", "/app/models/voices-v1.0.bin"))
OCR_COOLDOWN = int(os.getenv("OCR_COOLDOWN", "30"))
IMAGE_RETENTION_HOURS = int(os.getenv("IMAGE_RETENTION_HOURS", "24"))
ANALYSIS_INTERVAL = float(os.getenv("ANALYSIS_INTERVAL", "1.0"))
R2_ACCOUNT_ID = os.getenv("R2_ACCOUNT_ID", "")
R2_ACCESS_KEY_ID = os.getenv("R2_ACCESS_KEY_ID", "")
R2_SECRET_ACCESS_KEY = os.getenv("R2_SECRET_ACCESS_KEY", "")
R2_BUCKET = os.getenv("R2_BUCKET", "faces")
R2_IMAGE_BUCKET = os.getenv("R2_IMAGE_BUCKET", "")
_r2_faces_prefix = os.getenv("R2_FACES_PREFIX", "").strip("/")
R2_FACES_PREFIX = f"{_r2_faces_prefix}/" if _r2_faces_prefix else ""
R2_ENDPOINT_URL = os.getenv("R2_ENDPOINT_URL", "") or (
    f"https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com" if R2_ACCOUNT_ID else ""
)
R2_CONFIGURED = all((R2_ENDPOINT_URL, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET))
FACE_DATABASE_SOURCE = os.getenv("FACE_DATABASE_SOURCE", "auto").lower()
if FACE_DATABASE_SOURCE not in {"auto", "local", "r2"}:
    raise ValueError("FACE_DATABASE_SOURCE deve ser auto, local ou r2.")
if FACE_DATABASE_SOURCE == "r2" and not R2_CONFIGURED:
    raise RuntimeError("FACE_DATABASE_SOURCE=r2 exige as credenciais do Cloudflare R2.")
IMAGE_STORAGE_MODE = os.getenv("IMAGE_STORAGE", "local").lower()
if IMAGE_STORAGE_MODE not in {"auto", "local", "r2"}:
    raise ValueError("IMAGE_STORAGE deve ser auto, local ou r2.")
if IMAGE_STORAGE_MODE == "r2" and not (R2_CONFIGURED and R2_IMAGE_BUCKET):
    raise RuntimeError(
        "IMAGE_STORAGE=r2 exige credenciais R2 e R2_IMAGE_BUCKET separado da galeria facial."
    )

for directory in (IMAGE_DIR, AUDIO_DIR, DATABASE_PATH.parent):
    directory.mkdir(parents=True, exist_ok=True)
