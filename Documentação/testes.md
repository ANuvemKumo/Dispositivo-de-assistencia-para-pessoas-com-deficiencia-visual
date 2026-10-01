# Teste local de imagens

Este fluxo roda a identificação diretamente no computador e imprime o resultado no terminal. Não inicia FastAPI, Flet nem qualquer página web.

1. Coloque uma ou mais imagens em `data/images/test/` (JPG, JPEG, PNG, WebP ou BMP).
2. Ative o ambiente virtual do projeto e instale `requirements.txt`.
3. Para OCR, instale também o aplicativo Tesseract no sistema e os idiomas português (`por`) e inglês (`eng`).
4. Na raiz do projeto, execute `python -m backend.vision.local_image_check`.
5. Confira para cada arquivo os campos **Rostos**, **Cor predominante** e **Texto encontrado**.

Para analisar outra pasta: `python -m backend.vision.local_image_check "C:\\caminho\\das\\imagens"`.

O comando retorna código de saída 0 se processou todas as imagens, 1 se não havia imagens ou ocorreu falha, e 2 se a pasta não existe. Imagem inválida é reportada sem interromper a análise das demais. Se Tesseract não estiver instalado, OCR aparece vazio e um aviso é registrado no terminal.

Para testar os módulos automatizados separadamente: `python -m pytest tests/`.
