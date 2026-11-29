"""Mobile-first Flet client for the ESP32 camera analysis stream."""
import asyncio
import base64
import logging
import mimetypes
import os
import secrets
import sys
import time
from datetime import datetime, timezone

os.environ.setdefault("FLET_SECRET_KEY", secrets.token_urlsafe(32))

import flet as ft
import flet_audio as fta
import flet_permission_handler as fph
import httpx

API_URL = os.getenv(
    "VISION_API_URL",
    "https://dispositivo-de-assistencia-para-pessoas.onrender.com",
).rstrip("/")
log = logging.getLogger(__name__)

WIFI_BLE_DEVICE_NAME = "Visao-Ativa-ESP32"
WIFI_BLE_SSID_UUID = "7d2ea28b-f7bd-485a-bd9d-92ad6ecfe93e"
WIFI_BLE_PASSWORD_UUID = "7d2ea28c-f7bd-485a-bd9d-92ad6ecfe93e"
WIFI_BLE_APPLY_UUID = "7d2ea28d-f7bd-485a-bd9d-92ad6ecfe93e"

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
    "theme", "contrast", "shake", "speed", "text_size", "spacing",
    "read_name_aloud", "read_text_aloud", "voice_mode", "screen_scale", "safe_margin",
    "skip_images", "filter_text",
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
        "read_name_aloud": True, "read_text_aloud": True,
        "voice_mode": "default", "screen_scale": 1.0, "safe_margin": 0.0,
        "skip_images": False, "filter_text": False,
        "image": None, "status": "Aguardando quadros da câmera ESP32…",
        "camera_connected": False, "frame_timestamp": None, "people": "—", "faces": "—",
        "colors": [], "text": "—", "text_items": [], "identities": "—",
        "identity_names": [], "face_database_loaded": False, "speech_status": "",
        "test_image_active": False, "test_image_timestamp": None,
        "image_analysis_busy": False,
    }
    state = defaults.copy()
    legacy_read_aloud = None
    try:
        legacy_read_aloud = page.client_storage.get("visao_ativa.read_aloud")
    except Exception:
        pass
    for key in PREFERENCE_KEYS:
        try:
            saved = page.client_storage.get(f"visao_ativa.{key}")
            if saved is not None:
                state[key] = saved
        except Exception:
            # Keep the app usable if persistent storage is unavailable.
            pass
    if legacy_read_aloud is not None:
        try:
            if page.client_storage.get("visao_ativa.read_name_aloud") is None:
                state["read_name_aloud"] = bool(legacy_read_aloud)
            if page.client_storage.get("visao_ativa.read_text_aloud") is None:
                state["read_text_aloud"] = bool(legacy_read_aloud)
        except Exception:
            pass

    layout = {"scale": 1.0, "width": 390.0, "height": 844.0, "content_width": 390.0}
    last_auto_speech = {"value": ""}
    last_vibration = {"value": None}
    audio_player = {"control": None}
    wifi_ble_device = {"device": None}
    android_vibrator = {"service": None}
    android_tts = {"service": None, "listener": None}
    permission_handler = fph.PermissionHandler()
    image_picker = ft.FilePicker()
    page.services.append(image_picker)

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
            border=ft.Border.all(2 * s, c["ink"]), border_radius=11 * s,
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
                padding=ft.Padding.symmetric(horizontal=space(14), vertical=space(11)),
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
        if key == "skip_images":
            if value:
                state["image"] = None
            else:
                # Reprocess the most recent response so its preview can load
                # even if the ESP32 has not sent another frame yet.
                state["frame_timestamp"] = None
        if key == "filter_text":
            # Reload the current camera result with the newly selected filter.
            state["frame_timestamp"] = None
        if key in {"read_name_aloud", "read_text_aloud", "voice_mode"}:
            last_auto_speech["value"] = ""
        render()

    def switch_theme(_=None):
        names = list(PALETTES)
        current = state["theme"] if state["theme"] in names else names[0]
        set_value("theme", names[(names.index(current) + 1) % len(names)])

    def open_camera_tab(_=None):
        set_value("tab", "Câmera")

    wifi_ssid = ft.TextField(
        label="Nome da rede Wi-Fi (SSID)",
        value="",
        autofocus=False,
        text_size=14,
    )
    wifi_password = ft.TextField(
        label="Senha do Wi-Fi",
        password=True,
        can_reveal_password=True,
        text_size=14,
    )
    wifi_status = ft.Text(
        "A conexão BLE será feita pelo app. Não emparelhe o ESP32 nas configurações do celular.",
        size=12,
        selectable=True,
    )

    def close_wifi_dialog(_=None):
        page.pop_dialog()
        page.update()

    async def ensure_ble_permissions():
        if sys.platform != "android" and not hasattr(sys, "getandroidapilevel"):
            return True, 0
        try:
            from jnius import autoclass

            sdk_version = int(autoclass("android.os.Build$VERSION").SDK_INT)
            if sdk_version >= 31:
                required = (
                    fph.Permission.BLUETOOTH_SCAN,
                    fph.Permission.BLUETOOTH_CONNECT,
                )
            else:
                # Android 11 and earlier require location permission for BLE
                # discovery, despite the app never reading or using location.
                required = (fph.Permission.LOCATION_WHEN_IN_USE,)

            for permission in required:
                status = await permission_handler.get_status(permission)
                if status != fph.PermissionStatus.GRANTED:
                    status = await permission_handler.request(permission)
                if status != fph.PermissionStatus.GRANTED:
                    return False, sdk_version
            return True, sdk_version
        except Exception:
            log.exception("Não foi possível verificar as permissões do Bluetooth LE")
            return False, 0

    def android_location_services_enabled():
        try:
            from jnius import autoclass

            application = autoclass("android.app.ActivityThread").currentApplication()
            location_manager = application.getSystemService("location")
            return bool(
                location_manager.isProviderEnabled("gps")
                or location_manager.isProviderEnabled("network")
            )
        except Exception:
            return False

    async def find_wifi_device(_=None):
        wifi_status.value = "Verificando permissões Bluetooth…"
        wifi_ble_device["device"] = None
        page.update()
        try:
            permissions_ok, sdk_version = await ensure_ble_permissions()
            if not permissions_ok:
                wifi_status.value = (
                    "Permita ‘Dispositivos próximos’ para o app nas configurações do Android."
                    if sdk_version >= 31 else
                    "Permita localização para busca BLE. No Android 11 ou anterior, o sistema exige essa permissão."
                )
                page.update()
                return
            if sdk_version and sdk_version < 31 and not android_location_services_enabled():
                wifi_status.value = (
                    "No Android 11 ou anterior, ative Localização no sistema para permitir a busca Bluetooth LE."
                )
                page.update()
                return

            wifi_status.value = "Procurando Visão Ativa ESP32 por Bluetooth LE…"
            page.update()
            from fleat.Scanner import FleatScanner

            device = await FleatScanner.find_device_by_name(WIFI_BLE_DEVICE_NAME)
            if device is None:
                wifi_status.value = (
                    "ESP32 não encontrado. Ligue-o e desconecte qualquer conexão BLE iniciada nas configurações do celular."
                )
            else:
                wifi_ble_device["device"] = device
                wifi_status.value = "ESP32 encontrado. Informe o Wi-Fi e a senha."
        except ImportError:
            log.exception("Biblioteca BLE nativa indisponível")
            wifi_status.value = "Bluetooth nativo indisponível nesta versão do aplicativo."
        except Exception:
            log.exception("Falha ao procurar o ESP32 por Bluetooth LE")
            wifi_status.value = (
                "Não foi possível procurar o ESP32. Ative o Bluetooth e permita o acesso solicitado."
            )
        page.update()

    async def send_wifi_credentials(_=None):
        ssid = (wifi_ssid.value or "").strip()
        password = wifi_password.value or ""
        if not ssid:
            wifi_status.value = "Informe o nome da rede Wi-Fi (SSID)."
            page.update()
            return
        if len(ssid.encode("utf-8")) > 32:
            wifi_status.value = "O nome da rede excede o limite de 32 bytes do Wi-Fi."
            page.update()
            return
        if len(password.encode("utf-8")) > 63:
            wifi_status.value = "A senha excede o limite de 63 bytes do Wi-Fi."
            page.update()
            return

        wifi_status.value = "Conectando ao ESP32 e enviando a configuração…"
        page.update()
        try:
            from fleat.Client import FleatClient
            from fleat.Scanner import FleatScanner

            device = wifi_ble_device["device"]
            if device is None:
                permissions_ok, sdk_version = await ensure_ble_permissions()
                if not permissions_ok:
                    wifi_status.value = (
                        "Permita ‘Dispositivos próximos’ para o app nas configurações do Android."
                        if sdk_version >= 31 else
                        "Permita localização para busca BLE. No Android 11 ou anterior, o sistema exige essa permissão."
                    )
                    page.update()
                    return
                if sdk_version and sdk_version < 31 and not android_location_services_enabled():
                    wifi_status.value = (
                        "No Android 11 ou anterior, ative Localização no sistema para permitir a busca Bluetooth LE."
                    )
                    page.update()
                    return
                device = await FleatScanner.find_device_by_name(WIFI_BLE_DEVICE_NAME)
            if device is None:
                wifi_status.value = (
                    "ESP32 não encontrado. Ligue-o e desconecte qualquer conexão BLE iniciada nas configurações do celular."
                )
                page.update()
                return

            # The BLE library's async context connects and disconnects cleanly.
            async with FleatClient(device, lambda _client: None) as client:
                await client.write_gatt_char(
                    WIFI_BLE_SSID_UUID, ssid.encode("utf-8"), response=True
                )
                await client.write_gatt_char(
                    WIFI_BLE_PASSWORD_UUID, password.encode("utf-8"), response=True
                )
                await client.write_gatt_char(
                    WIFI_BLE_APPLY_UUID, b"1", response=True
                )

            try:
                page.client_storage.set("visao_ativa.last_wifi_ssid", ssid)
            except Exception:
                pass
            wifi_ble_device["device"] = None
            wifi_status.value = (
                "Dados enviados. O ESP32 está tentando conectar-se à rede Wi-Fi."
            )
        except ImportError:
            log.exception("Biblioteca BLE nativa indisponível")
            wifi_status.value = "Bluetooth nativo indisponível nesta versão do aplicativo."
        except Exception:
            log.exception("Falha ao enviar as credenciais Wi-Fi para o ESP32")
            wifi_status.value = (
                "Falha ao enviar os dados. Confira o Bluetooth, a senha e tente novamente."
            )
        page.update()

    wifi_dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Configurar Wi-Fi do ESP32"),
        content=ft.Column(
            [
                ft.Text(
                    "A conexão é feita diretamente pelo Bluetooth do aplicativo. "
                    "Ative o Bluetooth do celular, sem conectar o ESP32 nas configurações. "
                    "Digite o nome da rede Wi-Fi e a senha.",
                    size=13,
                ),
                wifi_ssid,
                wifi_password,
                wifi_status,
            ],
            tight=True,
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
            width=320,
        ),
        actions=[
            ft.TextButton("Procurar ESP32", on_click=find_wifi_device),
            ft.TextButton("Enviar", on_click=send_wifi_credentials),
            ft.TextButton("Fechar", on_click=close_wifi_dialog),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    def configure_device_wifi(_=None):
        try:
            wifi_ssid.value = page.client_storage.get("visao_ativa.last_wifi_ssid") or ""
        except Exception:
            wifi_ssid.value = ""
        wifi_password.value = ""
        wifi_status.value = "A conexão BLE será feita pelo app. Não emparelhe o ESP32 nas configurações do celular."
        wifi_ble_device["device"] = None
        page.show_dialog(wifi_dialog)

    def current_speech_text(automatic=False):
        spoken_parts = []
        if not automatic or state["read_name_aloud"]:
            recognized_names = [
                name for name in state["identity_names"]
                if name and name.casefold() not in {"desconhecido", "rosto desconhecido"}
            ]
            if recognized_names:
                spoken_parts.append("Pessoa identificada: " + ", ".join(recognized_names))
            unknown_face = any(
                name and name.casefold() in {"desconhecido", "rosto desconhecido"}
                for name in state["identity_names"]
            )
            try:
                unknown_face = unknown_face or (not recognized_names and int(state["faces"]) > 0)
            except (TypeError, ValueError):
                pass
            if unknown_face:
                spoken_parts.append("Rosto desconhecido")
        if not automatic or state["read_text_aloud"]:
            spoken_parts.extend(item for item in state["text_items"] if item.strip())
        return ". ".join(spoken_parts).strip()[:1500]

    async def speak_with_android_tts(phrase):
        from jnius import PythonJavaClass, autoclass, java_method

        listener = android_tts["listener"]
        tts = android_tts["service"]
        if tts is None:
            class TtsInitListener(PythonJavaClass):
                __javainterfaces__ = ["android/speech/tts/TextToSpeech$OnInitListener"]
                __javacontext__ = "app"

                def __init__(self):
                    super().__init__()
                    self.status = None

                @java_method("(I)V")
                def onInit(self, status):
                    self.status = status

            application = autoclass("android.app.ActivityThread").currentApplication()
            if application is None:
                raise RuntimeError("Contexto Android indisponível")
            listener = TtsInitListener()
            tts = autoclass("android.speech.tts.TextToSpeech")(application, listener)
            android_tts.update(service=tts, listener=listener)
            for _ in range(100):
                if listener.status is not None:
                    break
                await asyncio.sleep(0.1)
            if listener.status != autoclass("android.speech.tts.TextToSpeech").SUCCESS:
                android_tts.update(service=None, listener=None)
                raise RuntimeError("Mecanismo de voz Android não inicializou")

        tts_class = autoclass("android.speech.tts.TextToSpeech")
        locale = autoclass("java.util.Locale").forLanguageTag("pt-BR")
        language_status = tts.setLanguage(locale)
        if language_status < tts_class.LANG_AVAILABLE:
            raise RuntimeError("Voz em português não está instalada no Android")
        tts.setSpeechRate(max(0.5, min(2.0, float(state["speed"]))))
        params = autoclass("android.os.Bundle")()
        result = tts.speak(
            phrase, tts_class.QUEUE_FLUSH, params, f"visao-ativa-{int(time.time())}"
        )
        if result == tts_class.ERROR:
            raise RuntimeError("Android recusou a solicitação de voz")

    async def speak_with_default_voice(phrase):
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                f"{API_URL}/api/speech",
                json={"text": phrase, "speed": float(state["speed"])},
            )
            response.raise_for_status()
            audio_url = response.json()["audio_url"]
        audio_source = f"{API_URL}{audio_url}"
        player = audio_player["control"]
        if player is None:
            player = fta.Audio(src=audio_source)
            audio_player["control"] = player
            page.services.append(player)
            page.update()
        else:
            player.src = audio_source
            player.update()
        await player.play()

    def android_tts_error_hint(exc):
        details = str(exc).casefold()
        if isinstance(exc, ImportError) or "no module named 'jnius'" in details:
            return "Este APK não inclui suporte à voz Android. Gere o APK atualizado."
        if "não está instalada" in details or "language" in details and "available" in details:
            return "Instale uma voz Português (Brasil) em Configurações > Acessibilidade > Saída de texto para fala."
        if "não inicializou" in details or "contexto android" in details:
            return "Ative um mecanismo de voz em Configurações > Acessibilidade > Saída de texto para fala."
        return f"Falha na voz Android ({type(exc).__name__}). Confira o mecanismo e a voz pt-BR nas configurações."

    async def speak_text(phrase):
        if not phrase:
            state["speech_status"] = "Não há nome ou texto selecionado para leitura."
            render_live_state()
            return
        state["speech_status"] = "Preparando a leitura em voz alta…"
        render_live_state()

        selected_system_voice = state["voice_mode"] == "system"
        if selected_system_voice:
            try:
                await speak_with_android_tts(phrase)
                state["speech_status"] = "Lendo com a voz do sistema."
                render_live_state()
                return
            except Exception as exc:
                log.warning("Falha ao iniciar a voz do sistema Android", exc_info=True)
                state["speech_status"] = android_tts_error_hint(exc)
                render_live_state()
                return

        try:
            await speak_with_default_voice(phrase)
            state["speech_status"] = "Lendo com a voz padrão."
        except Exception:
            log.warning("Voz padrão do backend indisponível; tentando a voz do sistema", exc_info=True)
            if not selected_system_voice:
                try:
                    await speak_with_android_tts(phrase)
                    state["speech_status"] = "Lendo com a voz do sistema."
                except Exception as exc:
                    log.exception("Voz do sistema também indisponível")
                    state["speech_status"] = android_tts_error_hint(exc)
            else:
                state["speech_status"] = "Não foi possível usar a voz do sistema nem a voz padrão."
        render_live_state()

    async def listen_description(_=None):
        await speak_text(current_speech_text())

    async def import_test_image(_=None):
        if state["image_analysis_busy"]:
            return
        try:
            selected_files = await image_picker.pick_files(
                dialog_title="Escolher imagem para teste",
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["jpg", "jpeg", "png", "webp"],
                allow_multiple=False,
                with_data=True,
            )
            if not selected_files:
                return
            selected = selected_files[0]
            if not selected.bytes:
                state["status"] = "Não foi possível ler a imagem selecionada."
                render_live_state()
                return
            if len(selected.bytes) > 8 * 1024 * 1024:
                state["status"] = "A imagem excede o limite de 8 MB. Escolha uma imagem menor."
                render_live_state()
                return

            state["image_analysis_busy"] = True
            state["status"] = "Enviando imagem e analisando…"
            render_live_state()
            content_type = mimetypes.guess_type(selected.name)[0] or "application/octet-stream"
            async with httpx.AsyncClient(timeout=120) as client:
                response = await client.post(
                    f"{API_URL}/api/analyze-image",
                    params={"filter_text": state["filter_text"]},
                    files={"file": (selected.name, selected.bytes, content_type)},
                )
                response.raise_for_status()
                result = response.json()

            identities = result.get("identities", [])
            labels = [
                "Rosto desconhecido" if item.get("name") == "Desconhecido" else item.get("name", "")
                for item in identities
            ]
            text_items = result.get("text_detected", [])
            state.update({
                "image": None if state["skip_images"] else result.get("processed_image_base64"),
                "people": str(result.get("people_detected", 0)),
                "faces": str(result.get("faces_detected", 0)),
                "colors": result.get("colors", []),
                "text_items": text_items,
                "text": "\n".join(text_items) or "Nenhum texto legível",
                "identity_names": labels,
                "identities": ", ".join(labels) or "Nenhum rosto detectado",
                "test_image_active": True,
                "test_image_timestamp": result.get("timestamp"),
                "speech_status": "",
                "status": "Imagem de teste analisada · câmera desconectada",
                "image_analysis_busy": False,
            })
            render_live_state()

            phrase = current_speech_text(automatic=True)
            last_auto_speech["value"] = ""
            if phrase:
                last_auto_speech["value"] = phrase
                await speak_text(phrase)
        except httpx.HTTPStatusError as exc:
            log.warning("Backend rejeitou a imagem de teste: %s", exc)
            state["status"] = "Imagem não aceita. Use JPG, PNG ou WebP de até 8 MB."
        except Exception:
            log.exception("Falha ao importar ou analisar imagem de teste")
            state["status"] = "Não foi possível analisar a imagem. Confira a conexão e tente novamente."
        finally:
            state["image_analysis_busy"] = False
            render_live_state()

    async def vibrate_if_enabled():
        if not state["shake"]:
            return
        try:
            # Flet's HapticFeedback control is not registered by the APK's
            # Flutter client. Use Android's vibrator service through Pyjnius.
            from jnius import autoclass

            vibrator = android_vibrator["service"]
            if vibrator is None:
                application = autoclass("android.app.ActivityThread").currentApplication()
                if application is None:
                    return
                vibrator = application.getSystemService("vibrator")
                android_vibrator["service"] = vibrator
            if vibrator is None or not vibrator.hasVibrator():
                return

            sdk_version = autoclass("android.os.Build$VERSION").SDK_INT
            if sdk_version >= 26:
                vibration_effect = autoclass("android.os.VibrationEffect")
                effect = vibration_effect.createOneShot(
                    120, vibration_effect.DEFAULT_AMPLITUDE
                )
                vibrator.vibrate(effect)
            else:
                vibrator.vibrate(120)
        except Exception:
            # Vibration is optional on devices without haptic hardware/support.
            log.debug("Vibração Android indisponível", exc_info=True)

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
                padding=ft.Padding.symmetric(horizontal=space(15), vertical=space(4)),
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
            base_scale = max(0.86, min(1.0, screen_width / 390))
            max_width = 480
        elif screen_width < 1000:
            screen_class, base_scale, max_width = "tablet", 1.08, 720
        else:
            screen_class, base_scale, max_width = "desktop", 1.16, 820
        scale = max(0.68, min(1.35, base_scale * float(state["screen_scale"])))
        safe_margin = max(0.0, min(0.12, float(state["safe_margin"])))
        usable_width = screen_width * (1 - 2 * safe_margin)
        usable_height = screen_height * (1 - 2 * safe_margin)
        layout.update(
            scale=scale, width=screen_width, height=usable_height,
            content_width=min(usable_width, max_width * float(state["screen_scale"])),
            screen_class=screen_class,
        )
        s = scale
        page.bgcolor = c["bg"]
        page.controls.clear()

        image_width = max(150 * s, min(390 * s, layout["content_width"] - 54 * s))
        image_height = image_width * 0.66
        if state["image"]:
            image = ft.Image(
                src=f"data:image/jpeg;base64,{state['image']}", width=image_width,
                height=image_height, fit=ft.BoxFit.CONTAIN,
            )
        else:
            image = ft.Container(
                width=image_width, height=image_height,
                content=ft.Column(
                    [ft.Icon(ft.Icons.IMAGE_OUTLINED, size=30 * s, color=c["ink"]),
                     text(
                         "Imagem desativada para priorizar respostas"
                         if state["skip_images"] else "Prévia da imagem",
                         11,
                     )],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                border=ft.Border.all(s, c["ink"]), border_radius=8 * s,
            )

        visible_colors = state["colors"][:3]
        swatches = [
            ft.Container(
                width=38 * s, height=38 * s,
                bgcolor=COLOR_SWATCHES.get(name.lower(), c["ink"]),
                border=ft.Border.all(2 * s, c["ink"]), border_radius=8 * s,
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
                                    border=ft.Border.all(2 * s, c["ink"]), border_radius=24 * s,
                                    alignment=ft.Alignment.CENTER,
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
                        border=ft.Border.all(2 * s, c["ink"]), border_radius=11 * s,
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
                                 [text("Câmera ESP32", 12, ft.FontWeight.BOLD),
                                  text(state["status"], 14, ft.FontWeight.W_600, max_lines=3)],
                                 spacing=space(2), expand=True,
                             ),
                             ft.ProgressRing(width=20 * s, height=20 * s, stroke_width=3 * s)
                             if state["image_analysis_busy"] else ft.Container()],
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
            analysis_progress = card(
                ft.Row(
                    [ft.ProgressRing(width=22 * s, height=22 * s, stroke_width=3 * s),
                     text("Enviando a imagem e analisando…", 15, ft.FontWeight.BOLD)],
                    spacing=space(11), vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=12,
            ) if state["image_analysis_busy"] else ft.Container()
            camera_controls = [
                button("Ouvir nome e texto", ft.Icons.VOLUME_UP, listen_description, primary=True, expand=True),
            ]
            if state["image_analysis_busy"]:
                camera_controls.append(analysis_progress)
            if not state["camera_connected"]:
                camera_controls.append(
                    button("Importar imagem para teste", ft.Icons.UPLOAD_FILE,
                           import_test_image, expand=True)
                )
            camera_controls.extend([
                identity_card, text_card,
                text(state["speech_status"] or state["status"], 14, ft.FontWeight.W_600, max_lines=3),
            ])
            body = ft.Column(
                [text("Análise da câmera", 18, ft.FontWeight.BOLD), preview_card, *camera_controls],
                spacing=space(13), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        else:
            def setting_switch(title, key):
                active_thumb = (
                    "#FFFFFF" if state["theme"] == "P&B" and not state["contrast"]
                    else "#000000" if state["contrast"] else c["ink"]
                )
                return card(
                    ft.Row(
                        [text(title, 13, ft.FontWeight.BOLD), ft.Container(expand=True),
                         ft.Switch(
                             value=bool(state[key]), active_color=active_thumb,
                             active_track_color=c["action"],
                             thumb_color={
                                 ft.ControlState.SELECTED: active_thumb,
                                 ft.ControlState.DEFAULT: "#777777",
                             },
                             inactive_thumb_color="#777777",
                             inactive_track_color="#DDDDDD",
                             track_outline_color=c["ink"],
                             on_change=lambda e: set_value(key, e.control.value),
                         )],
                        spacing=space(8), vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=10,
                )

            speed_label = text(f"{state['speed']:.1f}×", 12)

            def preset_buttons(key, values, formatter):
                return ft.Row(
                    [
                        ft.OutlinedButton(
                            formatter(value),
                            on_click=lambda _, selected=value: set_value(key, selected),
                            style=ft.ButtonStyle(
                                side=ft.BorderSide(2 * s, c["ink"]),
                                bgcolor=c["action"] if abs(float(state[key]) - value) < 0.005 else c["bg"],
                                color=("#111111" if state["contrast"] else
                                       "#FFFFFF" if state["theme"] == "P&B" and abs(float(state[key]) - value) < 0.005
                                       else c["ink"]),
                                padding=ft.Padding.symmetric(horizontal=space(10), vertical=space(8)),
                            ),
                        )
                        for value in values
                    ],
                    spacing=space(6), wrap=True,
                )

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
                     ),
                     preset_buttons("speed", (0.8, 1.0, 1.2, 1.5, 1.8), lambda v: f"{v:.1f}×")],
                    spacing=space(4), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=11,
            )
            voice_options = [
                ("Voz do backend", "default"),
                ("Sistema Android", "system"),
            ]
            voice_buttons = [
                ft.OutlinedButton(
                    title,
                    on_click=lambda _, value=value: set_value("voice_mode", value),
                    style=ft.ButtonStyle(
                        side=ft.BorderSide(2 * s, c["ink"]),
                        bgcolor=c["action"] if state["voice_mode"] == value else c["bg"],
                        color=("#111111" if state["contrast"] else
                               "#FFFFFF" if state["theme"] == "P&B" and state["voice_mode"] == value
                               else c["ink"]),
                        padding=ft.Padding.symmetric(horizontal=space(11), vertical=space(7)),
                    ),
                )
                for title, value in voice_options
            ]
            voice_card = card(
                ft.Column(
                    [text("Voz de leitura", 13, ft.FontWeight.BOLD),
                     ft.Row(voice_buttons, spacing=space(7), wrap=True),
                     text("Backend: voz online natural, com eSpeak NG local se a rede falhar. Sistema: voz do Android, se disponível.", 11)],
                    spacing=space(7), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=11,
            )
            spacing_card = card(
                ft.Column(
                    [ft.Row([text("Espaçamento entre elementos", 13, ft.FontWeight.BOLD),
                             ft.Container(expand=True), spacing_label]),
                     ft.Slider(
                         min=0.8, max=2.0, divisions=24, value=float(state["spacing"]),
                         active_color=c["nav"], inactive_color=c["muted"],
                         on_change=adjust_spacing, on_change_end=apply_spacing,
                     ),
                     preset_buttons("spacing", (0.8, 1.0, 1.25, 1.5, 1.75, 2.0), lambda v: f"{v:.2g}×")],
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
                        padding=ft.Padding.symmetric(horizontal=space(12), vertical=space(8)),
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
            screen_scale_label = text(f"{round(float(state['screen_scale']) * 100)}%", 12)
            safe_margin_label = text(f"{round(float(state['safe_margin']) * 100)}%", 12)

            def adjust_screen_scale(event):
                state["screen_scale"] = round(float(event.control.value), 2)
                screen_scale_label.value = f"{round(state['screen_scale'] * 100)}%"
                persist("screen_scale", state["screen_scale"])
                page.update()

            def apply_screen_scale(event):
                adjust_screen_scale(event)
                render()

            def adjust_safe_margin(event):
                state["safe_margin"] = round(float(event.control.value), 2)
                safe_margin_label.value = f"{round(state['safe_margin'] * 100)}%"
                persist("safe_margin", state["safe_margin"])
                page.update()

            def apply_safe_margin(event):
                adjust_safe_margin(event)
                render()

            def reset_screen_calibration(_):
                state["screen_scale"] = 1.0
                state["safe_margin"] = 0.0
                persist("screen_scale", 1.0)
                persist("safe_margin", 0.0)
                render()

            screen_calibration_card = card(
                ft.Column(
                    [text("Ajuste da tela", 13, ft.FontWeight.BOLD),
                     text("Reduza a interface ou aumente as bordas para caber na tela.", 11),
                     ft.Container(
                         content=ft.Container(
                             content=text("Área visível do app", 10, ft.FontWeight.BOLD),
                             alignment=ft.Alignment.CENTER,
                             bgcolor=c["action"],
                             border=ft.Border.all(s, c["ink"]),
                             border_radius=6 * s,
                         ),
                         height=52 * s,
                         padding=ft.Padding.symmetric(
                             horizontal=screen_width * float(state["safe_margin"]) * 0.35,
                             vertical=max(5 * s, screen_height * float(state["safe_margin"]) * 0.18),
                         ),
                         border=ft.Border.all(s, c["ink"]),
                         border_radius=8 * s,
                     ),
                     ft.Row([text("Tamanho da interface", 12), ft.Container(expand=True), screen_scale_label]),
                     ft.Slider(
                         min=0.75, max=1.2, divisions=9,
                         value=float(state["screen_scale"]),
                         active_color=c["nav"], inactive_color=c["muted"],
                         on_change=adjust_screen_scale, on_change_end=apply_screen_scale,
                     ),
                     preset_buttons("screen_scale", (0.75, 0.85, 1.0, 1.1, 1.2), lambda v: f"{round(v * 100)}%"),
                     ft.Row([text("Margem de segurança", 12), ft.Container(expand=True), safe_margin_label]),
                     ft.Slider(
                         min=0, max=0.12, divisions=12,
                         value=float(state["safe_margin"]),
                         active_color=c["nav"], inactive_color=c["muted"],
                         on_change=adjust_safe_margin, on_change_end=apply_safe_margin,
                     ),
                     preset_buttons("safe_margin", (0.0, 0.03, 0.06, 0.09, 0.12), lambda v: f"{round(v * 100)}%"),
                     ft.TextButton(
                         "Restaurar ajuste padrão",
                         on_click=reset_screen_calibration,
                     )],
                    spacing=space(5), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=11,
            )
            database_status = "Carregado pelo backend" if state["face_database_loaded"] else "Não carregado no backend"
            camera_settings = card(
                ft.Column(
                    [text("Conexão da câmera", 13, ft.FontWeight.BOLD),
                     text("Conecte ao ESP32 e informe o SSID e a senha.", 11),
                     button("Configurar Wi-Fi da ESP32", ft.Icons.BLUETOOTH,
                            configure_device_wifi, primary=True, expand=True)],
                    spacing=space(9), horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                ),
                padding=11,
            )
            body = ft.Column(
                [
                    text("Ajustes", 20, ft.FontWeight.BOLD),
                    text("Com TalkBack, escolha os valores nos botões; não é preciso deslizar os controles.", 11),
                    speed_card,
                    voice_card,
                    spacing_card,
                    text_size_card,
                    screen_calibration_card,
                    setting_switch("Alto contraste", "contrast"),
                    setting_switch("Vibrar ao encontrar rosto", "shake"),
                    setting_switch("Não carregar imagens no app", "skip_images"),
                    text("Os dados de reconhecimento aparecem sem esperar pelo download do quadro.", 11),
                    setting_switch("Filtrar texto", "filter_text"),
                    text("Oculta trechos do OCR que não correspondem a palavras em português.", 11),
                    setting_switch("Ler nome em voz alta automaticamente", "read_name_aloud"),
                    setting_switch("Ler texto em voz alta automaticamente", "read_text_aloud"),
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
        # Keep the Flutter scrollable state when a setting forces a visual rebuild.
        body.key = f"body-scroll-{state['tab']}"

        header = ft.Container(
            ft.Row(
                [ft.Icon(ft.Icons.VISIBILITY, color=c["ink"], size=20 * s),
                 text("Visão Ativa", 15, ft.FontWeight.BOLD), ft.Container(expand=True),
                 ft.Icon(ft.Icons.CIRCLE, size=10 * s,
                         color=c["accent2"] if state["camera_connected"] else c["ink"])],
                spacing=space(7),
            ),
            padding=ft.Padding.only(left=space(16), right=space(16), top=space(9), bottom=space(7)),
        )
        content = ft.Container(
            content=body, expand=True,
            padding=ft.Padding.only(left=space(16), right=space(16), top=space(6), bottom=space(9)),
        )
        navigation = ft.Container(
            content=ft.Row(
                [nav_button("Início", ft.Icons.HOME_OUTLINED),
                 nav_button("Câmera", ft.Icons.CAMERA_ALT_OUTLINED),
                 nav_button("Ajustes", ft.Icons.SETTINGS_OUTLINED)],
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
            ),
            bgcolor=c["nav"], padding=ft.Padding.symmetric(vertical=space(6)),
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
                vertical_alignment=ft.CrossAxisAlignment.CENTER, expand=True,
            )
        )
        page.update()

    def render_live_state():
        # Polling continues while the settings page is open, but rebuilding that
        # page on every camera frame resets TalkBack's focus and scroll position.
        if state["tab"] != "Ajustes":
            render()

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
                        render_live_state()
                    if not health.get("latest_frame"):
                        new_status = "Aguardando o primeiro quadro do ESP32…"
                        if state["status"] != new_status or state["camera_connected"]:
                            state["camera_connected"] = False
                            if not state["test_image_active"]:
                                state["status"] = new_status
                            render_live_state()
                    else:
                        result_response = await client.get(
                            f"{API_URL}/api/results/latest",
                            params={"filter_text": state["filter_text"]},
                        )
                        result_response.raise_for_status()
                        result_data = result_response.json()
                        stamp = result_data.get("timestamp")
                        stamp_time = datetime.fromisoformat(stamp.replace("Z", "+00:00")) if stamp else None
                        test_stamp = state["test_image_timestamp"]
                        test_time = datetime.fromisoformat(test_stamp.replace("Z", "+00:00")) if test_stamp else None
                        older_than_test_image = bool(
                            state["test_image_active"] and stamp_time and test_time
                            and stamp_time <= test_time
                        )
                        if older_than_test_image:
                            pass
                        elif stamp and stamp != state["frame_timestamp"]:
                            frame_age = (datetime.now(timezone.utc) - stamp_time).total_seconds() if stamp_time else 999
                            camera_connected = frame_age < 8
                            identities = result_data.get("identities", [])
                            labels = [
                                "Rosto desconhecido" if item["name"] == "Desconhecido" else item["name"]
                                for item in identities
                            ]
                            text_items = result_data.get("text_detected", [])
                            state.update({
                                "image": None,
                                "people": str(result_data.get("people_detected", 0)),
                                "faces": str(result_data.get("faces_detected", 0)),
                                "colors": result_data.get("colors", []),
                                "text_items": text_items,
                                "text": "\n".join(text_items) or "Nenhum texto legível",
                                "identity_names": labels,
                                "identities": ", ".join(labels) or "Nenhum rosto detectado",
                                "frame_timestamp": stamp,
                                "camera_connected": camera_connected,
                                "test_image_active": False,
                                "test_image_timestamp": None,
                                "speech_status": "",
                                "status": (
                                    "Câmera ESP32 conectada · quadro atualizado"
                                    if camera_connected else "Último quadro recebido; câmera desconectada"
                                ),
                            })
                            if not face_database_loaded:
                                state["status"] += " · banco facial indisponível"
                            # Render recognition data as soon as the small JSON
                            # response arrives. Image download is optional and
                            # happens only after the answer is already visible.
                            render_live_state()

                            if not state["skip_images"]:
                                try:
                                    processed_response = await client.get(
                                        f"{API_URL}{result_data['processed_image_url']}"
                                    )
                                    processed_response.raise_for_status()
                                    image_base64, _ = await asyncio.to_thread(
                                        prepare_frame, processed_response.content, identities
                                    )
                                    state["image"] = image_base64
                                    render_live_state()
                                except (httpx.HTTPError, KeyError, ValueError, TypeError) as image_exc:
                                    log.warning("Não foi possível carregar a prévia do quadro: %s", image_exc)

                            face_count = int(result_data.get("faces_detected", 0))
                            names = tuple(labels)
                            face_signature = names or ((f"rosto:{face_count}",) if face_count else ())
                            if camera_connected and face_signature and face_signature != last_vibration["value"]:
                                last_vibration["value"] = face_signature
                                await vibrate_if_enabled()
                            elif not face_signature:
                                last_vibration["value"] = None

                            phrase = current_speech_text(automatic=True)
                            if not phrase:
                                last_auto_speech["value"] = ""
                            if camera_connected and phrase and phrase != last_auto_speech["value"]:
                                last_auto_speech["value"] = phrase
                                await speak_text(phrase)
                        else:
                            age = (datetime.now(timezone.utc) - stamp_time).total_seconds() if stamp_time else 999
                            connected = age < 8
                            status = "Câmera ESP32 conectada" if connected else "Sem novos quadros da câmera ESP32"
                            if connected != state["camera_connected"] or status not in state["status"]:
                                state["camera_connected"] = connected
                                state["status"] = status
                                render_live_state()
                except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
                    log.warning("Falha ao receber análise do backend: %s", exc)
                    message = "Backend sem resposta. Verifique a conexão."
                    if message != state["status"] or state["camera_connected"]:
                        state["status"] = message
                        state["camera_connected"] = False
                        render_live_state()
                await asyncio.sleep(0.35)

    page.on_resize = lambda _: render()
    render()
    page.run_task(poll_camera)


if __name__ == "__main__":
    # Android runs only this client; vision processing stays on the remote API.
    ft.app(target=main)
