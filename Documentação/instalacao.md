# Instalação

Requer Python 3.11, Tesseract OCR instalado no sistema (idiomas `por` e `eng`) e conexão de rede para Edge-TTS. No Windows: `py -3.11 -m venv .venv`, `.venv\Scripts\Activate.ps1`, `pip install -r requirements.txt`. Instale Tesseract separadamente e inclua-o no PATH. Inicie API com `uvicorn backend.main:app --host 0.0.0.0 --port 8000`; em outro terminal execute `python -m frontend.main`. Configure `VISION_API_URL` no cliente.
