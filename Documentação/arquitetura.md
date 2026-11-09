# Arquitetura

ESP32-CAM envia quadros JPEG em sequência por Wi-Fi/HTTP para FastAPI. O serviço valida e redimensiona cada imagem, executa os módulos de visão, grava resultados em SQLite e tenta gerar MP3 com Edge-TTS. A interface Flet consulta o resultado mais recente e atualiza a imagem e os dados recebidos. Ao iniciar `frontend.image_analysis_test` no Docker, o processo também sobe a API local; publique as portas 8000 e 8550. Android continua como cliente remoto; o processamento pesado permanece no servidor.

Bluetooth é uma extensão futura. A separação entre transporte (HTTP Wi-Fi), API, serviço de análise e interface permite substituir a câmera sem alterar os módulos de visão. Consulte a documentação do [sistema da câmera ESP32](sistema_camera_esp32.md).
