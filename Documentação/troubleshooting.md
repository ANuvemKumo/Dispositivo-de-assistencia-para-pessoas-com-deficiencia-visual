# Solução de problemas

- Upload 415: envie JPEG/PNG/WebP e MIME correspondente.
- Imagem inválida: confirme se o arquivo é decodificável e não excede 8 MiB.
- OCR vazio: instale Tesseract e os dados `por`/`eng`; confira `tesseract --list-langs`.
- Sem áudio: Edge-TTS depende de internet; a análise permanece disponível.
- Frontend offline: confira `VISION_API_URL`, firewall e backend.
- ESP32 sem acesso: confirme IP LAN, porta liberada, Wi-Fi comum e captura JPEG.
