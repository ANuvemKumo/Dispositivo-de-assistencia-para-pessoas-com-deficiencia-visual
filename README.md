# Visão Ativa

## Apresentação

O Visão Ativa é um protótipo de assistência visual que captura imagens do ambiente e apresenta informações sobre elas em formato visual e sonoro. Seu objetivo é oferecer às pessoas com deficiência visual dados complementares sobre a cena, como a presença de pessoas, cores predominantes e textos visíveis, por meio de uma interface acessível e de descrições em áudio. O sistema é experimental e não substitui recursos de orientação ou assistência especializados.

## Tecnologias de desenvolvimento

O processamento do servidor e a interface foram desenvolvidos em Python 3.11. FastAPI implementa a API que recebe as imagens, e Uvicorn executa o servidor HTTP. OpenCV e NumPy são usados na leitura e no processamento dos quadros, incluindo detecção de rostos e pessoas e estimativa de cores. A extração de texto é realizada pelo Tesseract OCR, integrado ao Python por pytesseract. Pillow dá suporte ao tratamento de imagens, enquanto Pydantic estrutura e valida os dados de resposta. A comunicação entre a interface e a API utiliza HTTPX, e python-multipart permite receber os quadros enviados como formulário multipart.

A interface foi construída com Flet e apresenta as análises em um navegador de computador ou dispositivo móvel. O backend usa Edge-TTS para sintetizar fala neural em português brasileiro e recorre ao eSpeak NG local quando o serviço remoto está indisponível. Isso evita carregar modelos pesados no Render. Os resultados e o histórico são armazenados em SQLite, por meio da biblioteca padrão do Python. A imagem Docker padrão inclui `face-recognition` e `dlib` para comparar quadros com a galeria facial configurada no disco local ou sincronizada do Cloudflare R2.


O firmware da câmera foi escrito em C++ usando o framework Arduino para ESP32. Ele utiliza as bibliotecas esp_camera para capturar imagens, WiFi para conexão à rede sem fio e HTTPClient para enviar cada quadro JPEG à API por uma requisição HTTP POST. O projeto usa Docker para empacotar o ambiente do servidor e executar a API e a interface. A porta 8000 recebe as imagens e fornece os resultados; a porta 8550 disponibiliza a interface web.

## Hardware e funcionamento

O dispositivo de captura de referência é uma placa Freenove ESP32-S3-WROOM com câmera OV5640 e memória PSRAM. A placa conecta-se a uma rede Wi-Fi de 2,4 GHz e envia imagens JPEG ao computador que executa o servidor. A correspondência entre os pinos GPIO e a câmera depende da placa utilizada; por isso, o firmware contém o perfil de ligação da placa Freenove adotada no protótipo. O computador atua como unidade de processamento e armazenamento, e um navegador exibe a interface.

O fluxo começa com a captura de um quadro pela ESP32 e seu envio para o endpoint `POST /api/frame`. A API valida a imagem e aciona os módulos de visão computacional e OCR. O sistema salva as imagens e os dados da análise, atualiza o resultado mais recente e, quando há descrição disponível, pode gerar áudio. A interface Flet consulta a API e apresenta a imagem analisada, o texto reconhecido, as cores predominantes, as detecções e os controles de reprodução. O transporte ocorre por quadros JPEG independentes, não por um fluxo de vídeo MJPEG contínuo.

## Visualização do projeto

### Protótipo em 3D

| Visão frontal | Visão traseira |
| --- | --- |
| ![Modelo 3D da NewVision visto pela frente](Documentação/3D_NewVision_Frente.png) | ![Modelo 3D da NewVision visto por trás](Documentação/3D_NewVision_Trás.png) |

### Circuito eletrônico

O diagrama reúne a ESP32 com câmera, a fonte de alimentação, a bateria e o módulo de carregamento utilizados pelo dispositivo.

![Circuito da NewVision](Documentação/Circuito_NewVision.png)

### Desenhos técnicos

| Carcaça | Tampa |
| --- | --- |
| ![Desenho técnico da carcaça da NewVision](Documentação/Desenho_Tecnico_NewVision.png) | ![Desenho técnico da tampa da NewVision](Documentação/Desenho_Tecnico_Tampa.png) |

### Execução do reconhecimento facial

Os registros abaixo mostram o carregamento da base de referências faciais e a identificação de pessoas durante a execução do sistema.

| Carga inicial das referências | Comparação facial em execução |
| --- | --- |
| ![Terminal mostrando o carregamento das imagens faciais](Documentação/image.png) | ![Terminal mostrando a identificação facial em execução](Documentação/image-1.png) |

## Sumário das documentações

O [índice da documentação](Documentação/README.md) apresenta a organização dos materiais do projeto. A [arquitetura](Documentação/arquitetura.md) descreve os componentes e suas relações, enquanto o [fluxograma](Documentação/fluxograma.md) representa visualmente o processamento de cada quadro. O documento sobre [dependências](Documentação/dependencias.md) registra as bibliotecas e ferramentas utilizadas.

As orientações para preparar e executar o sistema estão em [instalação](Documentação/instalacao.md), [Docker](Documentação/docker.md) e [aplicação de câmera ESP32 no Docker](Documentação/teste_interface_imagens.md). A documentação da [API](Documentação/api.md) detalha os endpoints; os textos sobre [FastAPI](Documentação/fastapi.md) e [Flet](Documentação/flet.md) apresentam as tecnologias usadas no servidor e na interface. O [fluxo de testes](Documentação/fluxo_de_testes.md) descreve a verificação manual integrada, e o guia de [testes](Documentação/testes.md) apresenta a análise local de imagens. Para falhas de execução, consulte a seção de [solução de problemas](Documentação/troubleshooting.md).

O hardware e as comunicações são descritos em [sistema de câmera ESP32](Documentação/sistema_camera_esp32.md) e [ESP32](Documentação/esp32.md), que explicam a captura, a configuração e o firmware. A [comunicação Wi-Fi](Documentação/comunicacao_wifi.md) documenta o envio de quadros por HTTP, enquanto [comunicação Bluetooth](Documentação/comunicacao_bluetooth.md) registra essa tecnologia como possibilidade de expansão. O documento de [Android](Documentação/android.md) resume o estado do cliente móvel, e o guia de [Buildozer](Documentação/buildozer.md) explica a configuração experimental de empacotamento.

A descrição visual e a navegação da interface são apresentadas em [Design de Interface de Usuário](Documentação/Design%20de%20Interface%20de%20Usuario.md). Os métodos de visão computacional são detalhados em [OpenCV](Documentação/opencv.md), [reconhecimento de cores](Documentação/reconhecimento_cores.md) e [reconhecimento facial](Documentação/reconhecimento_facial.md), que também esclarece a diferença entre detectar rostos e identificar pessoas. A extração de texto e a síntese de fala são abordadas, respectivamente, em [OCR](Documentação/ocr.md) e [síntese de voz](Documentação/tts_backend.md).

O armazenamento é explicado em [banco de dados](Documentação/banco_de_dados.md) e [SQLite](Documentação/sqlite.md), incluindo o histórico de análises e os artefatos gerados.
