# API REST

Base local `http://HOST:8000` ou URL HTTPS do serviço no Render; documentação automática em `/docs` e `/redoc`.

| Método e URL | Uso e resposta |
|---|---|
| GET `/api/health` | Estado do backend, quadro recebido e galeria facial carregada |
| POST `/api/frame` | Recebe um quadro JPEG multipart no campo `file`; usado pela ESP32 a cada captura, valida MIME e limita 8 MiB |
| GET `/api/frame/latest` | JPEG mais recente; 404 sem quadro |
| GET `/api/results/latest` | JSON do resultado mais recente; `?filter_text=true` aplica o dicionário português às linhas do OCR; 404 sem resultado |
| GET `/api/history?limit=20` | Histórico SQLite (limite máximo 100) |
| GET `/api/settings` | Opções públicas de depuração, dimensões e disponibilidade da galeria facial |
| GET `/api/device/wifi-setup` | Página HTTPS que usa Web Bluetooth para enviar as credenciais Wi-Fi à ESP32 |

O frontend usa `VISION_API_URL` para consultar o backend Render. Ele acompanha `/api/results/latest` e busca as imagens quando o `timestamp` muda. O endpoint `POST /api/frame` recebe os quadros do firmware ESP32. Erros de entrada: 400 imagem inválida, 413 grande demais e 415 tipo não aceito. A resposta inclui `identities`, com nome, posição e distância de cada comparação facial.

O endpoint `POST /api/analyze-image` também aceita `filter_text=true` como query parameter para aplicar o mesmo filtro à imagem importada para teste. Sem esse parâmetro, o OCR retorna sem filtragem.

As imagens originais e processadas dos quadros ficam localmente em `IMAGE_DIR`; `/api/images/{name}` as entrega ao app. O R2 guarda somente as fotos de referência do bucket `faces`, organizadas em pastas por pessoa, e o backend as sincroniza ao iniciar. Áudio e SQLite ficam em `DATA_DIR`; no Render o Blueprint monta um disco persistente em `/var/data`.
