# OCR

O protótipo usa pytesseract como ponte para Tesseract OCR: é simples e leve, mas precisa do executável e dos pacotes linguísticos instalados no sistema. Pré-processamento OpenCV aplica escala de cinza e limiarização; `image_to_string(..., lang="por+eng")` extrai linhas únicas. `OCR_LANGUAGE` configura idiomas. Sem Tesseract a API continua respondendo com lista vazia e loga aviso. Referência: https://tesseract-ocr.github.io/.
