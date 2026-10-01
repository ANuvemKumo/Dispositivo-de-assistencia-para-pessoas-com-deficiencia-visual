# Fluxo de testes de identificação

## Objetivo

Verificar manualmente o resultado da visão computacional usando arquivos locais, sem ESP32 e sem frontend web. O comando executa a mesma função de análise usada pelo serviço backend.

## Preparação

Coloque suas imagens em `data/images/test/`. Use imagens variadas: uma com rosto visível, uma sem rosto, uma com área de cor predominante fácil de reconhecer e outra com texto legível. Podem ser usados JPG, JPEG, PNG, WebP e BMP. Evite arquivos muito grandes: o pipeline redimensiona para os limites configurados em `backend/config.py`.

Instale as dependências com `pip install -r requirements.txt`. Para testar OCR, instale o Tesseract OCR no sistema operacional e os dados de idioma `por` e `eng`. O pacote Python `pytesseract` sozinho não instala o executável OCR.

## Execução

No terminal, a partir da raiz do repositório:

```bash
python -m backend.vision.local_image_check
```

Uma pasta alternativa pode ser passada como argumento:

```bash
python -m backend.vision.local_image_check ./minhas-imagens
```

## Saída esperada

Para cada imagem, o terminal informa o nome do arquivo, presença e quantidade de rostos, a primeira cor retornada como predominante e as linhas de texto identificadas. Um exemplo ilustrativo:

```text
Imagem: placa.jpg
  Rostos: não (0)
  Cor predominante: branco
  Texto encontrado:
    - SAÍDA
```

Os valores são resultados do processamento, não garantias: rostos parcialmente visíveis, iluminação, contraste e resolução afetam as detecções. A cor é uma estimativa para pixels da imagem, não descrição de um objeto. Se OCR não tiver Tesseract configurado, o terminal registra um aviso e a lista de texto fica vazia.

## Interpretação

- **Rostos** indica quantas regiões faciais o classificador Haar encontrou; não significa reconhecimento de identidade.
- **Cor predominante** mostra a cor mais frequente na classificação HSV. Fundo e iluminação influenciam o resultado.
- **Texto encontrado** lista as linhas extraídas pelo Tesseract, após limpeza simples. Compare com o conteúdo visível da imagem.
- **Erro** em um arquivo não impede que os próximos sejam processados.

Esse roteiro não salva imagem processada nem resultado no banco; serve somente para inspeção local no terminal. Testes automatizados podem ser executados com `python -m pytest tests/`.
