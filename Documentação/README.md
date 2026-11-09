# NewVision

## Apresentação

O NewVision é um protótipo de assistência visual que captura imagens do ambiente e apresenta informações sobre elas em formato visual e sonoro. Seu objetivo é oferecer às pessoas com deficiência visual dados complementares sobre a cena, como a presença de pessoas, cores predominantes e textos visíveis, por meio de uma interface acessível e de descrições em áudio. O sistema é experimental e não substitui recursos de orientação ou assistência especializados.

## Tecnologias de desenvolvimento

O processamento do servidor e a interface foram desenvolvidos em Python 3.11. FastAPI implementa a API que recebe as imagens, e Uvicorn executa o servidor HTTP. OpenCV e NumPy são usados na leitura e no processamento dos quadros, incluindo detecção de rostos e pessoas e estimativa de cores. A extração de texto é realizada pelo Tesseract OCR, integrado ao Python por pytesseract. Pillow dá suporte ao tratamento de imagens, enquanto Pydantic estrutura e valida os dados de resposta. A comunicação entre a interface e a API utiliza HTTPX, e python-multipart permite receber os quadros enviados como formulário multipart.

A interface foi construída com Flet e apresenta as análises em um navegador de computador ou dispositivo móvel. Para sintetizar descrições em áudio, o sistema utiliza Edge-TTS, que depende de conexão com a internet. Os resultados e o histórico são armazenados em SQLite, por meio da biblioteca padrão do Python. A identificação de pessoas por comparação facial é um recurso opcional implementado com face-recognition e dlib; sem esse componente, o sistema ainda pode detectar regiões faciais, mas não atribui uma identidade.

O firmware da câmera foi escrito em C++ usando o framework Arduino para ESP32. Ele utiliza as bibliotecas esp_camera para capturar imagens, WiFi para conexão à rede sem fio e HTTPClient para enviar cada quadro JPEG à API por uma requisição HTTP POST. O projeto usa Docker para empacotar o ambiente do servidor e executar a API e a interface. A porta 8000 recebe as imagens e fornece os resultados; a porta 8550 disponibiliza a interface web.

## Hardware e funcionamento

O dispositivo de captura de referência é uma placa Freenove ESP32-S3-WROOM com câmera OV5640 e memória PSRAM. A placa conecta-se a uma rede Wi-Fi de 2,4 GHz e envia imagens JPEG ao computador que executa o servidor. A correspondência entre os pinos GPIO e a câmera depende da placa utilizada; por isso, o firmware contém o perfil de ligação da placa Freenove adotada no protótipo. O computador atua como unidade de processamento e armazenamento, e um navegador exibe a interface.

O fluxo começa com a captura de um quadro pela ESP32 e seu envio para o endpoint `POST /api/frame`. A API valida a imagem e aciona os módulos de visão computacional e OCR. O sistema salva as imagens e os dados da análise, atualiza o resultado mais recente e, quando há descrição disponível, pode gerar áudio. A interface Flet consulta a API e apresenta a imagem analisada, o texto reconhecido, as cores predominantes, as detecções e os controles de reprodução. O transporte ocorre por quadros JPEG independentes, não por um fluxo de vídeo MJPEG contínuo.

## Documentação

As instruções de instalação, configuração da ESP32, execução com Docker, arquitetura e endpoints estão reunidas na [documentação do projeto](Documentação/README.md). O guia específico para iniciar a interface e receber quadros da câmera está em [Aplicação de câmera ESP32 no Docker](Documentação/teste_interface_imagens.md).
