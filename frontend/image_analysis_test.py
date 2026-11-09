"""Mobile-first Flet client for the ESP32 camera analysis stream."""
import asyncio
import base64
import os
import secrets
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("FLET_SECRET_KEY", secrets.token_urlsafe(32))

import cv2
import flet as ft
import httpx

from backend.config import DATA_DIR
from backend.vision.face_detector import FaceDetector
from backend.vision.face_recognizer import FaceRecognizer
from backend.vision.image_processor import decode_image


FACE_DATABASE = DATA_DIR / "faces"
API_URL = os.getenv("VISION_API_URL", "http://127.0.0.1:8000").rstrip("/")
COLOR_SWATCHES = {
    "vermelho": "#e53935", "laranja": "#fb8c00", "amarelo": "#fdd835",
    "verde": "#43a047", "ciano": "#00acc1", "azul": "#1e88e5",
    "roxo": "#8e24aa", "magenta": "#d81b60", "marrom": "#795548",
    "preto": "#212121", "branco": "#ffffff", "cinza": "#9e9e9e",
}
PALETTES = {
    "Retro": {"bg": "#FFFFFF", "panel": "#F1ECFF", "ink": "#2E2557", "nav": "#3F3470", "action": "#F7BE7C", "accent": "#A99CF0", "accent2": "#F58FA0", "muted": "#A99CF0"},
    "P&B": {"bg": "#FFFFFF", "panel": "#FFFFFF", "ink": "#000000", "nav": "#000000", "action": "#000000", "accent": "#000000", "accent2": "#000000", "muted": "#000000"},
    "Do Mar aos Céus": {"bg": "#FFFFFF", "panel": "#EAF3FF", "ink": "#0B2A5B", "nav": "#123A8C", "action": "#5B9DFF", "accent": "#A8CCFF", "accent2": "#6FD6F0", "muted": "#A8CCFF"},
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
        cv2.putText(image, label, (left, max(top - 10, 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
        labels.append(label)
        best_index, best_overlap = None, 0.0
        for index in unmatched_faces:
            x, y, width, height = face_boxes[index]
            overlap = max(0, min(right, x + width) - max(left, x)) * max(0, min(bottom, y + height) - max(top, y))
            smaller_area = min((right - left) * (bottom - top), width * height)
            ratio = overlap / smaller_area if smaller_area else 0
            if ratio > best_overlap:
                best_index, best_overlap = index, ratio
        if best_index is not None and best_overlap >= 0.15:
            unmatched_faces.remove(best_index)
    for index in unmatched_faces:
        x, y, width, height = face_boxes[index]
        cv2.rectangle(image, (x, y), (x + width, y + height), (0, 0, 255), 2)
        cv2.putText(image, "Rosto desconhecido", (x, max(y - 10, 20)), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 0, 255), 2)
        labels.append("Rosto desconhecido")
    return labels


def main(page: ft.Page) -> None:
    page.title = "Visão Ativa"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.bgcolor = "#FFFFFF"
    page.window.width = 390
    page.window.height = 844
    page.spacing = 0
    page.scroll = None

    state = {"theme": "Retro", "tab": "Início", "contrast": False, "shake": True,
             "speed": 1.2, "text_size": "Normal", "image": None,
             "status": "Aguardando quadros da câmera ESP32…", "camera_connected": False,
             "frame_timestamp": None, "audio_url": None, "people": "—", "faces": "—",
             "colors": [], "text": "—", "identities": "—"}
    layout = {"scale": 1.0, "width": 390.0, "height": 844.0, "content_width": 390.0, "class": "mobile"}
    try:
        face_recognizer = FaceRecognizer(FACE_DATABASE)
        database_status = f"{len(face_recognizer.encodings)} referência(s) carregada(s)"
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        face_recognizer = None
        database_status = f"Banco indisponível: {exc}"
    face_detector = FaceDetector()

    def prepare_frame(original_bytes: bytes, processed_bytes: bytes):
        original = decode_image(original_bytes)
        processed = decode_image(processed_bytes)
        face_boxes = face_detector.detect(original)
        identities = face_recognizer.recognize(original) if face_recognizer else []
        labels = annotate_identities(processed, face_boxes, identities)
        ok, encoded = cv2.imencode(".jpg", processed)
        if not ok:
            raise ValueError("Não foi possível preparar a imagem processada.")
        return base64.b64encode(encoded.tobytes()).decode("ascii"), labels

    def palette():
        return PALETTES[state["theme"]]

    def text(value, size=12, weight=ft.FontWeight.W_500, color=None):
        return ft.Text(value, size=size * layout["scale"], weight=weight, color=color or palette()["ink"])

    def card(content, padding=9, fill=None):
        c = palette()
        scale = layout["scale"]
        return ft.Container(content=content, padding=padding * scale, bgcolor=fill or c["panel"],
                            border=ft.border.all(2 * scale, c["ink"]), border_radius=11 * scale,
                            shadow=ft.BoxShadow(blur_radius=0, spread_radius=0, color=c["ink"], offset=ft.Offset(3 * scale, 3 * scale)))

    def button(title, icon, action, primary=False, expand=False):
        c = palette()
        scale = layout["scale"]
        return ft.ElevatedButton(title, icon=icon, on_click=action, expand=expand,
            style=ft.ButtonStyle(color="#FFFFFF" if primary and state["theme"] == "P&B" else c["ink"],
                bgcolor=c["action"] if primary else c["bg"], side=ft.BorderSide(2, c["ink"]),
                shape=ft.RoundedRectangleBorder(radius=20), elevation=0,
                padding=ft.padding.symmetric(horizontal=12 * scale, vertical=10 * scale)))

    def set_value(key, value):
        state[key] = value
        render()

    def switch_theme(_=None):
        names = list(PALETTES)
        state["theme"] = names[(names.index(state["theme"]) + 1) % len(names)]
        render()

    def open_camera_tab(_=None):
        set_value("tab", "Câmera")

    def listen_description(_=None):
        audio_url = state.get("audio_url")
        if audio_url:
            page.launch_url(f"{API_URL}{audio_url}")
        else:
            state["status"] = "O áudio ainda não foi gerado para este quadro."
            render()

    def nav_button(name, icon):
        c = palette()
        s = layout["scale"]
        active = state["tab"] == name
        foreground = "#FFFFFF" if active and state["theme"] == "P&B" else c["ink"] if active else "#FFFFFF"
        return ft.TextButton(
            content=ft.Column([ft.Icon(icon, size=16 * s, color=foreground),
                               ft.Text(name, size=9 * s, color=foreground)], spacing=0,
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            on_click=lambda _, tab=name: set_value("tab", tab),
            style=ft.ButtonStyle(bgcolor=c["action"] if active else c["nav"],
                                 padding=ft.padding.symmetric(horizontal=18 * s, vertical=2 * s),
                                 shape=ft.RoundedRectangleBorder(radius=4 * s)))

    def render():
        c = palette()
        media_size = getattr(getattr(page, "media", None), "size", None)
        screen_width = float(page.width or getattr(media_size, "width", None) or page.window.width or 390)
        screen_height = float(page.height or getattr(media_size, "height", None) or page.window.height or 844)
        if screen_width < 600:
            screen_class, scale, max_width = "mobile", 1.0, 480
        elif screen_width < 1000:
            screen_class, scale, max_width = "tablet", 1.12, 720
        else:
            screen_class, scale, max_width = "desktop", 1.24, 820
        layout.update(scale=scale, width=screen_width, height=screen_height,
                      content_width=min(screen_width, max_width), **{"class": screen_class})
        s = scale
        page.bgcolor = c["bg"]
        page.controls.clear()

        image = (ft.Image(src=None, src_base64=state["image"], width=196 * s, height=130 * s, fit=ft.ImageFit.CONTAIN)
                 if state["image"] else ft.Container(width=196 * s, height=130 * s,
                     content=ft.Column([ft.Icon(ft.Icons.IMAGE_OUTLINED, size=28 * s, color=c["ink"]), text("Prévia da imagem", 10)],
                                       alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                     border=ft.border.all(s, c["ink"]), border_radius=8 * s))
        identity_title = state["identities"].split(",")[0] if state["identities"] != "—" else "Análise da imagem"
        visible_colors = state["colors"][:3]
        swatches = [ft.Container(width=42 * s, height=42 * s,
                    bgcolor=COLOR_SWATCHES.get(name.lower(), c["ink"]),
                    border=ft.border.all(2 * s, c["ink"]), border_radius=8 * s)
                    for name in visible_colors]
        if len(visible_colors) > 1:
            color_names = f"{', '.join(name.capitalize() for name in visible_colors[:-1])} e {visible_colors[-1].capitalize()}"
        elif visible_colors:
            color_names = visible_colors[0].capitalize()
        else:
            color_names = "Cores não identificadas"
        color_row = ft.Row([
            ft.Row(swatches, spacing=5 * s),
            ft.Container(expand=True),
            text(color_names, 10, ft.FontWeight.BOLD if state["theme"] == "P&B" else ft.FontWeight.W_500),
        ], spacing=5 * s, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        preview_card = card(image, padding=8)
        identity_card = card(ft.Column([
            text(identity_title, 14, ft.FontWeight.BOLD),
            text(state["identities"], 10),
            color_row,
        ], spacing=5 * s), padding=8)
        text_card = card(ft.Column([
            text("Texto", 12, ft.FontWeight.BOLD),
            text(state["text"], 10),
            text(f"Pessoas {state['people']} · Rostos {state['faces']}", 9),
        ], spacing=5 * s), padding=8)

        if state["tab"] == "Início":
            body = ft.Column([
                text("NewVision", 18, ft.FontWeight.BOLD), text("Aponte a câmera. Eu descrevo.", 12),
                ft.Container(content=ft.Row([ft.Container(width=46 * s, height=46 * s, bgcolor=c["accent"],
                    border=ft.border.all(2 * s, c["ink"]), border_radius=24 * s, alignment=ft.alignment.center,
                    content=ft.Icon(ft.Icons.CAMERA_ALT, color=c["ink"], size=24 * s)),
                    ft.Column([text("Ver câmera ao vivo", 14, ft.FontWeight.BOLD), text("Quadros enviados pelo ESP32", 9)], spacing=1 * s, expand=True),
                    ft.Icon(ft.Icons.ARROW_FORWARD_IOS, size=14 * s, color=c["ink"])], spacing=9 * s), padding=9 * s,
                    bgcolor=c["panel"], border=ft.border.all(2 * s, c["ink"]), border_radius=11 * s,
                    shadow=ft.BoxShadow(blur_radius=0, spread_radius=0, color=c["ink"], offset=ft.Offset(3 * s, 3 * s)), on_click=open_camera_tab),
                card(ft.Row([ft.Icon(ft.Icons.CIRCLE, size=10 * s,
                                     color=c["accent2"] if state["camera_connected"] else c["ink"]),
                              ft.Column([text("Câmera ESP32", 11, ft.FontWeight.BOLD), text(state["status"], 9)], spacing=1 * s)], spacing=8 * s), padding=8),
                text("Análise do quadro", 12, ft.FontWeight.BOLD),
                card(ft.Row([ft.Column([text("Pessoas", 10), text(state["people"], 16, ft.FontWeight.BOLD)], spacing=1),
                             ft.Container(expand=True),
                             ft.Column([text("Rostos", 10), text(state["faces"], 16, ft.FontWeight.BOLD)], spacing=1)], spacing=8 * s), padding=8),
            ], spacing=10 * s)
        elif state["tab"] == "Câmera":
            body = ft.Column([text("‹  Análise da imagem", 16, ft.FontWeight.BOLD), preview_card,
                              button("Ouvir descrição", ft.Icons.PLAY_CIRCLE, listen_description, primary=True, expand=True),
                              identity_card, text_card, text(state["status"], 9)], spacing=11 * s)
        else:
            def setting_switch(title, key):
                return card(ft.Row([text(title, 10, ft.FontWeight.BOLD), ft.Container(expand=True),
                                    ft.Switch(value=state[key], active_color=c["ink"], active_track_color=c["action"],
                                              on_change=lambda e: set_value(key, e.control.value))], spacing=3), padding=7)
            speed_value = text(f"{state['speed']:.1f}×", 9)
            def adjust_speed(event):
                state["speed"] = event.control.value
                speed_value.value = f"{state['speed']:.1f}×"
                page.update()
            speed_card = card(ft.Column([ft.Row([text("Velocidade da voz", 10, ft.FontWeight.BOLD), ft.Container(expand=True), speed_value]),
                ft.Slider(min=0.6, max=2, divisions=14, value=state["speed"], active_color=c["nav"], inactive_color=c["muted"],
                          on_change=adjust_speed)], spacing=0), padding=7)
            text_buttons = [ft.OutlinedButton(size_name, on_click=lambda _, v=size_name: set_value("text_size", v),
                style=ft.ButtonStyle(side=ft.BorderSide(2, c["ink"]),
                    bgcolor=c["action"] if state["text_size"] == size_name else c["bg"],
                    color="#FFFFFF" if state["theme"] == "P&B" and state["text_size"] == size_name else c["ink"], padding=7))
                for size_name in ("Normal", "Grande", "Máx.")]
            body = ft.Column([text("Ajustes", 18, ft.FontWeight.BOLD), speed_card,
                card(ft.Column([text("Tamanho do texto", 10, ft.FontWeight.BOLD), ft.Row(text_buttons, spacing=4)], spacing=3), padding=7),
                setting_switch("Alto contraste", "contrast"), setting_switch("Vibrar ao achar rosto", "shake"),
                card(ft.Row([ft.Column([text("Banco facial", 10, ft.FontWeight.BOLD), text(database_status, 8)], spacing=1, expand=True),
                    ft.OutlinedButton("Gerenciar", style=ft.ButtonStyle(side=ft.BorderSide(2, c["ink"]), color=c["ink"]))], spacing=3), padding=7),
                button(f"Trocar tema · {state['theme']}", ft.Icons.PALETTE_OUTLINED, switch_theme, expand=True)], spacing=9 * s)

        body.scroll = ft.ScrollMode.AUTO
        body.expand = True
        if screen_class == "desktop":
            body.alignment = ft.MainAxisAlignment.CENTER
        elif screen_height >= 720:
            body.alignment = ft.MainAxisAlignment.SPACE_EVENLY
        header = ft.Container(ft.Row([ft.Icon(ft.Icons.VISIBILITY, color=c["ink"], size=18 * s), text("Visão Ativa", 13, ft.FontWeight.BOLD), ft.Container(expand=True),
                                     ft.Icon(ft.Icons.CIRCLE, size=9 * s, color=c["accent2"] if state["camera_connected"] else c["ink"])], spacing=6 * s), padding=ft.padding.only(left=15 * s, right=15 * s, top=8 * s, bottom=5 * s))
        content = ft.Container(content=body, expand=True,
                               padding=ft.padding.only(left=15 * s, right=18 * s, top=5 * s, bottom=8 * s))
        navigation = ft.Container(
            content=ft.Row([nav_button("Início", ft.Icons.HOME_OUTLINED), nav_button("Câmera", ft.Icons.CAMERA_ALT_OUTLINED), nav_button("Ajustes", ft.Icons.SETTINGS_OUTLINED)], alignment=ft.MainAxisAlignment.SPACE_AROUND),
            bgcolor=c["nav"], padding=ft.padding.symmetric(vertical=5 * s))
        app_column = ft.Column([header, content, navigation], expand=True, spacing=0)
        app_shell = ft.Container(content=app_column, width=layout["content_width"],
                                  height=max(layout["height"], 320), bgcolor=c["bg"])
        page.add(ft.Row([app_shell], width=screen_width, height=screen_height,
                        alignment=ft.MainAxisAlignment.CENTER,
                        vertical_alignment=ft.CrossAxisAlignment.STRETCH, expand=True))
        page.update()

    async def poll_camera():
        async with httpx.AsyncClient(timeout=8) as client:
            while True:
                try:
                    health_response = await client.get(f"{API_URL}/api/health")
                    health_response.raise_for_status()
                    health = health_response.json()
                    if not health.get("latest_frame"):
                        new_status = "Aguardando o primeiro quadro do ESP32…"
                        if state["status"] != new_status or state["camera_connected"]:
                            state["camera_connected"] = False
                            state["status"] = new_status
                            render()
                    else:
                        result_response = await client.get(f"{API_URL}/api/results/latest")
                        result_response.raise_for_status()
                        result_data = result_response.json()
                        stamp = result_data.get("timestamp")
                        if stamp and stamp != state["frame_timestamp"]:
                            original_response = await client.get(f"{API_URL}{result_data['image_url']}")
                            original_response.raise_for_status()
                            processed_response = await client.get(f"{API_URL}{result_data['processed_image_url']}")
                            processed_response.raise_for_status()
                            image_base64, labels = await asyncio.to_thread(
                                prepare_frame, original_response.content, processed_response.content
                            )
                            state.update({
                                "image": image_base64,
                                "people": str(result_data["people_detected"]),
                                "faces": str(result_data["faces_detected"]),
                                "colors": result_data["colors"],
                                "text": "\n".join(result_data["text_detected"]) or "Nenhum texto legível",
                                "identities": ", ".join(labels) or "Nenhum rosto detectado",
                                "audio_url": result_data.get("audio_url"),
                                "frame_timestamp": stamp,
                                "camera_connected": True,
                                "status": "Câmera ESP32 conectada · quadro atualizado",
                            })
                            if face_recognizer is None:
                                state["status"] += " · banco facial indisponível"
                            render()
                        else:
                            stamp_time = datetime.fromisoformat(stamp.replace("Z", "+00:00")) if stamp else None
                            age = (datetime.now(timezone.utc) - stamp_time).total_seconds() if stamp_time else 999
                            connected = age < 8
                            status = "Câmera ESP32 conectada" if connected else "Sem novos quadros da câmera ESP32"
                            if connected != state["camera_connected"] or status not in state["status"]:
                                state["camera_connected"] = connected
                                state["status"] = status
                                render()
                except (httpx.HTTPError, KeyError, ValueError, cv2.error) as exc:
                    message = f"Não foi possível receber os quadros do backend: {exc}"
                    if message != state["status"] or state["camera_connected"]:
                        state["status"] = message
                        state["camera_connected"] = False
                        render()
                await asyncio.sleep(0.8)

    page.on_resize = lambda _: render()
    render()
    page.run_task(poll_camera)


if __name__ == "__main__":
    local_api = None
    if os.getenv("START_LOCAL_API", "1").lower() in {"1", "true", "yes"}:
        import uvicorn

        api_config = uvicorn.Config(
            "backend.main:app", host="0.0.0.0",
            port=int(os.getenv("API_PORT", "8000")), log_level="info",
        )
        local_api = uvicorn.Server(api_config)
        api_thread = threading.Thread(target=local_api.run, daemon=True, name="vision-api")
        api_thread.start()
        for _ in range(50):
            if local_api.started or not api_thread.is_alive():
                break
            time.sleep(0.1)
        if not local_api.started:
            print("Aviso: a API local não iniciou; confira a porta 8000 ou configure VISION_API_URL.")
    try:
        ft.app(target=main, view=ft.WEB_BROWSER, host="0.0.0.0", port=int(os.getenv("FLET_PORT", "8550")))
    finally:
        if local_api:
            local_api.should_exit = True
