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
  H --> J[Edge-TTS em português]
  J -. indisponível .-> X[eSpeak NG local]
  I --> K[Flet]
  J --> K
  K --> L[Usuário]
```

```mermaid
flowchart LR
  ESP[ESP32 / teste local] -->|HTTP upload| API[FastAPI]
  API --> V[Serviços de visão OpenCV]
  V --> DB[(SQLite)]
  V --> TTS[Edge-TTS]
  TTS -. indisponível .-> LOCAL[eSpeak NG local]
  API <-->|HTTP JSON/imagens/áudio| APP[Flet desktop/Android]
```
