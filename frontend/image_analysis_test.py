"""Flet UI for interactively testing the project's image analysis pipeline."""
import base64
import os
import secrets
import uuid
from pathlib import Path

# A process-local key lets the standalone Docker test sign its upload URLs.
os.environ.setdefault("FLET_SECRET_KEY", secrets.token_urlsafe(32))

import cv2
import flet as ft

from backend.config import DATA_DIR, MAX_UPLOAD_BYTES
from backend.services.analysis_service import analyze
from backend.vision.face_detector import FaceDetector
from backend.vision.face_recognizer import FaceRecognizer
from backend.vision.image_processor import decode_image


UPLOAD_DIR = Path(os.getenv("FLET_UPLOAD_DIR", "/tmp/visao-ativa-flet-uploads"))
IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "bmp"}
FACE_DATABASE = DATA_DIR / "faces"
COLOR_SWATCHES = {
    "vermelho": "#e53935",
    "laranja": "#fb8c00",
    "amarelo": "#fdd835",
    "verde": "#43a047",
    "ciano": "#00acc1",
    "azul": "#1e88e5",
    "roxo": "#8e24aa",
    "magenta": "#d81b60",
    "marrom": "#795548",
    "preto": "#212121",
    "branco": "#ffffff",
    "cinza": "#9e9e9e",
}


def annotate_identities(image, face_boxes, identities):
    """Draw recognized names and mark Haar detections without a match unknown."""
    labels = []
    unmatched_faces = set(range(len(face_boxes)))

    for identity in identities:
        left, top, right, bottom = identity["box"]
        name = identity["name"]
        label = "Rosto desconhecido" if name == "Desconhecido" else name
        color = (0, 0, 255) if name == "Desconhecido" else (0, 200, 0)
        cv2.rectangle(image, (left, top), (right, bottom), color, 2)
        cv2.putText(
            image, label, (left, max(top - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2,
        )
        labels.append(label)

        # The normal pipeline and face_recognition use different face
        # detectors. Match their boxes by overlap so missed identities from
        # the recognizer can still be shown as unknown on Haar detections.
        best_index = None
        best_overlap = 0.0
        for index in unmatched_faces:
            x, y, width, height = face_boxes[index]
            overlap_width = max(0, min(right, x + width) - max(left, x))
            overlap_height = max(0, min(bottom, y + height) - max(top, y))
            overlap = overlap_width * overlap_height
            smaller_area = min((right - left) * (bottom - top), width * height)
            ratio = overlap / smaller_area if smaller_area else 0
            if ratio > best_overlap:
                best_index, best_overlap = index, ratio
        if best_index is not None and best_overlap >= 0.15:
            unmatched_faces.remove(best_index)

    for index in unmatched_faces:
        x, y, width, height = face_boxes[index]
        label = "Rosto desconhecido"
        color = (0, 0, 255)
        cv2.rectangle(image, (x, y), (x + width, y + height), color, 2)
        cv2.putText(
            image, label, (x, max(y - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2,
        )
        labels.append(label)

    return labels


def main(page: ft.Page) -> None:
    page.title = "Visão Ativa · Teste de imagem"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 16
    page.bgcolor = "#f5f6f8"
    page.window.width = 520
    page.window.height = 900
    page.scroll = ft.ScrollMode.AUTO

    preview = ft.Image(src=None, height=280, fit=ft.ImageFit.CONTAIN, border_radius=12)
    status = ft.Text("Escolha uma imagem para iniciar a análise.", color="#64748b", size=13)
    selected_name = ft.Text("Nenhuma imagem selecionada", size=13, color="#64748b")
    people_result = ft.Text("Pessoas: —", size=14)
    faces_result = ft.Text("Rostos: —", size=14)
    colors_result = ft.Row(controls=[], spacing=12, wrap=True)
    text_result = ft.Text("Texto encontrado: —", size=14, selectable=True)
    identities_result = ft.Text("Identidades: —", size=14, selectable=True)
    database_status = ft.Text("Carregando banco facial…", size=12, color="#64748b")
    progress = ft.ProgressRing(visible=False, width=20, height=20, stroke_width=2)
    upload_state = {"relative_path": None, "name": None}

    try:
        face_recognizer = FaceRecognizer(FACE_DATABASE)
        database_status.value = (
            f"Banco facial carregado · {len(face_recognizer.encodings)} referência(s)"
        )
        database_status.color = "#13835b"
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        face_recognizer = None
        database_status.value = f"Banco facial indisponível: {exc} · rostos serão desconhecidos"
        database_status.color = "#b45309"
    face_detector = FaceDetector()

    def card(content, padding=14):
        return ft.Container(
            content=content,
            padding=padding,
            bgcolor="white",
            border=ft.border.all(1, "#d9dee7"),
            border_radius=16,
        )

    def show_failure(message: str) -> None:
        status.value = message
        status.color = "#b42318"
        progress.visible = False
        page.update()

    def upload_selected_image(event: ft.FilePickerResultEvent) -> None:
        if progress.visible:
            return
        if not event.files:
            return

        selected = event.files[0]
        suffix = Path(selected.name).suffix.lower().lstrip(".")
        if suffix not in IMAGE_EXTENSIONS:
            show_failure("Formato não aceito. Escolha JPG, JPEG, PNG, WebP ou BMP.")
            return

        upload_id = uuid.uuid4().hex
        safe_name = f"{upload_id}.{suffix}"
        relative_path = f"images/{safe_name}"
        upload_state["relative_path"] = relative_path
        upload_state["name"] = Path(selected.name).name
        selected_name.value = upload_state["name"]
        status.value = "Enviando imagem para análise…"
        status.color = "#64748b"
        progress.visible = True
        page.update()

        try:
            picker.upload(
                [
                    ft.FilePickerUploadFile(
                        selected.name,
                        upload_url=page.get_upload_url(relative_path, 300),
                    )
                ]
            )
        except (OSError, RuntimeError, ValueError) as exc:
            show_failure(f"Não foi possível enviar a imagem: {exc}")

    def process_uploaded_image(event: ft.FilePickerUploadEvent) -> None:
        if event.error:
            show_failure(f"Falha no envio da imagem: {event.error}")
            return
        if event.progress < 1:
            return

        relative_path = upload_state.get("relative_path")
        if not relative_path:
            show_failure("O upload terminou sem uma imagem selecionada.")
            return

        uploaded_path = UPLOAD_DIR / relative_path
        try:
            data = uploaded_path.read_bytes()
            if len(data) > MAX_UPLOAD_BYTES:
                raise ValueError("A imagem excede o limite de 8 MiB.")
            image = decode_image(data)
            result, processed = analyze(image)
            face_boxes = face_detector.detect(image)
            identities = face_recognizer.recognize(image) if face_recognizer else []
            identity_labels = annotate_identities(processed, face_boxes, identities)
            ok, encoded = cv2.imencode(".jpg", processed)
            if not ok:
                raise ValueError("Não foi possível preparar a imagem processada.")

            preview.src = None
            preview.src_base64 = base64.b64encode(encoded.tobytes()).decode("ascii")
            people_result.value = f"Pessoas detectadas: {result['people_detected']}"
            faces_result.value = f"Rostos detectados: {result['faces_detected']}"
            colors_result.controls.clear()
            if result["colors"]:
                for color_name in result["colors"]:
                    swatch = COLOR_SWATCHES.get(color_name.lower(), "#64748b")
                    colors_result.controls.append(
                        ft.Row(
                            [
                                ft.Container(
                                    width=20,
                                    height=20,
                                    bgcolor=swatch,
                                    border=ft.border.all(1, "#cbd5e1"),
                                    border_radius=3,
                                ),
                                ft.Text(color_name.capitalize(), size=14),
                            ],
                            spacing=6,
                        )
                    )
            else:
                colors_result.controls.append(ft.Text("Não identificadas", size=14))
            text_result.value = (
                "Texto encontrado:\n" + ("\n".join(result["text_detected"]) or "nenhum")
            )
            identities_result.value = (
                "Identidades:\n" + ("\n".join(identity_labels) or "nenhum rosto detectado")
            )
            status.value = result["message"]
            if face_recognizer is None:
                status.value += " · banco facial indisponível; rostos marcados como desconhecidos"
                status.color = "#b45309"
            else:
                status.color = "#13835b"
        except (OSError, ValueError, cv2.error) as exc:
            show_failure(f"Não foi possível analisar a imagem: {exc}")
            return
        finally:
            try:
                uploaded_path.unlink(missing_ok=True)
                uploaded_path.parent.rmdir()
            except OSError:
                pass
            progress.visible = False
            page.update()

    picker = ft.FilePicker(on_result=upload_selected_image, on_upload=process_uploaded_image)
    page.overlay.append(picker)

    page.add(
        ft.Row(
            [
                ft.Icon(ft.Icons.MENU),
                ft.Text("Visão Ativa", size=23, weight=ft.FontWeight.BOLD),
                ft.Container(expand=True),
                progress,
            ]
        ),
        card(ft.Column([preview, status], spacing=10), 10),
        ft.Row(
            [
                ft.ElevatedButton(
                    "Escolher imagem",
                    icon=ft.Icons.CAMERA_ALT,
                    on_click=lambda _: picker.pick_files(
                        allow_multiple=False,
                        allowed_extensions=["jpg", "jpeg", "png", "webp", "bmp"],
                    ),
                ),
                selected_name,
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            wrap=True,
        ),
        card(
            ft.Column(
                [
                    ft.Text("ANÁLISE DA IMAGEM", weight=ft.FontWeight.BOLD, size=12),
                    people_result,
                    faces_result,
                    ft.Text("Cores predominantes:", size=14),
                    colors_result,
                    text_result,
                    identities_result,
                    database_status,
                ],
                spacing=8,
            )
        ),
        ft.Row(
            [
                ft.TextButton("⌂  INÍCIO"),
                ft.TextButton("◎  CÂMERA"),
                ft.TextButton("⚙  CONFIGURAÇÕES"),
            ],
            alignment=ft.MainAxisAlignment.SPACE_AROUND,
        ),
    )


if __name__ == "__main__":
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    ft.app(
        target=main,
        view=ft.WEB_BROWSER,
        host="0.0.0.0",
        port=int(os.getenv("FLET_PORT", "8550")),
        upload_dir=str(UPLOAD_DIR),
    )
