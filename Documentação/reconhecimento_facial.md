# Detecção e reconhecimento facial

O pipeline usa Haar Cascade do OpenCV para contar rostos e `face-recognition`/`dlib` para compará-los com a galeria. No Render, a galeria é lida do bucket privado R2 `faces`, com uma subpasta por pessoa. Localmente, o utilitário experimental continua aceitando `data/faces/`. A contagem pode deixar de incluir pessoas de costas ou fora do quadro. Referência: https://docs.opencv.org/4.x/.

Há também um teste local, opcional e separado para comparar rostos com imagens cadastradas. Ele não altera o pipeline principal nem deve ser usado para controle de acesso ou decisões importantes. O resultado pode errar; valide os limiares e obtenha autorização das pessoas antes de cadastrar imagens faciais. As imagens ficam apenas no diretório local `data/faces/`, ignorado pelo Git.

## Construir a imagem Docker

O Dockerfile instala reconhecimento de identidade por padrão. Para compilar deliberadamente sem essa dependência, use:

```bash
docker build --build-arg INSTALL_FACE_RECOGNITION=0 -t visao-ativa-api .
```

`face-recognition` depende de `dlib`; o Dockerfile limita a compilação a um processo paralelo (`CMAKE_BUILD_PARALLEL_LEVEL=1`) para reduzir o pico de memória do build.

## Cadastrar referências

Crie uma subpasta por pessoa e coloque nela uma ou mais fotos nítidas, com apenas um rosto por foto:

```text
data/faces/
├── Ana/
│   ├── foto1.jpg
│   └── foto2.jpg
└── Carlos/
    └── foto1.jpg
```

O nome da subpasta será o nome candidato exibido. As imagens faciais são dados pessoais: mantenha o diretório protegido e remova as fotos quando não forem mais necessárias.

## Testar uma imagem local no Docker

```bash
docker run --rm -it   -v "$(pwd)/data/faces:/app/data/faces:ro"   visao-ativa-face   python -m backend.vision.camera_face_recognition   --image /app/data/faces/nome_teste.jpg
```

O teste imprime os nomes candidatos e as distâncias no terminal. Para abrir a janela do OpenCV fora do container, acrescente `--display` e configure o encaminhamento gráfico do seu sistema.

## Testar com a ESP32

O firmware de exemplo deste projeto envia quadros JPEG por HTTP POST para `POST /api/frame`; ele não oferece o stream MJPEG na porta 81 usado em alguns firmwares CameraWebServer. Inicie o backend normalmente no computador e, com ele acessível pela rede, execute o teste no container. No Linux, `--network host` permite usar `127.0.0.1`; em Docker Desktop, use `host.docker.internal`:

```bash
# Linux
docker run --rm -it --network host \
  -v "$(pwd)/data/faces:/app/data/faces:ro" \
  visao-ativa-face \
  python -m backend.vision.camera_face_recognition

# macOS/Windows com Docker Desktop
docker run --rm -it \
  -v "$(pwd)/data/faces:/app/data/faces:ro" \
  visao-ativa-face \
  python -m backend.vision.camera_face_recognition \
  --api-url http://host.docker.internal:8000/api/frame/latest
```

Para apontar para outro servidor, passe o endpoint completo:

```bash
docker run --rm -it --network host \
  -v "$(pwd)/data/faces:/app/data/faces:ro" \
  visao-ativa-face \
  python -m backend.vision.camera_face_recognition \
  --api-url http://192.168.1.10:8000/api/frame/latest
```

Por padrão, o modo Docker funciona sem janela gráfica e imprime o resultado no terminal até ser interrompido com `Ctrl+C`. Acrescente `--display` apenas se configurar o encaminhamento gráfico do host; nesse modo, `Q` encerra o programa. `Desconhecido` indica que nenhum candidato passou pelo limite de distância e pela margem configurados. A distância exibida não é uma porcentagem de confiança. Os valores iniciais (`0.50` e `0.05`) são ilustrativos e precisam ser avaliados com imagens reais.
