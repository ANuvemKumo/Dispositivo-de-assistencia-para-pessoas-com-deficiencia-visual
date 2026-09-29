# Arquitetura

ESP32 envia JPEG via Wi-Fi/HTTP para FastAPI. O serviço valida e redimensiona a imagem, executa módulos OpenCV, grava resultados SQLite e tenta gerar MP3 com Edge-TTS. O Flet consome a API e oferece envio de imagens de teste. Android é cliente remoto; processamento pesado permanece no servidor.

Bluetooth é uma extensão futura. A separação entre transporte (HTTP Wi-Fi) e serviço de análise permite substituir a entrada sem alterar os módulos de visão.
