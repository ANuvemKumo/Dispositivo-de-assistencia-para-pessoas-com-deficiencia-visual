"""Edge TTS with a lightweight local eSpeak NG fallback."""
import asyncio
import logging
import subprocess
import uuid

import edge_tts

from backend.config import AUDIO_DIR, EDGE_TTS_VOICE, ESPEAK_VOICE

log = logging.getLogger(__name__)


def _synthesize(text: str, speed: float, path) -> None:
    rate = round(175 * max(0.6, min(2.0, float(speed))))
    subprocess.run(
        ["espeak-ng", "-v", ESPEAK_VOICE, "-s", str(rate), "-w", str(path), "--", text],
        check=True,
        capture_output=True,
        text=True,
        timeout=40,
    )
    if not path.is_file() or path.stat().st_size <= 44:
        raise RuntimeError("eSpeak NG não gerou um WAV válido.")


async def text_to_speech(text: str, speed: float = 1.0) -> str:
    """Prefer natural Brazilian Portuguese Edge TTS, falling back to local eSpeak."""
    text = text.strip()
    if not text:
        return ""
    path = AUDIO_DIR / f"{uuid.uuid4().hex}.mp3"
    try:
        rate_percent = round((max(0.6, min(2.0, float(speed))) - 1.0) * 100)
        communicate = edge_tts.Communicate(
            text,
            voice=EDGE_TTS_VOICE,
            rate=f"{rate_percent:+d}%",
            connect_timeout=8,
            receive_timeout=20,
        )
        async with asyncio.timeout(30):
            await communicate.save(str(path))
        if not path.is_file() or path.stat().st_size <= 128:
            raise RuntimeError("Edge-TTS não gerou um MP3 válido.")
        log.info("Áudio sintetizado com Edge-TTS (%s).", EDGE_TTS_VOICE)
        return str(path)
    except Exception as exc:
        # Avoid logging the exception itself: Edge-TTS errors may include its
        # request URL and query parameters. Keep a local voice available offline.
        http_status = getattr(exc, "status", None)
        status_detail = f", HTTP {http_status}" if http_status else ""
        log.warning(
            "Edge-TTS falhou (%s%s); usando eSpeak NG local.",
            type(exc).__name__, status_detail,
        )
        path.unlink(missing_ok=True)

    fallback_path = AUDIO_DIR / f"{uuid.uuid4().hex}.wav"
    try:
        await asyncio.to_thread(_synthesize, text, speed, fallback_path)
    except Exception as exc:
        log.warning("Falha no fallback eSpeak NG (%s).", type(exc).__name__)
        fallback_path.unlink(missing_ok=True)
        return ""
    return str(fallback_path)
