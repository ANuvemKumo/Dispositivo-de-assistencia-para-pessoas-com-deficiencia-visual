# ESP32

O sketch `esp32/exemplos/camera_post/camera_post.ino` está configurado para a placa **Freenove ESP32-S3-WROOM com OV5640**. Ele inicializa a câmera, captura JPEGs e envia cada quadro como multipart `file` para `POST /api/frame`.

Edite `WIFI_SSID`, `WIFI_PASSWORD` e `SERVER_URL`. Use uma rede Wi-Fi **2,4 GHz** e informe o IP LAN do computador que executa o container, por exemplo `http://192.168.1.10:8000/api/frame`; `localhost` não funciona na placa. Publique as portas `8000` e `8550` no Docker, conecte a ESP32 e o computador à mesma rede e permita a porta `8000` no firewall.

O sketch escolhe VGA quando há PSRAM e QVGA sem PSRAM, envia um quadro por ciclo e registra etapas de boot, estado do sensor, conexão Wi-Fi e código HTTP no Monitor Serial a 115200 baud. Se a inicialização da câmera falhar, mantém o diagnóstico no Serial e aguarda reset manual em vez de reiniciar em ciclo. Para outra placa ESP32-S3, confirme o mapa GPIO e ajuste as constantes. Veja [sistema da câmera ESP32](sistema_camera_esp32.md) e [execução em Docker](teste_interface_imagens.md).

## Diagnóstico pelo Monitor Serial

Configure o Monitor Serial para **115200 baud**. O firmware informa motivo do reset, modelo/revisão do chip, PSRAM, GPIOs escolhidos, resultado da inicialização do sensor, IP Wi-Fi, tamanho de cada quadro e status HTTP.

O sketch não chama `ESP.restart()` quando a câmera falha: registra o código e nome retornados por `esp_camera_init()` e aguarda um reset manual. No log enviado, `RTC_SW_CPU_RST` é compatível com o reinício explícito da versão anterior do sketch. Se o novo log indicar falha de inicialização, confirme que a placa é a Freenove ESP32-S3-WROOM; o perfil GPIO não pode ser inferido apenas do nome do módulo S3-WROOM.
