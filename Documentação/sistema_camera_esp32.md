# Sistema de análise por câmera ESP32

## Objetivo

O sistema recebe imagens da câmera ESP32-CAM, analisa cada quadro no computador e mostra a leitura atual na interface Flet. O usuário acompanha a câmera pelo navegador; não seleciona nem envia imagens manualmente pela tela.

## Componentes

1. **ESP32-S3-WROOM com OV5640:** captura imagens JPEG em uma placa com interface DVP.
2. **FastAPI:** recebe cada imagem em `POST /api/frame`, valida e redimensiona o JPEG, executa o pipeline de visão, salva o quadro e os resultados e gera áudio quando disponível.
3. **Flet:** consulta `GET /api/health` e `GET /api/results/latest`, baixa a imagem processada e atualiza a tela sem recarregar a página.
4. **Docker:** executa API e Flet no mesmo container pelo comando documentado em [Aplicação de câmera ESP32 no Docker](teste_interface_imagens.md).

```text
ESP32-CAM ── JPEG multipart /api/frame ──> FastAPI
                                             │
                             OpenCV · Haar · HOG · OCR · cores
                                             │
                  arquivos + SQLite + áudio │ GET /api/results/latest
                                             ▼
                                     Flet no navegador
```

O transporte é uma sequência de quadros JPEG enviados por HTTP POST. Não é um fluxo de vídeo MJPEG contínuo. A interface consulta o backend e só baixa a imagem quando o timestamp da análise muda.

## Fluxo de um quadro

1. A ESP32 conecta ao Wi-Fi e inicializa a câmera com o perfil GPIO correspondente à placa.
2. A cada ciclo, captura um JPEG e envia o campo multipart `file` para `http://IP_DO_COMPUTADOR:8000/api/frame`.
3. A API rejeita tipos não aceitos ou imagens acima de 8 MiB, redimensiona a imagem e executa detecção de rostos e pessoas, cores predominantes e OCR.
4. A API salva as imagens original e processada e atualiza o resultado mais recente. O app solicita a fala apenas quando o texto reconhecido muda.
5. A interface Flet consulta o resultado. Quando recebe um timestamp novo, exibe a imagem processada, os dados e o nome reconhecido caso o banco facial opcional esteja disponível.

## Dados e serviços

- `POST /api/frame`: entrada das imagens da ESP32.
- `GET /api/health`: indica se a API está ativa e se recebeu ao menos um quadro.
- `GET /api/results/latest`: resultado JSON mais recente, incluindo contagens, cores, texto, URLs das imagens e áudio e duração da análise.
- `GET /api/images/{nome}`: disponibiliza a imagem original ou processada.
- `GET /api/audio/{nome}`: disponibiliza o MP3 gerado.
- `data/images/`: imagens recentes, removidas depois do período de retenção configurado.
- `data/database/vision_assistive.db`: histórico das análises.
- `data/audio/`: arquivos de áudio gerados.
- `data/faces/`: referências locais opcionais para reconhecimento de identidades.

## Execução em Docker

Construa a imagem com reconhecimento facial opcional e publique as portas da API e da interface:

```bash
docker build --build-arg INSTALL_FACE_RECOGNITION=1 -t visao-ativa-face .

docker run --rm -it \
  -p 8550:8550 \
  -p 8000:8000 \
  -v "$(pwd)/data/faces:/app/data/faces:ro" \
  -v "$(pwd)/data/images:/app/data/images" \
  -v "$(pwd)/data/audio:/app/data/audio" \
  -v "$(pwd)/data/database:/app/data/database" \
  visao-ativa-face python -m frontend.image_analysis_test
```

A interface fica em `http://localhost:8550`; a ESP32 envia quadros para `http://IP_LAN_DO_COMPUTADOR:8000/api/frame`. Para detalhes de montagem e configuração, consulte o [guia Docker da interface](teste_interface_imagens.md).

## Configuração do firmware

O sketch [`esp32/exemplos/camera_post/camera_post.ino`](../esp32/exemplos/camera_post/camera_post.ino) inclui um perfil GPIO para a placa **Freenove ESP32-S3-WROOM** e mensagens seriais de inicialização, câmera, Wi-Fi e envio HTTP. Antes de carregar, informe as credenciais do Wi-Fi e o IP LAN do computador em `SERVER_URL`. A placa e o computador que executa o Docker precisam estar na mesma rede, e a porta `8000` precisa estar acessível pelo firewall.

O módulo ESP32-S3-WROOM não determina sozinho a ligação entre os GPIOs e a câmera. Para outra fabricante/modelo, ajuste o perfil conforme o pinout da placa. Não use as credenciais de exemplo em uma rede real.

## Limitações

- A taxa de quadros depende do tempo que a análise leva e da qualidade da rede. A API processa uma imagem por vez por requisição.
- Detecção de rosto não garante que todas as pessoas sejam encontradas. Identificação depende do pacote opcional e das fotos em `data/faces/`.
- OCR e cores são estimativas dependentes da iluminação, resolução e conteúdo do quadro.
- HTTP não criptografa o tráfego; mantenha o protótipo em uma rede local confiável e não publique essas portas diretamente na internet.
- A síntese padrão do backend usa Kokoro ONNX com voz brasileira `pf_dora`. O app também pode usar a voz instalada no Android quando essa opção é selecionada ou se a API de fala estiver indisponível.
