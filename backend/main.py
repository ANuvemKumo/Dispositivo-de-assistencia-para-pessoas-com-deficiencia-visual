import logging
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.api.models import AnalysisResult
from backend.audio.tts import text_to_speech
from backend.config import AUDIO_DIR, IMAGE_DIR, IMAGE_RETENTION_HOURS, MAX_UPLOAD_BYTES, OCR_COOLDOWN
from backend.database.database import history, initialize, save_analysis
from backend.services.analysis_service import analyze
from backend.vision.image_processor import decode_image, encode_jpeg

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)
app = FastAPI(title="Visão Ativa API", version="1.0.0", description="API do protótipo de visão assistiva")
_latest: dict | None = None
_last_ocr: tuple[str, float] = ("", 0.0)


@app.on_event("startup")
def startup() -> None:
    initialize()
    cutoff = time.time() - IMAGE_RETENTION_HOURS * 3600
    for path in IMAGE_DIR.glob("*.*"):
        try:
            if path.stat().st_mtime < cutoff: path.unlink()
        except OSError as exc:
            log.warning("Não foi possível remover %s: %s", path.name, exc)


@app.get("/api/health")
def health():
    return {"status": "ok", "backend_connected": True, "latest_frame": bool(_latest)}


@app.post("/api/frame", response_model=AnalysisResult)
async def receive_frame(file: UploadFile = File(...)):
    global _latest, _last_ocr
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(415, "Envie uma imagem JPEG, PNG ou WebP.")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Imagem excede o limite de tamanho.")
    started = time.perf_counter()
    try: image = decode_image(data)
    except ValueError as exc: raise HTTPException(400, str(exc)) from exc
    image_id = uuid.uuid4().hex
    original_path = IMAGE_DIR / f"{image_id}.jpg"
    processed_path = IMAGE_DIR / f"{image_id}_processed.jpg"
    original_path.write_bytes(encode_jpeg(image))
    result, processed = analyze(image)
    processed_path.write_bytes(encode_jpeg(processed))
    result["timestamp"] = datetime.now(timezone.utc).isoformat()
    result["processing_ms"] = round((time.perf_counter() - started) * 1000, 1)
    result["image_url"] = f"/api/images/{original_path.name}"
    result["processed_image_url"] = f"/api/images/{processed_path.name}"
    text_key = result["message"].casefold()
    audio_path = ""
    if result["message"] and (text_key != _last_ocr[0] or time.monotonic() - _last_ocr[1] > OCR_COOLDOWN):
        audio_path = await text_to_speech(result["message"])
        _last_ocr = (text_key, time.monotonic())
    result["audio_url"] = f"/api/audio/{Path(audio_path).name}" if audio_path else None
    save_analysis(result, str(original_path), str(processed_path), audio_path or None)
    _latest = result
    log.info("Análise concluída: %s", result["message"])
    return result


@app.get("/api/frame/latest")
def latest_frame():
    if not _latest: raise HTTPException(404, "Ainda não há imagem recebida.")
    return FileResponse(_latest["image_url"].replace("/api/images/", str(IMAGE_DIR) + "/"))


@app.get("/api/images/{name}")
def image_file(name: str):
    if Path(name).name != name: raise HTTPException(400, "Nome de arquivo inválido.")
    path = IMAGE_DIR / name
    if not path.is_file(): raise HTTPException(404, "Imagem não encontrada.")
    return FileResponse(path)


@app.get("/api/audio/{name}")
def audio_file(name: str):
    if Path(name).name != name: raise HTTPException(400, "Nome de arquivo inválido.")
    path = AUDIO_DIR / name
    if not path.is_file(): raise HTTPException(404, "Áudio não encontrado.")
    return FileResponse(path, media_type="audio/mpeg")


@app.post("/api/analyze", response_model=AnalysisResult)
async def analyze_upload(file: UploadFile = File(...)):
    return await receive_frame(file)


@app.get("/api/results/latest")
def latest_result():
    if not _latest: raise HTTPException(404, "Ainda não há resultado.")
    return _latest


@app.get("/api/history")
def get_history(limit: int = 20):
    return history(max(1, min(limit, 100)))


@app.get("/api/settings")
def settings():
    from backend.config import DEBUG, MAX_IMAGE_HEIGHT, MAX_IMAGE_WIDTH
    return {"debug": DEBUG, "max_image_width": MAX_IMAGE_WIDTH, "max_image_height": MAX_IMAGE_HEIGHT}
