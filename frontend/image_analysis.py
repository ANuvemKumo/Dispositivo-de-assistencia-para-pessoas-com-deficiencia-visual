"""Mobile-first Flet client for the ESP32 camera analysis stream."""
import asyncio
import base64
import logging
import os
import secrets
from datetime import datetime, timezone

os.environ.setdefault("FLET_SECRET_KEY", secrets.token_urlsafe(32))

import flet as ft
import httpx

API_URL = os.getenv(
    "VISION_API_URL",
    "https://dispositivo-de-assistencia-para-pessoas.onrender.com",
).rstrip("/")
log = logging.getLogger(__name__)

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
TEXT_SCALES = {"Normal": 1.0, "Grande": 1.2, "Máx.": 1.45}
PREFERENCE_KEYS = (
    "theme", "contrast", "shake", "speed", "text_size", "spacing", "read_aloud"
)


def main(page: ft.Page) -> None:
    page.title = "Visão Ativa"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.bgcolor = "#FFFFFF"
    page.spacing = 0
    page.scroll = None

    defaults = {
        "theme": "Do Mar aos Céus", "tab": "Início", "contrast": False,
        "shake": True, "speed": 1.2, "text_size": "Normal", "spacing": 1.25,
        "read_aloud": True, "image": None, "status": "Aguardando quadros da câmera ESP32…",
        "camera_connected": False, "frame_timestamp": None, "people": "—", "faces": "—",
        "colors": [], "text": "—", "text_items": [], "identities": "—",
        "identity_names": [], "face_database_loaded": False, "speech_status": "",
    }
    state = defaults.copy()
    for key in PREFERENCE_KEYS:
        try:
            saved = page.client_storage.get(f"visao_ativa.{key}")
            if saved is not None:
                state[key] = saved
        except Exception:
            # Keep the app usable if persistent storage is unavailable.
            pass

    layout = {"scale": 1.0, "width": 390.0, "height": 844.0, "content_width": 390.0}
    last_auto_speech = {"value": ""}
    last_vibration = {"value": None}
    audio_player = ft.Audio(src="")
    page.overlay.append(audio_player)
    haptic_factory = getattr(ft, "HapticFeedback", None)
    haptic_feedback = haptic_factory() if haptic_factory else None
    if haptic_feedback is not None:
        page.overlay.append(haptic_feedback)

    def prepare_frame(processed_bytes: bytes, identities: list[dict]):
        labels = [
            "Rosto desconhecido" if item["name"] == "Desconhecido" else item["name"]
            for item in identities
        ]
        # The backend returns the processed JPEG; the APK does not need OpenCV.
        return base64.b64encode(processed_bytes).decode("ascii"), labels

    def palette():
        if state["contrast"]:
            return {
                "bg": "#000000", "panel": "#000000", "ink": "#FFFFFF",
                "nav": "#000000", "action": "#FFFF00", "accent": "#FFFF00",
                "accent2": "#00FFFF", "muted": "#777777",
            }
        return PALETTES.get(state["theme"], PALETTES["Do Mar aos Céus"])

    def text(value, size=12, weight=ft.FontWeight.W_500, color=None, max_lines=None):
        font_scale = TEXT_SCALES.get(state["text_size"], 1.0)
        return ft.Text(
            value, size=size * layout["scale"] * font_scale,
            weight=weight, color=color or palette()["ink"], max_lines=max_lines,
            overflow=ft.TextOverflow.ELLIPSIS if max_lines else None,
        )

    def space(value):
        return value * layout["scale"] * float(state["spacing"])

    def card(content, padding=10, fill=None):
        c = palette()
        s = layout["scale"]
        return ft.Container(
            content=content, padding=space(padding), bgcolor=fill or c["panel"],
            border=ft.border.all(2 * s, c["ink"]), border_radius=11 * s,
            shadow=ft.BoxShadow(
                blur_radius=0, spread_radius=0, color=c["ink"],
                offset=ft.Offset(3 * s, 3 * s),
            ),
        )

    def button(title, icon, action, primary=False, expand=False):
        c = palette()
        foreground = "#111111" if state["contrast"] else (
            "#FFFFFF" if primary and state["theme"] == "P&B" else c["ink"]
        )
        return ft.ElevatedButton(
            title, icon=icon, on_click=action, expand=expand,
            style=ft.ButtonStyle(
                color=foreground, bgcolor=c["action"] if primary else c["bg"],
                side=ft.BorderSide(2 * layout["scale"], c["ink"]),
                shape=ft.RoundedRectangleBorder(radius=20 * layout["scale"]),
                elevation=0,
                padding=ft.padding.symmetric(horizontal=space(14), vertical=space(11)),
            ),
        )

    def persist(key, value):
        try:
            page.client_storage.set(f"visao_ativa.{key}", value)
        except Exception:
            pass

    def set_value(key, value):
        state[key] = value
        if key in PREFERENCE_KEYS:
            persist(key, value)
        render()

    def switch_theme(_=None):
        names = list(PALETTES)
        current = state["theme"] if state["theme"] in names else names[0]
        set_value("theme", names[(names.index(current) + 1) % len(names)])

    def open_camera_tab(_=None):
        set_value("tab", "Câmera")

    def configure_device_wifi(_=None):
        # The hosted HTTPS page uses Web Bluetooth in Chrome on Android.
        page.launch_url(f"{API_URL}/api/device/wifi-setup")

    def current_speech_text():
        recognized_names = [
            name for name in state["identity_names"]
            if name and name.casefold() not in {"desconhecido", "rosto desconhecido"}
        ]
        spoken_parts = []
        if recognized_names:
            spoken_parts.append(", ".join(recognized_names))
        spoken_parts.extend(item for item in state["text_items"] if item.strip())
        return ". ".join(spoken_parts).strip()[:1500]

    async def speak_text(phrase):
        if not phrase:
            state["speech_status"] = "Ainda não há nome ou texto para ler."
            render()
            return
        try:
            async with httpx.AsyncClient(timeout=25) as client:
                response = await client.post(
                    f"{API_URL}/api/speech",
                    json={"text": phrase, "speed": float(state["speed"])},
                )
                response.raise_for_status()
                audio_url = response.json()["audio_url"]
            audio_player.src = f"{API_URL}{audio_url}"
            audio_player.update()
            audio_player.play()
            state["speech_status"] = "Lendo nome reconhecido e texto."
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            log.warning("Falha ao solicitar áudio de leitura: %s", exc)
            state["speech_status"] = "Voz indisponível. Verifique a conexão e tente novamente."
        render()

    async def listen_description(_=None):
        await speak_text(current_speech_text())

    async def vibrate_if_enabled():
        if not state["shake"] or haptic_feedback is None:
            return
        try:
            haptic_feedback.vibrate()
        except Exception:
            # Vibration is optional on devices without haptic hardware/support.
            pass

    def nav_button(name, icon):
        c = palette()
        s = layout["scale"]
        active = state["tab"] == name
        foreground = "#111111" if active and state["contrast"] else (
            "#FFFFFF" if active and state["theme"] == "P&B" else c["ink"] if active else "#FFFFFF"
        )
        return ft.TextButton(
            content=ft.Column(
                [ft.Icon(icon, size=17 * s, color=foreground),
                 ft.Text(name, size=10 * s, color=foreground)],
                spacing=0, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            on_click=lambda _, tab=name: set_value("tab", tab),
            style=ft.ButtonStyle(
                bgcolor=c["action"] if active else c["nav"],
                padding=ft.padding.symmetric(horizontal=space(15), vertical=space(4)),
                shape=ft.RoundedRectangleBorder(radius=5 * s),
            ),
        )

    def render():
        c = palette()
        media_size = getattr(getattr(page, "media", None), "size", None)
        screen_width = float(page.width or getattr(media_size, "width", None) or 390)
        screen_height = float(page.height or getattr(media_size, "height", None) or 844)
        if screen_width < 600:
            screen_class = "mobile"
            scale = max(0.86, min(1.0, screen_width / 390))
            max_width = 480
        elif screen_width < 1000:
            screen_class, scale, max_width = "tablet", 1.08, 720
        else:
            screen_class, scale, max_width = "desktop", 1.16, 820
        layout.update(
            scale=scale, width=screen_width, height=screen_height,
            content_width=min(screen_width, max_width), screen_class=screen_class,
        )
        s = scale
        page.bgcolor = c["bg"]
        page.controls.clear()

        image_width = max(150 * s, min(390 * s, layout["content_width"] - 54 * s))
        image_height = image_width * 0.66
        if state["image"]:
            image = ft.Image(
                src=None, src_base64=state["image"], width=image_width,
                height=image_height, fit=ft.ImageFit.CONTAIN,
            )
        else:
            image = ft.Container(
                width=image_width, height=image_height,
                content=ft.Column(
                    [ft.Icon(ft.Icons.IMAGE_OUTLINED, size=30 * s, color=c["ink"]),
                     text("Prévia da imagem", 11)],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                border=ft.border.all(s, c["ink"]), border_radius=8 * s,
            )

        visible_colors = state["colors"][:3]
        swatches = [
            ft.Container(
                width=38 * s, height=38 * s,
                bgcolor=COLOR_SWATCHES.get(name.lower(), c["ink"]),
                border=ft.border.all(2 * s, c["ink"]), border_radius=8 * s,
            )
            for name in visible_colors
        ]
        color_names = ", ".join(name.capitalize() for name in visible_colors) or "Cores não identificadas"
        preview_card = card(image, padding=9)
        identity_card = card(
            ft.Column(
                [text("Pessoas reconhecidas", 14, ft.FontWeight.BOLD),
                 text(state["identities"], 12),
                 ft.Row(
                     [ft.Row(swatches, spacing=space(6)), ft.Container(expand=True),
                      text(color_names, 11)],
                     spacing=space(8), vertical_alignment=ft.CrossAxisAlignment.CENTER,
                 )],
                spacing=space(8), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            padding=10,
        )
        text_card = card(
            ft.Column(
                [text("Texto identificado", 13, ft.FontWeight.BOLD),
                 text(state["text"], 12),
                 text(f"Pessoas {state['people']} · Rostos {state['faces']}", 11)],
                spacing=space(7), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            padding=10,
        )

        if state["tab"] == "Início":
            body = ft.Column(
                [
                    text("Visão Ativa", 22, ft.FontWeight.BOLD),
                    text("Aponte a câmera. Eu descrevo.", 13),
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Container(
                                    width=48 * s, height=48 * s, bgcolor=c["accent"],
                                    border=ft.border.all(2 * s, c["ink"]), border_radius=24 * s,
                                    alignment=ft.alignment.center,
                                    content=ft.Icon(ft.Icons.CAMERA_ALT, color=c["ink"], size=25 * s),
                                ),
                                ft.Column(
                                    [text("Ver câmera ao vivo", 14, ft.FontWeight.BOLD),
                                     text("Quadros enviados pelo ESP32", 10)],
                                    spacing=space(2), expand=True,
                                ),
                                ft.Icon(ft.Icons.ARROW_FORWARD_IOS, size=15 * s, color=c["ink"]),
                            ], spacing=space(10),
                        ),
                        padding=space(11), bgcolor=c["panel"],
                        border=ft.border.all(2 * s, c["ink"]), border_radius=11 * s,
                        shadow=ft.BoxShadow(
                            blur_radius=0, spread_radius=0, color=c["ink"],
                            offset=ft.Offset(3 * s, 3 * s),
                        ),
                        on_click=open_camera_tab,
                    ),
                    card(
                        ft.Row(
                            [ft.Icon(ft.Icons.CIRCLE, size=11 * s,
                                     color=c["accent2"] if state["camera_connected"] else c["ink"]),
                             ft.Column(
                                 [text("Câmera ESP32", 12, ft.FontWeight.BOLD), text(state["status"], 11, max_lines=2)],
                                 spacing=space(2), expand=True,
                             )],
                            spacing=space(9),
                        ),
                        padding=10,
                    ),
                    text("Análise do quadro", 13, ft.FontWeight.BOLD),
                    card(
                        ft.Row(
                            [ft.Column([text("Pessoas", 11), text(state["people"], 18, ft.FontWeight.BOLD)], spacing=space(2)),
                             ft.Container(expand=True),
                             ft.Column([text("Rostos", 11), text(state["faces"], 18, ft.FontWeight.BOLD)], spacing=space(2))],
                            spacing=space(10),
                        ),
                        padding=10,
                    ),
                ],
                spacing=space(12), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        elif state["tab"] == "Câmera":
            body = ft.Column(
                [text("Análise da câmera", 18, ft.FontWeight.BOLD), preview_card,
                 button("Ouvir nome e texto", ft.Icons.VOLUME_UP, listen_description, primary=True, expand=True),
                 identity_card, text_card, text(state["speech_status"] or state["status"], 11, max_lines=2)],
                spacing=space(13), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        else:
            def setting_switch(title, key):
                return card(
                    ft.Row(
                        [text(title, 13, ft.FontWeight.BOLD), ft.Container(expand=True),
                         ft.Switch(
                             value=bool(state[key]), active_color=c["ink"],
                             active_track_color=c["action"],
                             on_change=lambda e: set_value(key, e.control.value),
                         )],
                        spacing=space(8), vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=10,
                )

            speed_label = text(f"{state['speed']:.1f}×", 12)

            def adjust_speed(event):
                state["speed"] = round(float(event.control.value), 1)
                speed_label.value = f"{state['speed']:.1f}×"
                persist("speed", state["speed"])
                page.update()

            spacing_label = text(f"{state['spacing']:.1f}×", 12)

            def adjust_spacing(event):
                state["spacing"] = round(float(event.control.value), 2)
                spacing_label.value = f"{state['spacing']:.1f}×"
                persist("spacing", state["spacing"])
                page.update()

            def apply_spacing(event):
                adjust_spacing(event)
                render()

            speed_card = card(
                ft.Column(
                    [ft.Row([text("Velocidade da voz", 13, ft.FontWeight.BOLD),
                             ft.Container(expand=True), speed_label]),
                     ft.Slider(
                         min=0.6, max=2.0, divisions=14, value=float(state["speed"]),
                         active_color=c["nav"], inactive_color=c["muted"],
                         on_change=adjust_speed,
                     )],
                    spacing=space(4), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=11,
            )
            spacing_card = card(
                ft.Column(
                    [ft.Row([text("Espaçamento entre elementos", 13, ft.FontWeight.BOLD),
                             ft.Container(expand=True), spacing_label]),
                     ft.Slider(
                         min=0.8, max=2.0, divisions=12, value=float(state["spacing"]),
                         active_color=c["nav"], inactive_color=c["muted"],
                         on_change=adjust_spacing, on_change_end=apply_spacing,
                     )],
                    spacing=space(4), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=11,
            )
            text_buttons = [
                ft.OutlinedButton(
                    size_name,
                    on_click=lambda _, value=size_name: set_value("text_size", value),
                    style=ft.ButtonStyle(
                        side=ft.BorderSide(2 * s, c["ink"]),
                        bgcolor=c["action"] if state["text_size"] == size_name else c["bg"],
                        color=("#111111" if state["contrast"] else
                               "#FFFFFF" if state["theme"] == "P&B" and state["text_size"] == size_name
                               else c["ink"]),
                        padding=ft.padding.symmetric(horizontal=space(12), vertical=space(8)),
                    ),
                )
                for size_name in TEXT_SCALES
            ]
            text_size_card = card(
                ft.Column(
                    [text("Tamanho do texto", 13, ft.FontWeight.BOLD),
                     ft.Row(text_buttons, spacing=space(7), wrap=True)],
                    spacing=space(8), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=11,
            )
            database_status = "Carregado pelo backend" if state["face_database_loaded"] else "Não carregado no backend"
            camera_settings = card(
                ft.Column(
                    [text("Conexão da câmera", 13, ft.FontWeight.BOLD),
                     text("Configure o Wi-Fi da ESP32 pelo Bluetooth LE.", 11),
                     button("Configurar Wi-Fi da ESP32", ft.Icons.BLUETOOTH,
                            configure_device_wifi, primary=True, expand=True)],
                    spacing=space(9), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=11,
            )
            body = ft.Column(
                [
                    text("Ajustes", 20, ft.FontWeight.BOLD),
                    speed_card,
                    spacing_card,
                    text_size_card,
                    setting_switch("Alto contraste", "contrast"),
                    setting_switch("Vibrar ao encontrar rosto", "shake"),
                    setting_switch("Leitura automática de nome e texto", "read_aloud"),
                    card(
                        ft.Column(
                            [text("Banco facial R2", 13, ft.FontWeight.BOLD), text(database_status, 11)],
                            spacing=space(4), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                        ),
                        padding=11,
                    ),
                    camera_settings,
                    button(f"Trocar tema · {state['theme']}", ft.Icons.PALETTE_OUTLINED,
                           switch_theme, expand=True),
                    text(state["speech_status"], 11, max_lines=2) if state["speech_status"] else ft.Container(),
                ],
                spacing=space(12), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )

        body.scroll = ft.ScrollMode.AUTO
        body.expand = True
        body.alignment = ft.MainAxisAlignment.START

        header = ft.Container(
            ft.Row(
                [ft.Icon(ft.Icons.VISIBILITY, color=c["ink"], size=20 * s),
                 text("Visão Ativa", 15, ft.FontWeight.BOLD), ft.Container(expand=True),
                 ft.Icon(ft.Icons.CIRCLE, size=10 * s,
                         color=c["accent2"] if state["camera_connected"] else c["ink"])],
                spacing=space(7),
            ),
            padding=ft.padding.only(left=space(16), right=space(16), top=space(9), bottom=space(7)),
        )
        content = ft.Container(
            content=body, expand=True,
            padding=ft.padding.only(left=space(16), right=space(16), top=space(6), bottom=space(9)),
        )
        navigation = ft.Container(
            content=ft.Row(
                [nav_button("Início", ft.Icons.HOME_OUTLINED),
                 nav_button("Câmera", ft.Icons.CAMERA_ALT_OUTLINED),
                 nav_button("Ajustes", ft.Icons.SETTINGS_OUTLINED)],
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
            ),
            bgcolor=c["nav"], padding=ft.padding.symmetric(vertical=space(6)),
        )
        app_column = ft.Column([header, content, navigation], expand=True, spacing=0)
        app_shell = ft.Container(
            content=app_column, width=layout["content_width"], height=max(layout["height"], 320),
            bgcolor=c["bg"],
        )
        page.add(
            ft.Row(
                [app_shell], width=screen_width, height=screen_height,
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH, expand=True,
            )
        )
        page.update()

    async def poll_camera():
        async with httpx.AsyncClient(timeout=8) as client:
            while True:
                try:
                    health_response = await client.get(f"{API_URL}/api/health")
                    health_response.raise_for_status()
                    health = health_response.json()
                    face_database_loaded = bool(health.get("face_database_loaded"))
                    if face_database_loaded != state["face_database_loaded"]:
                        state["face_database_loaded"] = face_database_loaded
                        render()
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
                            processed_response = await client.get(
                                f"{API_URL}{result_data['processed_image_url']}"
                            )
                            processed_response.raise_for_status()
                            identities = result_data.get("identities", [])
                            image_base64, labels = await asyncio.to_thread(
                                prepare_frame, processed_response.content, identities
                            )
                            text_items = result_data.get("text_detected", [])
                            state.update({
                                "image": image_base64,
                                "people": str(result_data.get("people_detected", 0)),
                                "faces": str(result_data.get("faces_detected", 0)),
                                "colors": result_data.get("colors", []),
                                "text_items": text_items,
                                "text": "\n".join(text_items) or "Nenhum texto legível",
                                "identity_names": labels,
                                "identities": ", ".join(labels) or "Nenhum rosto detectado",
                                "frame_timestamp": stamp,
                                "camera_connected": True,
                                "speech_status": "",
                                "status": "Câmera ESP32 conectada · quadro atualizado",
                            })
                            if not face_database_loaded:
                                state["status"] += " · banco facial indisponível"
                            render()

                            face_count = int(result_data.get("faces_detected", 0))
                            names = tuple(labels)
                            face_signature = names or ((f"rosto:{face_count}",) if face_count else ())
                            if face_signature and face_signature != last_vibration["value"]:
                                last_vibration["value"] = face_signature
                                await vibrate_if_enabled()
                            elif not face_signature:
                                last_vibration["value"] = None

                            phrase = current_speech_text()
                            if not phrase:
                                last_auto_speech["value"] = ""
                            if state["read_aloud"] and phrase and phrase != last_auto_speech["value"]:
                                last_auto_speech["value"] = phrase
                                await speak_text(phrase)
                        else:
                            stamp_time = datetime.fromisoformat(stamp.replace("Z", "+00:00")) if stamp else None
                            age = (datetime.now(timezone.utc) - stamp_time).total_seconds() if stamp_time else 999
                            connected = age < 8
                            status = "Câmera ESP32 conectada" if connected else "Sem novos quadros da câmera ESP32"
                            if connected != state["camera_connected"] or status not in state["status"]:
                                state["camera_connected"] = connected
                                state["status"] = status
                                render()
                except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
                    log.warning("Falha ao receber análise do backend: %s", exc)
                    message = "Backend sem resposta. Verifique a conexão."
                    if message != state["status"] or state["camera_connected"]:
                        state["status"] = message
                        state["camera_connected"] = False
                        render()
                await asyncio.sleep(0.8)

    page.on_resize = lambda _: render()
    render()
    page.run_task(poll_camera)


if __name__ == "__main__":
    # Android runs only this client; vision processing stays on the remote API.
    ft.app(target=main)
