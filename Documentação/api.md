# API REST

Base `http://HOST:8000`; documentação automática `/docs` e `/redoc`.

| Método e URL | Uso e resposta |
|---|---|
| GET `/api/health` | Estado do backend e se já há quadro |
| POST `/api/frame` | Recebe um quadro JPEG multipart no campo `file`; usado pela ESP32 a cada captura, valida MIME e limita 8 MiB |
| GET `/api/frame/latest` | JPEG mais recente; 404 sem quadro |
| GET `/api/results/latest` | JSON do resultado mais recente; 404 sem resultado |
| GET `/api/history?limit=20` | Histórico SQLite (limite máximo 100) |
| GET `/api/settings` | Opções públicas de depuração e dimensões |

O frontend não faz upload manual: acompanha a resposta de `/api/results/latest` e busca a imagem processada quando o `timestamp` muda. O endpoint `POST /api/frame` recebe os quadros do firmware ESP32. Erros de entrada: 400 imagem inválida, 413 grande demais e 415 tipo não aceito. A resposta inclui `success`, timestamp, contagens, cores, texto, mensagem, URLs de imagem/áudio e duração.
