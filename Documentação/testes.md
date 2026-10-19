# Teste local de imagens

Este fluxo roda a identificação e imprime o resultado no terminal. Não inicia FastAPI, Flet nem qualquer página web.

## Opção 1: executar no computador

1. Coloque uma ou mais imagens em `data/images/test/` (JPG, JPEG, PNG, WebP ou BMP).
2. Ative o ambiente virtual do projeto e instale `requirements.txt`.
3. Para OCR, instale também o aplicativo Tesseract no sistema e os idiomas português (`por`) e inglês (`eng`).
4. Na raiz do projeto, execute `python -m backend.vision.local_image_check`.
5. Confira para cada arquivo os campos **Rostos**, **Cor predominante** e **Texto encontrado**.

Para analisar outra pasta: `python -m backend.vision.local_image_check "C:\\caminho\\das\\imagens"`.

## Opção 2: executar com Docker

1. Na raiz do projeto, construa a imagem do backend:
   ```bash
   docker build -t visao-ativa .
   ```
2. Coloque as imagens em `data/images/test/`.
3. Execute a análise dentro do container, montando o diretório `data/` do projeto:
   ```bash
   docker run --rm -it -v "$(pwd)/data:/app/data" visao-ativa python -m backend.vision.local_image_check
   ```
4. Confira para cada arquivo os campos **Rostos**, **Cor predominante** e **Texto encontrado**.

Para analisar outra pasta dentro do container, monte a pasta desejada no mesmo caminho e informe o diretório:

```bash
docker run --rm -it -v "$(pwd)/data:/app/data" visao-ativa python -m backend.vision.local_image_check "/app/data/minhas-imagens"
```

O comando retorna código de saída 0 se processou todas as imagens, 1 se não havia imagens ou ocorreu falha, e 2 se a pasta não existe. Imagem inválida é reportada sem interromper a análise das demais. Se Tesseract não estiver instalado, OCR aparece vazio e um aviso é registrado no terminal.

Para testar os módulos automatizados separadamente: `python -m pytest tests/`.
