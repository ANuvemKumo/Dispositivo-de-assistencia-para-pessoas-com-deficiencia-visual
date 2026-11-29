# Solução de problemas

- Upload 415: envie JPEG/PNG/WebP e MIME correspondente.
- Imagem inválida: confirme se o arquivo é decodificável e não excede 8 MiB.
- OCR vazio: instale Tesseract e os dados `por`/`eng`; confira `tesseract --list-langs`.
- Texto reconhecido removido: desative **Filtrar texto** em Ajustes; nomes próprios, siglas e palavras incomuns podem não estar no dicionário português.
- Sem áudio do backend: veja nos logs se Edge-TTS falhou; o backend deve então usar o eSpeak NG local, incluído na imagem Docker. Se ambos falharem, confirme o deploy e que `espeak-ng` está instalado. Para a voz do Android, instale Português (Brasil) nas configurações de texto para voz.
- Frontend offline: confira `VISION_API_URL`, firewall e backend.
- ESP32 sem acesso: confirme IP LAN, porta liberada, Wi-Fi comum e captura JPEG.
