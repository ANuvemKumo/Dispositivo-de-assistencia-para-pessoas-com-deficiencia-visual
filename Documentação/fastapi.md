# FastAPI e Uvicorn

FastAPI implementa endpoints tipados e OpenAPI em `/docs` e `/redoc`; Uvicorn serve a aplicação ASGI. Instalação via requirements. `UploadFile` recebe multipart; `HTTPException` representa falhas. Execução: `uvicorn backend.main:app --host 0.0.0.0 --port 8000`. HTTP local não cifra imagens; não exponha diretamente à internet. Referências: https://fastapi.tiangolo.com/ e https://www.uvicorn.org/.
