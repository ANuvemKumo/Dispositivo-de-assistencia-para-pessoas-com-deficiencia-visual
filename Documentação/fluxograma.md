# Fluxo e arquitetura

```mermaid
flowchart TD
  A[ESP32-S3 captura] --> B[JPEG via Wi-Fi]
  B --> C[FastAPI valida upload]
  C --> D[OpenCV decodifica e redimensiona]
  D --> E[OCR Tesseract]
  D --> F[Detecção facial Haar]
  D --> G[Classificação HSV de cores]
  E --> H[Resultado estruturado]
  F --> H
  G --> H
  H --> I[SQLite e arquivos temporários]
  H --> J[Kokoro ONNX em português]
  I --> K[Flet]
  J --> K
  K --> L[Usuário]
```

```mermaid
flowchart LR
  ESP[ESP32 / teste local] -->|HTTP upload| API[FastAPI]
  API --> V[Serviços de visão OpenCV]
  V --> DB[(SQLite)]
  V --> TTS[Kokoro ONNX]
  API <-->|HTTP JSON/imagens/áudio| APP[Flet desktop/Android]
```
