# API REST

Base `http://HOST:8000`; documentação automática `/docs` e `/redoc`.

| Método e URL | Uso e resposta |
|---|---|
| GET `/api/health` | Estado do backend e se já há quadro |
| POST `/api/frame` | `multipart/form-data`, campo `file`; valida MIME, limita 8 MiB, retorna análise |
| GET `/api/frame/latest` | JPEG mais recente; 404 sem quadro |
| POST `/api/analyze` | Mesmo formato de upload, análise de imagem de teste |
| GET `/api/results/latest` | JSON do resultado mais recente; 404 sem resultado |
| GET `/api/history?limit=20` | Histórico SQLite (limite máximo 100) |
| GET `/api/settings` | Opções públicas de depuração e dimensões |

Erros de upload: 400 imagem inválida, 413 grande demais, 415 tipo não aceito. Exemplo: `curl -F "file=@foto.jpg" http://localhost:8000/api/frame`. Resposta inclui `success`, timestamp, contagens, cores, texto, mensagem, URLs de imagem/áudio e duração.
