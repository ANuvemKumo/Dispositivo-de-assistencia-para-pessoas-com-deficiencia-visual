# Teste visual de análise de imagem

Este teste abre uma interface Flet no navegador para selecionar uma imagem e executar o mesmo pipeline do backend: cores predominantes, rostos, pessoas e texto (OCR). A imagem processada e os resultados aparecem na tela. A interface chama `backend.services.analysis_service.analyze` diretamente; não é necessário iniciar a API nem a ESP32.

## Executar com Docker

Na raiz do projeto, construa a imagem com a dependência opcional de reconhecimento facial:

```bash
docker build --build-arg INSTALL_FACE_RECOGNITION=1 -t visao-ativa-face .
```

Antes de iniciar o container, cadastre referências em `data/faces/`, usando uma pasta por pessoa. Coloque uma ou mais fotos nítidas, com exatamente um rosto, dentro de cada pasta:

```text
data/faces/
├── Ana/
│   ├── foto1.jpg
│   └── foto2.jpg
└── Carlos/
    └── foto1.jpg
```

O nome da pasta é o nome exibido quando a pessoa for reconhecida. O diretório `data/faces/` é excluído da imagem Docker, então será montado no container como somente leitura.

Inicie a interface e publique a porta `8550`:

```bash
docker run --rm -it -p 8550:8550 \
  -v "$(pwd)/data/faces:/app/data/faces:ro" \
  visao-ativa-face python -m frontend.image_analysis_test
```

Abra [http://localhost:8550](http://localhost:8550) no navegador, selecione uma imagem e aguarde o processamento. Para encerrar, pressione `Ctrl+C` no terminal ou pare o container.

O programa gera uma chave temporária para assinar os uploads quando `FLET_SECRET_KEY` não estiver definida. Se quiser fornecer uma chave fixa, passe-a ao container:

```bash
docker run --rm -it -p 8550:8550 \
  -e FLET_SECRET_KEY="sua-chave-aleatoria" \
  -v "$(pwd)/data/faces:/app/data/faces:ro" \
  visao-ativa-face python -m frontend.image_analysis_test
```

Também é possível executar em segundo plano:

```bash
docker run -d --name visao-ativa-teste -p 8550:8550 \
  -v "$(pwd)/data/faces:/app/data/faces:ro" \
  visao-ativa-face python -m frontend.image_analysis_test
```

Para encerrar esse modo:

```bash
docker stop visao-ativa-teste
docker rm visao-ativa-teste
```

Os uploads ficam temporariamente em `/tmp` dentro do container e são removidos após a análise. O tamanho máximo aceito é 8 MiB, conforme a configuração do projeto.

## Resultados

- **Pessoas detectadas**: contagem estimada pelo detector HOG do OpenCV.
- **Rostos detectados**: regiões encontradas pelo Haar Cascade.
- **Identidades**: compara cada rosto detectado com as referências em `/app/data/faces`. Exibe o nome da pasta correspondente ou **Rosto desconhecido** quando não houver correspondência aceita. Se o banco estiver ausente ou vazio, todos os rostos serão marcados como desconhecidos.
- **Cores predominantes**: classificação aproximada das cores da imagem.
- **Texto encontrado**: linhas extraídas pelo Tesseract. Se não houver texto legível, ou se o OCR falhar, a lista pode ficar vazia.

O container já inclui Tesseract e os idiomas português e inglês. Os resultados variam com iluminação, resolução, ângulo e qualidade da imagem; são estimativas, não garantias.
