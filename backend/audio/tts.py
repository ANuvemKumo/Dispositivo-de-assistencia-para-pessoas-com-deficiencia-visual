import asyncio
import logging
import re
import threading
import uuid
import wave

import numpy as np

from backend.config import AUDIO_DIR, KOKORO_MODEL_PATH, KOKORO_VOICE, KOKORO_VOICES_PATH

log = logging.getLogger(__name__)
_kokoro = None
_g2p = None
_model_lock = threading.Lock()
_init_lock = threading.Lock()


def _get_synthesizer():
    global _kokoro, _g2p
    if _kokoro is None:
        with _init_lock:
            if _kokoro is None:
                if not KOKORO_MODEL_PATH.is_file() or not KOKORO_VOICES_PATH.is_file():
                    raise FileNotFoundError("Os arquivos do modelo Kokoro não estão disponíveis na imagem.")
                from kokoro_onnx import Kokoro
                from misaki.espeak import EspeakG2P

                _kokoro = Kokoro(str(KOKORO_MODEL_PATH), str(KOKORO_VOICES_PATH))
                _g2p = EspeakG2P(language="pt-br")
    return _kokoro, _g2p


def _synthesize(text: str, speed: float, path) -> None:
    kokoro, g2p = _get_synthesizer()
    chunks = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]
    if not chunks:
        chunks = [text]
    audio_parts = []
    with _model_lock:
        for chunk in chunks:
            phonemes, _ = g2p(chunk)
            if not phonemes:
                continue
            audio, sample_rate = kokoro.create(
                phonemes,
                KOKORO_VOICE,
                speed=max(0.5, min(2.0, float(speed))),
                is_phonemes=True,
            )
            if sample_rate != 24000:
                raise RuntimeError(f"Taxa de amostragem inesperada do Kokoro: {sample_rate} Hz.")
            audio_parts.append(np.asarray(audio, dtype=np.float32).reshape(-1))
    if not audio_parts:
        raise RuntimeError("O Kokoro não gerou áudio para o texto recebido.")

    samples = np.concatenate(audio_parts)
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(24000)
        output.writeframes(pcm.tobytes())
    if not path.is_file() or path.stat().st_size <= 44:
        raise RuntimeError("O Kokoro não gerou um WAV válido.")


async def text_to_speech(text: str, speed: float = 1.0) -> str:
    """Synthesize Brazilian Portuguese speech locally with Kokoro."""
    text = text.strip()
    if not text:
        return ""
    path = AUDIO_DIR / f"{uuid.uuid4().hex}.wav"
    try:
        await asyncio.to_thread(_synthesize, text, speed, path)
    except Exception as exc:
        log.exception("Falha na síntese local com Kokoro: %s", exc)
        path.unlink(missing_ok=True)
        return ""
    return str(path)
