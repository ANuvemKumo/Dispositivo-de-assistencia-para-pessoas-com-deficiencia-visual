# Visão Ativa

Protótipo modular de visão assistiva: recebe imagens JPEG de ESP32-S3 ou upload manual, detecta regiões faciais, classifica cores predominantes, tenta reconhecer texto e oferece o resultado em uma API e interface Flet.

## Arquitetura

ESP32 ou cliente Flet → FastAPI → OpenCV (redimensionamento, rosto, cor) + Tesseract OCR → SQLite/arquivos → Edge-TTS → Flet. O cliente Android comunica com um backend separado; não empacotamos OpenCV nem Tesseract no APK.

## Requisitos e instalação

Python 3.11 e Tesseract com idioma português são recomendados. No Windows:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Abra `http://localhost:8000/docs`. Em outro terminal, rode `python -m frontend.main`. Configure `VISION_API_URL` quando a API estiver em outro computador.

## Uso com e sem ESP32

O ESP32 deve usar o IP LAN do computador como servidor. Exemplo de integração está em `esp32/exemplos/camera_post.ino`; consulte `Documentação/esp32.md` para o formato de upload esperado e detalhes de placa. Para o fluxo local sem web, adicione imagens a `data/images/test/` e execute `python -m backend.vision.local_image_check`; o terminal mostra rostos, cor predominante e texto. JPEG, PNG e WebP até 8 MiB são aceitos pela API.

## Configuração

Variáveis principais: `DATABASE_PATH`, `DATA_DIR`, `MAX_UPLOAD_BYTES`, `MAX_IMAGE_WIDTH`, `MAX_IMAGE_HEIGHT`, `OCR_LANGUAGE`, `TTS_VOICE`, `IMAGE_RETENTION_HOURS`, `DEBUG`, `VISION_API_URL`. Valores padrão estão em `backend/config.py`. Edge-TTS precisa de internet; OCR depende do executável Tesseract local.

## Recursos e limitações

Detecção Haar conta faces visíveis como estimativa de pessoas; não reconhece identidades. Cores HSV são predominâncias aproximadas. OCR usa Tesseract externo e pode retornar vazio se ausente. Edge-TTS depende de conectividade. HTTP foi pensado para LAN confiável; não exponha o servidor publicamente sem TLS e controles adicionais. A limpeza de imagens antigas ocorre no início do backend.

## Android

O frontend é cliente remoto e precisa apontar para o IP do backend. `buildozer.spec` acompanha uma base Kivy, não empacota automaticamente Flet; veja [Buildozer](Documentação/buildozer.md) e valide o método de empacotamento Flet para a versão escolhida.

## Estrutura

`backend/` API, serviços, visão, banco e áudio; `frontend/` cliente; `esp32/` exemplo; `data/` artefatos locais; `Documentação/` guias; `tests/` reservado para suíte automatizada.

Leia [Documentação/README.md](Documentação/README.md) para guias de API, arquitetura, bibliotecas, ESP32 e solução de problemas. O roteiro manual está em [Documentação/fluxo_de_testes.md](Documentação/fluxo_de_testes.md).
