import asyncio
import logging
import subprocess
import uuid
from backend.config import AUDIO_DIR, ESPEAK_VOICE

log = logging.getLogger(__name__)


def _synthesize(text: str, speed: float, path) -> None:
    wav_path = path.with_suffix(".wav")
    words_per_minute = round(175 * max(0.6, min(2.0, speed)))
    try:
        subprocess.run(
            ["espeak-ng", "-v", ESPEAK_VOICE, "-s", str(words_per_minute), "-w", str(wav_path), text],
            check=True, capture_output=True, timeout=30,
        )
        subprocess.run(
            ["lame", "--silent", "-m", "m", "-b", "64", str(wav_path), str(path)],
            check=True, capture_output=True, timeout=30,
        )
        if not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError("O sintetizador não gerou um MP3 válido.")
    finally:
        wav_path.unlink(missing_ok=True)


async def text_to_speech(text: str, speed: float = 1.0) -> str:
    """Synthesize speech locally with Brazilian Portuguese eSpeak NG."""
    text = text.strip()
    if not text:
        return ""
    path = AUDIO_DIR / f"{uuid.uuid4().hex}.mp3"
    try:
        await asyncio.to_thread(_synthesize, text, speed, path)
    except Exception as exc:
        log.exception("Falha na síntese local com eSpeak NG: %s", exc)
        path.unlink(missing_ok=True)
        return ""
    return str(path)
