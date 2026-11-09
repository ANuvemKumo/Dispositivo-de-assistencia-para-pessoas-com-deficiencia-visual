# Aplicação de câmera ESP32 no Docker

O módulo `frontend.image_analysis_test` agora exibe a análise dos quadros enviados pela ESP32. A interface não abre seletor de arquivos: a câmera envia JPEGs ao backend, e a tela consulta os resultados mais recentes.

## 1. Construir a imagem

Na raiz do repositório:

```bash
docker build --build-arg INSTALL_FACE_RECOGNITION=1 -t visao-ativa-face .
```

O argumento instala o reconhecedor facial opcional. Para executar apenas a detecção de rostos, pessoas, cores e texto, construa com `--build-arg INSTALL_FACE_RECOGNITION=0`.

## 2. Iniciar API e interface

```bash
docker run --rm -it \
  -p 8550:8550 \
  -p 8000:8000 \
  -v "$(pwd)/data/faces:/app/data/faces:ro" \
  -v "$(pwd)/data/images:/app/data/images" \
  -v "$(pwd)/data/audio:/app/data/audio" \
  -v "$(pwd)/data/database:/app/data/database" \
  visao-ativa-face python -m frontend.image_analysis_test
```

Esse comando inicia a API FastAPI na porta `8000` e a interface Flet na porta `8550` dentro do mesmo container. Abra [http://localhost:8550](http://localhost:8550). A interface começa em “Aguardando o primeiro quadro do ESP32…” e atualiza quando a API recebe uma imagem.

O diretório `data/faces/` contém uma subpasta por pessoa e fotos de referência. Ele é montado somente para leitura. O banco facial pode ser vazio se a identificação de pessoas não for necessária.

## 3. Configurar a ESP32

Abra `esp32/exemplos/camera_post/camera_post.ino` na Arduino IDE e selecione **ESP32S3 Dev Module** para a placa Freenove ESP32-S3-WROOM. O sketch atual usa o perfil GPIO Freenove; confira a marca do fabricante na sua placa antes de gravar. Preencha:

- `WIFI_SSID` e `WIFI_PASSWORD`;
- `SERVER_URL` com o IP local do computador, por exemplo `http://192.168.1.10:8000/api/frame`.

O computador e a ESP32 precisam estar na mesma rede. O endereço do servidor não pode ser `localhost` nem `127.0.0.1`, pois esses endereços apontariam para a própria placa. Libere a porta `8000` no firewall do computador e carregue o sketch. Abra o Monitor Serial em **115200 baud** para ver a causa de falhas de câmera/Wi-Fi, o IP da placa, o estado do sensor e o código HTTP recebido. Se a câmera não iniciar, o firmware permanece parado e imprime o diagnóstico; não reinicia automaticamente.

Na tela Flet, abra a aba **Câmera** para ver a imagem processada, as cores, o texto e a identificação facial. A aba **Início** indica o estado da câmera e as contagens do quadro mais recente.

## Portas e configuração

| Porta | Serviço | Acesso |
| --- | --- | --- |
| `8000` | FastAPI, recebe quadros e fornece resultados | ESP32 e interface |
| `8550` | Flet no navegador | computador ou telefone na mesma rede |

Variáveis disponíveis:

- `API_PORT`: porta da API local iniciada junto à interface; padrão `8000`.
- `FLET_PORT`: porta web da interface; padrão `8550`.
- `VISION_API_URL`: endereço do backend consultado pela interface; padrão `http://127.0.0.1:8000`.
- `START_LOCAL_API=0`: não inicia a API no processo da interface, útil se o backend estiver em outro servidor.

## Diagnóstico

- **Interface aguarda o primeiro quadro:** confirme o endereço IP em `SERVER_URL`, a conexão Wi-Fi e se a ESP32 recebe HTTP `200`.
- **ESP32 mostra `connection refused`:** a placa alcança o computador, mas não encontra um serviço escutando na porta de destino. Confirme que o container foi iniciado com `-p 8000:8000` e com o comando `python -m frontend.image_analysis_test`; esse módulo inicia a API local. No computador, `curl http://localhost:8000/api/health` deve retornar JSON com `status: ok`. Se falhar, confira `docker ps` e `docker logs <nome-ou-id>` e procure o início do Uvicorn na porta 8000. Se `curl` funcionar, confira se `SERVER_URL` usa o IP LAN correto, se a porta 8000 está liberada no firewall e se a ESP32 está na mesma rede.
- **ESP32 não conecta:** confirme que as portas `8000` e `8550` foram publicadas no `docker run`, que o firewall permite a porta `8000` e que o computador e a placa estão na mesma rede.
- **Backend indisponível na interface:** confira os logs do container. Ao conectar a interface a outro servidor, defina `START_LOCAL_API=0` e passe `VISION_API_URL` com o endereço alcançável pelo container.
- **Rostos aparecem como desconhecidos:** confira a montagem de `data/faces/`, o argumento `INSTALL_FACE_RECOGNITION=1` e o cadastro das fotos de referência.

Os quadros são enviados em sequência por requisições HTTP POST; não é um stream MJPEG. A taxa efetiva depende do tempo de captura, envio e análise de cada quadro.
