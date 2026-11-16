# Gerar o APK com Docker

O frontend móvel consulta o backend publicado no Render. Python 3.11, Java 17 e
Flutter 3.24.5 são usados somente pelo container de build; não precisam estar
instalados no computador. O container instala o Android SDK e aceita as licenças
na primeira execução, que pode demorar.

Na raiz do repositório:

```bash
docker build -f frontend/Dockerfile.android -t visao-ativa-apk-builder frontend
mkdir -p frontend/build frontend/.android-sdk/sdk
docker run --rm \
  -v "$PWD/frontend/build:/app/build" \
  -v "$PWD/frontend/.android-sdk/sdk:/root/Android/sdk" \
  visao-ativa-apk-builder
```

O APK é gravado em `frontend/build/apk/app-release.apk`. O volume de cache evita
baixar novamente o Android SDK em cada build; o Flutter já fica na imagem.
