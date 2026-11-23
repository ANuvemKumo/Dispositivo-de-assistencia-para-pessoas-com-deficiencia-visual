# Instalação

Requer Python 3.11, Tesseract OCR (idiomas `por` e `eng`), eSpeak NG e LAME. No Windows: `py -3.11 -m venv .venv`, `.venv\Scripts\Activate.ps1`, `pip install -r requirements.txt`. Instale Tesseract, eSpeak NG e LAME separadamente e inclua-os no PATH; ou use a imagem Docker, que instala essas ferramentas. Inicie API com `uvicorn backend.main:app --host 0.0.0.0 --port 8000`; em outro terminal execute `python -m frontend.main`. Configure `VISION_API_URL` no cliente.
