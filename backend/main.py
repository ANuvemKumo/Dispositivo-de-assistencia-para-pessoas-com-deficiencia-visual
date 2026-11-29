import asyncio
import base64
import logging
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
import cv2

from backend.api.models import AnalysisResult, SpeechRequest
from backend.audio.tts import text_to_speech
from backend.config import AUDIO_DIR, DATA_DIR, FACE_DATABASE_SOURCE, IMAGE_DIR, IMAGE_RETENTION_HOURS, MAX_UPLOAD_BYTES, R2_CONFIGURED
from backend.database.database import history, initialize, save_analysis
from backend.services.analysis_service import analyze
from backend.services.face_database import sync_face_database
from backend.services.image_storage import is_remote as images_use_r2, prune_images_before, read_image, save_image
from backend.vision.face_recognizer import FaceRecognizer
from backend.vision.image_processor import decode_image, encode_jpeg
from backend.vision.ocr_processor import filter_portuguese_text

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)
app = FastAPI(title="Visão Ativa API", version="1.0.0", description="API do protótipo de visão assistiva")
_latest: dict | None = None
_face_recognizer: FaceRecognizer | None = None


@app.on_event("startup")
def startup() -> None:
    global _face_recognizer
    initialize()
    cutoff = time.time() - IMAGE_RETENTION_HOURS * 3600
    for path in IMAGE_DIR.glob("*.*"):
        try:
            if path.stat().st_mtime < cutoff: path.unlink()
        except OSError as exc:
            log.warning("Não foi possível remover %s: %s", path.name, exc)
    if images_use_r2():
        try:
            prune_images_before(datetime.fromtimestamp(cutoff, timezone.utc))
        except Exception:
            log.exception("Falha ao aplicar retenção de imagens no Cloudflare R2")
    use_r2_faces = FACE_DATABASE_SOURCE == "r2" or (
        FACE_DATABASE_SOURCE == "auto" and R2_CONFIGURED
    )
    face_directory = DATA_DIR / ("faces-r2-cache" if use_r2_faces else "faces")
    try:
        if use_r2_faces:
            count = sync_face_database(face_directory)
            log.info("Fotos de referência sincronizadas do R2: %d", count)
        _face_recognizer = FaceRecognizer(face_directory)
        log.info("Reconhecimento facial pronto: %d referência(s)", len(_face_recognizer.encodings))
    except Exception:
        _face_recognizer = None
        if FACE_DATABASE_SOURCE == "r2":
            raise
        log.exception("Banco facial indisponível; o backend continuará apenas detectando rostos")


@app.get("/api/health")
def health():
    return {"status": "ok", "backend_connected": True, "latest_frame": bool(_latest),
            "face_database_loaded": _face_recognizer is not None}


def analyze_with_identities(image):
    result, processed = analyze(image)
    identities = _face_recognizer.recognize(image) if _face_recognizer else []
    result["identities"] = [
        {"name": item["name"], "box": list(item["box"]), "distance": item["distance"]}
        for item in identities
    ]
    for item in identities:
        left, top, right, bottom = item["box"]
        name = item["name"]
        color = (0, 0, 255) if name == "Desconhecido" else (0, 200, 0)
        cv2.rectangle(processed, (left, top), (right, bottom), color, 2)
        cv2.putText(processed, name, (left, max(top - 10, 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    return result, processed


async def read_uploaded_image(file: UploadFile) -> bytes:
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(415, "Envie uma imagem JPEG, PNG ou WebP.")
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Imagem excede o limite de tamanho.")
    return data


@app.post("/api/analyze-image")
async def analyze_test_image(file: UploadFile = File(...), filter_text: bool = False):
    """Analyze a user-selected test image without changing the live camera result."""
    data = await read_uploaded_image(file)
    started = time.perf_counter()
    try:
        image = decode_image(data)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    result, processed = await asyncio.to_thread(analyze_with_identities, image)
    if filter_text:
        result["text_detected"] = filter_portuguese_text(result["text_detected"])
        _update_analysis_message(result)
    result["timestamp"] = datetime.now(timezone.utc).isoformat()
    result["processing_ms"] = round((time.perf_counter() - started) * 1000, 1)
    result["processed_image_base64"] = base64.b64encode(encode_jpeg(processed)).decode("ascii")
    return result


@app.post("/api/frame", response_model=AnalysisResult)
async def receive_frame(file: UploadFile = File(...)):
    global _latest
    data = await read_uploaded_image(file)
    started = time.perf_counter()
    try: image = decode_image(data)
    except ValueError as exc: raise HTTPException(400, str(exc)) from exc
    image_id = uuid.uuid4().hex
    original_name = f"{image_id}.jpg"
    processed_name = f"{image_id}_processed.jpg"
    original_bytes = encode_jpeg(image)
    save_image(original_name, original_bytes)
    result, processed = await asyncio.to_thread(analyze_with_identities, image)
    processed_bytes = encode_jpeg(processed)
    save_image(processed_name, processed_bytes)
    result["timestamp"] = datetime.now(timezone.utc).isoformat()
    result["processing_ms"] = round((time.perf_counter() - started) * 1000, 1)
    result["image_url"] = f"/api/images/{original_name}"
    result["processed_image_url"] = f"/api/images/{processed_name}"
    # The APK requests speech only when the recognized phrase changes. Do not
    # synthesize audio in the camera POST path: the APK requests speech only
    # when recognized content changes, keeping audio work off camera uploads.
    audio_path = None
    result["audio_url"] = None
    save_analysis(result, original_name if images_use_r2() else str(IMAGE_DIR / original_name),
                  processed_name if images_use_r2() else str(IMAGE_DIR / processed_name), audio_path)
    _latest = result
    log.info("Análise concluída: %s", result["message"])
    return result


@app.get("/api/frame/latest")
def latest_frame():
    if not _latest: raise HTTPException(404, "Ainda não há imagem recebida.")
    return image_file(_latest["image_url"].rsplit("/", 1)[-1])


@app.get("/api/images/{name}")
def image_file(name: str):
    if Path(name).name != name: raise HTTPException(400, "Nome de arquivo inválido.")
    try:
        data = read_image(name)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Imagem não encontrada.") from exc
    except Exception as exc:
        log.exception("Falha ao obter imagem %s", name)
        raise HTTPException(503, "Armazenamento de imagens indisponível.") from exc
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=3600"})


@app.get("/api/device/wifi-setup", response_class=HTMLResponse)
def wifi_setup_page():
    return FileResponse(Path(__file__).parent / "static" / "wifi_setup.html", media_type="text/html")


@app.get("/api/audio/{name}")
def audio_file(name: str):
    if Path(name).name != name: raise HTTPException(400, "Nome de arquivo inválido.")
    path = AUDIO_DIR / name
    if not path.is_file(): raise HTTPException(404, "Áudio não encontrado.")
    media_type = "audio/wav" if path.suffix.lower() == ".wav" else "audio/mpeg"
    return FileResponse(path, media_type=media_type)


@app.post("/api/speech")
async def create_speech(request: SpeechRequest):
    """Create speech for the mobile app's recognized names and OCR text."""
    phrase = request.text.strip()
    if not phrase:
        raise HTTPException(422, "O texto para leitura não pode estar vazio.")
    path = await text_to_speech(phrase, request.speed)
    if not path:
        raise HTTPException(503, "O serviço de voz está indisponível no momento.")
    return {"audio_url": f"/api/audio/{Path(path).name}"}


@app.get("/api/results/latest")
def latest_result(filter_text: bool = False):
    if not _latest: raise HTTPException(404, "Ainda não há resultado.")
    result = dict(_latest)
    if filter_text:
        result["text_detected"] = filter_portuguese_text(result.get("text_detected", []))
        _update_analysis_message(result)
    return result


def _update_analysis_message(result: dict) -> None:
    parts = []
    people = result.get("people_detected", 0)
    if people:
        parts.append(f"{people} pessoa(s) detectada(s)")
    if result.get("text_detected"):
        parts.append("Texto identificado: " + ". ".join(result["text_detected"]))
    if result.get("colors"):
        parts.append("Cores predominantes: " + ", ".join(result["colors"]))
    result["message"] = ". ".join(parts) or "Nenhum texto ou rosto detectado."


@app.get("/api/history")
def get_history(limit: int = 20):
    return history(max(1, min(limit, 100)))


@app.get("/api/settings")
def settings():
    from backend.config import DEBUG, MAX_IMAGE_HEIGHT, MAX_IMAGE_WIDTH
    return {"debug": DEBUG, "max_image_width": MAX_IMAGE_WIDTH, "max_image_height": MAX_IMAGE_HEIGHT,
            "image_storage": "cloudflare-r2" if images_use_r2() else "local",
            "face_database_loaded": _face_recognizer is not None}
