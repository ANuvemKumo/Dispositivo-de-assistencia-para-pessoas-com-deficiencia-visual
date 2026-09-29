"""Flet client for the remote FastAPI vision service."""
import os
import flet as ft
import httpx

API_URL = os.getenv("VISION_API_URL", "http://127.0.0.1:8000")


def main(page: ft.Page):
    page.title = "Visão Ativa"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 16
    page.bgcolor = "#f5f6f8"
    page.window_width = 430
    page.window_height = 850
    image = ft.Image(src=None, height=230, fit=ft.ImageFit.CONTAIN, border_radius=12)
    status = ft.Text("Verificando backend…", color="#64748b", size=13)
    result_text = ft.Text("Aponte a câmera para um objeto ou envie uma imagem.", size=22, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)
    details = ft.Text("Nenhuma detecção recente", size=13)
    progress = ft.ProgressRing(visible=False, width=20, height=20, stroke_width=2)
    image_picker = ft.FilePicker()
    page.overlay.append(image_picker)

    def card(content, padding=14):
        return ft.Container(content=content, padding=padding, bgcolor="white", border=ft.border.all(1, "#d9dee7"), border_radius=16)

    async def poll(_=None):
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                health = (await client.get(f"{API_URL}/api/health")).json()
                status.value = "Backend conectado · ESP32 conectado" if health.get("latest_frame") else "Backend conectado · aguardando imagem da câmera"
                status.color = "#13835b"
                try:
                    data = (await client.get(f"{API_URL}/api/results/latest")).json()
                    image.src = API_URL + data["image_url"]
                    result_text.value = data["message"]
                    details.value = f"Pessoas: {data['people_detected']}  ·  Rostos: {data['faces_detected']}\nTexto: {', '.join(data['text_detected']) or '—'}\nCores: {', '.join(data['colors']) or '—'}"
                except httpx.HTTPStatusError:
                    pass
        except (httpx.HTTPError, ValueError):
            status.value = "Backend desconectado · confira a URL e a rede"
            status.color = "#b42318"
        page.update()

    async def upload_result(event):
        if not event.files: return
        progress.visible = True
        page.update()
        try:
            async with httpx.AsyncClient(timeout=90) as client:
                with open(event.files[0].path, "rb") as file:
                    response = await client.post(f"{API_URL}/api/analyze", files={"file": (event.files[0].name, file)})
                response.raise_for_status()
                data = response.json()
            image.src = API_URL + data["image_url"]
            result_text.value = data["message"]
            details.value = f"Pessoas: {data['people_detected']}  ·  Rostos: {data['faces_detected']}\nTexto: {', '.join(data['text_detected']) or '—'}\nCores: {', '.join(data['colors']) or '—'}"
            status.value = "Imagem analisada · resultado disponível"
        except (httpx.HTTPError, OSError, KeyError) as exc:
            status.value = f"Falha no processamento: {exc}"
        finally:
            progress.visible = False
            page.update()

    async def toggle_analysis(_):
        status.value = "Análise ativa · envie imagens pela câmera ou pelo botão de teste"
        page.update()

    async def play_audio(_):
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                data = (await client.get(f"{API_URL}/api/results/latest")).json()
            if data.get("audio_url"):
                page.launch_url(API_URL + data["audio_url"])
            else:
                status.value = "Áudio ainda não disponível"
        except httpx.HTTPError:
            status.value = "Não foi possível buscar o áudio"
        page.update()

    page.add(
        ft.Row([ft.Icon(ft.Icons.MENU), ft.Text("Visão Ativa", size=23, weight=ft.FontWeight.BOLD), ft.Container(expand=True), progress]),
        card(ft.Column([image, status], spacing=10), 10),
        card(ft.Column([ft.Text("O que eu vejo:", size=18), result_text], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2)),
        ft.Row([ft.ElevatedButton("Ouvir resultado", icon=ft.Icons.VOLUME_UP, on_click=play_audio), ft.OutlinedButton("Enviar imagem", icon=ft.Icons.CAMERA_ALT, on_click=lambda _: image_picker.pick_files(allowed_extensions=["jpg", "jpeg", "png", "webp"]))], alignment=ft.MainAxisAlignment.CENTER),
        card(ft.Column([ft.Text("DETECÇÕES RECENTES", weight=ft.FontWeight.BOLD, size=12), details], spacing=4)),
        ft.Row([ft.TextButton("⌂  INÍCIO"), ft.TextButton("◎  CÂMERA", on_click=toggle_analysis), ft.TextButton("⚙  CONFIGURAÇÕES")], alignment=ft.MainAxisAlignment.SPACE_AROUND),
    )
    image_picker.on_result = upload_result
    page.run_task(poll)
    page.run_task(lambda: None)


if __name__ == "__main__":
    ft.app(target=main)
