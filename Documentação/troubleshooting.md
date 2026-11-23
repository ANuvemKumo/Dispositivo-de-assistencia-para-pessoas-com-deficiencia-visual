# Solução de problemas

- Upload 415: envie JPEG/PNG/WebP e MIME correspondente.
- Imagem inválida: confirme se o arquivo é decodificável e não excede 8 MiB.
- OCR vazio: instale Tesseract e os dados `por`/`eng`; confira `tesseract --list-langs`.
- Sem áudio: confirme o deploy mais recente do backend e veja se a imagem Docker contém o modelo Kokoro (`/app/models/kokoro-v1.0.int8.onnx` e `/app/models/voices-v1.0.bin`) e o pacote `espeak-ng` para gerar fonemas. No Android, instale uma voz em português nas configurações de texto para voz.
- Frontend offline: confira `VISION_API_URL`, firewall e backend.
- ESP32 sem acesso: confirme IP LAN, porta liberada, Wi-Fi comum e captura JPEG.
