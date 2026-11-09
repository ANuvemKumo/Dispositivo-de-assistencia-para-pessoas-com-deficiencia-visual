# Comunicação Wi-Fi

Wi-Fi com HTTP transporta quadros JPEG da ESP32 para `POST /api/frame` em multipart, campo `file`. A interface Flet consulta o resultado mais recente pela API; ela não envia arquivos. A ESP32 e o computador devem estar na mesma LAN, com a porta 8000 liberada no firewall. O navegador abre a interface pela porta 8550. HTTP não criptografa; mantenha o protótipo em rede confiável.
