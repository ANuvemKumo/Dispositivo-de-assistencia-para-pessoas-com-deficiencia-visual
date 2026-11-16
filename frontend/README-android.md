# Gerar e atualizar o APK com Docker

O frontend móvel consulta o backend publicado no Render. Python 3.11, Java 17 e
Flutter 3.24.5 são usados somente pelo container de build; não precisam estar
instalados no computador. O container instala o Android SDK e aceita as licenças
na primeira execução, que pode demorar.

## Primeiro build

Na raiz do repositório, construa a imagem do ambiente Android e crie as pastas
para o APK e para o cache do Android SDK:

```bash
docker build -f frontend/Dockerfile.android -t visao-ativa-apk-builder frontend
mkdir -p frontend/build frontend/.android-sdk/sdk
```

Em seguida, gere o APK:

```bash
docker run --rm \
  --dns 1.1.1.1 \
  --dns 8.8.8.8 \
  -v "$PWD/frontend/build:/app/build" \
  -v "$PWD/frontend/.android-sdk/sdk:/root/Android/sdk" \
  -v "$PWD/frontend/image_analysis.py:/app/image_analysis.py:ro" \
  visao-ativa-apk-builder
```

O APK é gravado em `frontend/build/apk/app-release.apk`. Os parâmetros `--dns`
usam servidores DNS explícitos, necessários neste ambiente para o Gradle baixar
seus arquivos. O volume do Android SDK mantém o SDK entre execuções, e o Flutter
permanece instalado na imagem Docker.

A leitura em voz alta do APK usa o endpoint `/api/speech` do backend no Render.
Depois de atualizar o backend, aguarde o deploy terminar antes de testar a voz no
aplicativo.

O controle de reprodução de áudio do APK é fornecido pelo pacote Flutter
`flet_audio`, declarado em `frontend/pyproject.toml`. Se o APK mostrar
`Unknown control: audio`, reconstrua a imagem Docker e o APK para que essa
dependência entre no projeto Flutter empacotado.

## Alterações no frontend

Depois de editar `frontend/image_analysis.py`, execute novamente o comando
`docker run` acima. O volume montado em `/app/image_analysis.py` faz o build usar
o arquivo atual do computador; assim, não é necessário reconstruir a imagem
Docker para alterações apenas nesse arquivo.

Quando o build terminar, transfira o novo
`frontend/build/apk/app-release.apk` para o celular e instale-o para usar a
versão atualizada do app.

Reconstrua a imagem Docker quando alterar `frontend/pyproject.toml`,
`frontend/Dockerfile.android` ou `frontend/build-apk.sh`:

```bash
docker build -f frontend/Dockerfile.android -t visao-ativa-apk-builder frontend
```

Alterações apenas no backend publicado no Render normalmente não exigem um novo
APK, desde que o endereço do backend e o formato da API continuem os mesmos.
