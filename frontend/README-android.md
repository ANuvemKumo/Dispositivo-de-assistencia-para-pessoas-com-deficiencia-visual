# Gerar e atualizar o APK com Docker

O frontend móvel consulta o backend publicado no Render. Python 3.12, Java 17 e
Flutter 3.44.7 são usados somente pelo container de build; não precisam estar
instalados no computador. O container instala o Android SDK e aceita as licenças
na primeira execução, que pode demorar.

## Primeiro build

Na raiz do repositório, construa a imagem do ambiente Android e crie as pastas
para o APK e para o cache do Android SDK:

```bash
docker build --network=host \
  -f frontend/Dockerfile.android \
  -t visao-ativa-apk-builder frontend
mkdir -p frontend/build frontend/.android-sdk/sdk
```

O `--network=host` também vale durante o `pip install` executado dentro do
Dockerfile, que precisa buscar `fleat` no GitHub. No Docker Desktop, habilite
**Settings → Resources → Network → Enable host networking** (requer Docker
Desktop 4.34 ou mais recente). Se essa opção não estiver disponível, configure
`"dns": ["1.1.1.1", "8.8.8.8"]` nas configurações **Docker Engine** do Docker
Desktop, aplique a alteração e reinicie-o; depois rode o `docker build` sem
`--network=host`.

Em seguida, gere o APK:

```bash
mkdir -p "$HOME/.cache/visao-ativa/dart-pub"
docker run --rm \
  --dns 1.1.1.1 \
  --dns 8.8.8.8 \
  -v "$PWD/frontend/build:/app/build" \
  -v "$PWD/frontend/.android-sdk/sdk:/root/Android/sdk" \
  -v "$HOME/.cache/visao-ativa/dart-pub:/root/.pub-cache" \
  -v "$PWD/frontend/image_analysis.py:/app/image_analysis.py:ro" \
  visao-ativa-apk-builder
```

O APK é gravado em `frontend/build/apk/app-release.apk`. Os parâmetros `--dns`
usam servidores DNS explícitos, necessários neste ambiente para o Gradle baixar
seus arquivos. O volume do Android SDK mantém o SDK entre execuções, e o Flutter
permanece instalado na imagem Docker. O cache do Dart/Flutter também é mantido
fora do container; o script atualiza as dependências Pub antes de empacotar o
app, pois o projeto gerado guarda referências a esse cache.

A configuração do Wi-Fi da câmera é feita dentro do aplicativo pelo Bluetooth
LE. Toque em **Configurar Wi-Fi da ESP32**, procure `Visao-Ativa-ESP32`, digite
SSID e senha e toque em **Enviar**. O nome da rede é digitado manualmente; assim,
o app não precisa pesquisar redes Wi-Fi do celular nem abrir Chrome. No Android
12 ou superior o app solicita a permissão **Dispositivos próximos** para BLE e
não pede localização. No Android 11 ou anterior, o próprio Android exige a
permissão e os Serviços de localização ativos para buscar dispositivos BLE; o
app não lê nem usa a posição. Ative apenas o Bluetooth do celular e faça a
conexão no app. Se já conectou o ESP32 pelas configurações do Android,
desconecte-o ali antes de procurar pelo app.

O build gera um APK para celulares Android ARM64 (`arm64-v8a`), arquitetura dos
aparelhos atuais. Para incluir telefones antigos de 32 bits ou emuladores x86,
ajuste `--arch` em `frontend/build-apk.sh`; isso aumenta o trabalho e a memória
usados no build.

A leitura em voz alta usa o endpoint `/api/speech` do backend no Render, que
tenta gerar voz neural online com Edge-TTS. Se o serviço estiver indisponível,
o backend usa eSpeak NG localmente. Também é possível escolher a voz em
português instalada no próprio Android. Se necessário, instale uma voz em
português nas configurações de texto para voz do celular.

Em **Ajustes**, escolha **Voz do backend** (Edge-TTS com fallback local) ou a voz do sistema Android. O app
requer Android 7 (API 24) ou posterior; o Moto Edge 20 com Android 15 é compatível.
Para ativar a voz do celular, abra **Configurações → Acessibilidade → Saída de texto para fala**,
selecione um mecanismo (por exemplo, Mecanismo de conversão de texto em voz do Google),
escolha **Português (Brasil)** e toque em **Reproduzir** para confirmar. Se a voz não estiver
instalada, use **Instalar dados de voz** e baixe Português (Brasil).

O ajuste **Não carregar imagens no app** deixa de baixar os quadros processados
e mostra primeiro os dados de reconhecimento. A ESP32 e o backend continuam
enviando e analisando imagens normalmente.

Em **Ajustes**, **Filtrar texto** remove sequências que não correspondem a
palavras do dicionário português antes de exibir ou ler o texto reconhecido.
Nomes próprios e palavras incomuns podem ser removidos; desligue o filtro se
isso acontecer.

O APK também precisa declarar a consulta Android `TTS_SERVICE` para encontrar mecanismos de
voz em Android 11 ou posterior. O build injeta essa consulta no manifesto gerado pelo Flet.
Reconstrua a imagem Docker Android se alterar `frontend/patch_android_tts_query.py`.
O script executa uma segunda compilação Gradle depois de inserir a consulta. Aguarde a mensagem
final `APK final com a consulta TTS atualizado`; a primeira mensagem de sucesso do Flet ainda
corresponde ao APK intermediário.

A voz do sistema costuma soar mais natural quando há uma voz de alta qualidade instalada.
Os controles automáticos de nome e de texto são independentes; o
botão manual **Ouvir nome e texto** continua lendo os dois tipos de conteúdo.
Use **Ajuste da tela** para reduzir/ampliar a interface e criar margens de
segurança, como no ajuste de área visível de uma TV.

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

O app exibe uma barra de progresso e a mensagem **Enviando a imagem e
analisando…** durante o teste com imagem. A configuração de consulta ao serviço
Android de texto para voz fica em `frontend/pyproject.toml`; por isso, essa
alteração exige reconstruir a imagem Docker antes do próximo APK.

Quando o build terminar, transfira o novo
`frontend/build/apk/visao-ativa-mobile.apk` para o celular e instale-o para usar a
versão atualizada do app.

Reconstrua a imagem Docker quando alterar `frontend/pyproject.toml`,
`frontend/Dockerfile.android`, `frontend/build-apk.sh` ou
`frontend/patch_android_tts_query.py`. A integração BLE usa
Flet 0.86.5, `fleat` e Pyjnius; o script prepara os arquivos Android do `fleat`
antes de cada build do APK. Ele remove os arquivos Gradle Groovy antigos
deixados pelo Flet 0.25.2, que poderiam prevalecer sobre os arquivos Kotlin DSL
novos, limita o heap do Gradle a 2 GB, usa um worker e mantém o compilador Kotlin
no mesmo processo para reduzir o pico de memória. Também fixa o runtime Android em
CPython 3.12 para corresponder à versão usada na compilação dos pacotes Python.
O ajuste preserva o APK existente, o SDK e os caches baixados:

```bash
docker build --network=host -f frontend/Dockerfile.android -t visao-ativa-apk-builder frontend
```

Alterações apenas no backend publicado no Render normalmente não exigem um novo
APK, desde que o endereço do backend e o formato da API continuem os mesmos.
