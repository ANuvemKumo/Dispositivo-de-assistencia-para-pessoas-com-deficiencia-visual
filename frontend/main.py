"""Flet client for the ESP32 camera analysis API."""
import asyncio
import os

import flet as ft
import httpx

API_URL = os.getenv("VISION_API_URL", "http://127.0.0.1:8000").rstrip("/")


def main(page: ft.Page):
    page.title = "Visão Ativa"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 16
    page.bgcolor = "#f5f6f8"
    page.window.width = 430
    page.window.height = 850
    image = ft.Image(src=None, height=250, fit=ft.ImageFit.CONTAIN, border_radius=12)
    status = ft.Text("Aguardando quadros da câmera ESP32…", color="#64748b", size=13)
    result_text = ft.Text("Aponte a câmera para uma cena.", size=22, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER)
    details = ft.Text("Pessoas: —  ·  Rostos: —\nTexto: —\nCores: —", size=13)
    audio_url = {"value": None}

    def card(content, padding=14):
        return ft.Container(content=content, padding=padding, bgcolor="white",
                            border=ft.border.all(1, "#d9dee7"), border_radius=16)

    async def poll(_=None):
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                health = (await client.get(f"{API_URL}/api/health")).json()
                if not health.get("latest_frame"):
                    status.value = "Backend conectado · aguardando a primeira imagem da ESP32"
                    status.color = "#64748b"
                    page.update()
                    return
                data = (await client.get(f"{API_URL}/api/results/latest")).json()
                image.src = API_URL + (data.get("processed_image_url") or data["image_url"])
                result_text.value = data["message"]
                details.value = (
                    f"Pessoas: {data['people_detected']}  ·  Rostos: {data['faces_detected']}\n"
                    f"Texto: {', '.join(data['text_detected']) or '—'}\n"
                    f"Cores: {', '.join(data['colors']) or '—'}"
                )
                audio_url["value"] = data.get("audio_url")
                status.value = "Câmera ESP32 conectada · quadro analisado"
                status.color = "#13835b"
        except (httpx.HTTPError, ValueError, KeyError):
            status.value = "Backend desconectado · confira a URL e a rede"
            status.color = "#b42318"
        page.update()

    async def poll_camera():
        while True:
            await poll()
            await asyncio.sleep(1)

    async def play_audio(_):
        if audio_url["value"]:
            page.launch_url(API_URL + audio_url["value"])
        else:
            status.value = "Áudio ainda não disponível para este quadro"
            page.update()

    page.add(
        ft.Row([ft.Icon(ft.Icons.VISIBILITY), ft.Text("Visão Ativa", size=23, weight=ft.FontWeight.BOLD)]),
        card(ft.Column([image, status], spacing=10), 10),
        card(ft.Column([ft.Text("O que eu vejo:", size=18), result_text], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2)),
        ft.ElevatedButton("Ouvir descrição", icon=ft.Icons.VOLUME_UP, on_click=play_audio),
        card(ft.Column([ft.Text("QUADRO MAIS RECENTE", weight=ft.FontWeight.BOLD, size=12), details], spacing=4)),
        ft.Row([
            ft.TextButton("⌂  INÍCIO"),
            ft.TextButton("◎  CÂMERA", on_click=poll),
            ft.TextButton("⚙  AJUSTES"),
        ], alignment=ft.MainAxisAlignment.SPACE_AROUND),
    )
    page.run_task(poll_camera)


if __name__ == "__main__":
    ft.app(target=main)
