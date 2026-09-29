import logging
import uuid
from pathlib import Path
import edge_tts
from backend.config import AUDIO_DIR, TTS_VOICE

log = logging.getLogger(__name__)


async def text_to_speech(text: str) -> str:
    path = AUDIO_DIR / f"{uuid.uuid4().hex}.mp3"
    try:
        await edge_tts.Communicate(text, TTS_VOICE).save(str(path))
    except Exception as exc:
        log.warning("Edge-TTS indisponível: %s", exc)
        return ""
    return str(path)
