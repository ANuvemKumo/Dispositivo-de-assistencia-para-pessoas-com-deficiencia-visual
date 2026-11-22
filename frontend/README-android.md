# Gerar e atualizar o APK com Docker

O frontend móvel consulta o backend publicado no Render. Python 3.12, Java 17 e
Flutter 3.44.7 são usados somente pelo container de build; não precisam estar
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

A configuração do Wi-Fi da câmera é feita dentro do aplicativo pelo Bluetooth
LE. Toque em **Configurar Wi-Fi da ESP32**, procure `Visao-Ativa-ESP32`, digite
SSID e senha e toque em **Enviar**. O nome da rede é digitado manualmente; assim,
o app não precisa pesquisar redes Wi-Fi do celular nem abrir Chrome. No Android
12 ou superior a busca BLE usa as permissões de Bluetooth. Android 11 ou anterior
pode exigir que a permissão de localização seja concedida pelo sistema para
permitir a busca BLE.

O build gera um APK para celulares Android ARM64 (`arm64-v8a`), arquitetura dos
aparelhos atuais. Para incluir telefones antigos de 32 bits ou emuladores x86,
ajuste `--arch` em `frontend/build-apk.sh`; isso aumenta o trabalho e a memória
usados no build.

A leitura em voz alta do APK usa o endpoint `/api/speech` do backend no Render.
Depois de atualizar o backend, aguarde o deploy terminar antes de testar a voz no
aplicativo.

O controle de reprodução de áudio do APK é fornecido pela extensão Flet
`flet-audio`, declarada em `frontend/pyproject.toml`. Se o APK mostrar
`Unknown control: audio`, reconstrua a imagem Docker e o APK para que essa
dependência entre no projeto Flutter empacotado. O player é criado apenas após o
backend retornar uma URL válida de áudio; deixá-lo iniciar com `src` vazio causa
`Audio must have either 'src' or 'src_base64' specified` no cliente Flet.

## Alterações no frontend

Depois de editar `frontend/image_analysis.py`, execute novamente o comando
`docker run` acima. O volume montado em `/app/image_analysis.py` faz o build usar
o arquivo atual do computador; assim, não é necessário reconstruir a imagem
Docker para alterações apenas nesse arquivo.

Quando o build terminar, transfira o novo
`frontend/build/apk/app-release.apk` para o celular e instale-o para usar a
versão atualizada do app.

Reconstrua a imagem Docker quando alterar `frontend/pyproject.toml`,
`frontend/Dockerfile.android` ou `frontend/build-apk.sh`. A integração BLE usa
Flet 0.86.5, `fleat` e Pyjnius; o script prepara os arquivos Android do `fleat`
antes de cada build do APK. Ele remove os arquivos Gradle Groovy antigos
deixados pelo Flet 0.25.2, que poderiam prevalecer sobre os arquivos Kotlin DSL
novos, limita o heap do Gradle a 2 GB, usa um worker e mantém o compilador Kotlin
no mesmo processo para reduzir o pico de memória.
O ajuste preserva o APK existente, o SDK e os caches baixados:

```bash
docker build -f frontend/Dockerfile.android -t visao-ativa-apk-builder frontend
```

Alterações apenas no backend publicado no Render normalmente não exigem um novo
APK, desde que o endereço do backend e o formato da API continuem os mesmos.
