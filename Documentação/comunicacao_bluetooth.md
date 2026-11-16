# Configuração de Wi-Fi por Bluetooth LE

O Bluetooth LE configura a rede usada para enviar imagens; os quadros continuam sendo enviados por HTTP sobre Wi-Fi.

1. Grave `esp32/exemplos/camera_post/camera_post.ino` na placa ESP32-S3.
2. Abra o app e entre em **Ajustes → Configurar Wi-Fi da ESP32**.
3. Em Android, abra o link no Chrome, toque em **Conectar à ESP32** e selecione `Visao-Ativa-ESP32`.
4. Informe SSID e senha. A ESP32 salva os dados em Preferences e tenta entrar na rede.

O app precisa estar servido por HTTPS para o navegador liberar Web Bluetooth. O Chrome para Android é o alvo suportado por esta página; navegadores sem Web Bluetooth não conseguem provisionar o dispositivo. Use uma rede de 2,4 GHz ou hotspot móvel compatível com o ESP32. O Bluetooth permanece anunciando para permitir trocar a rede depois.

O firmware usa o serviço GATT `7d2ea28a-f7bd-485a-bd9d-92ad6ecfe93e`, com características de SSID, senha e aplicação definidas no mesmo arquivo `.ino` e na página `backend/static/wifi_setup.html`.
