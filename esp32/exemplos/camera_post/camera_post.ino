
/*
 * NewVision / Visão Ativa
 * ESP32-S3-N16R8 + OV5640
 *
 * Captura imagens JPEG e envia para:
 * POST /api/frame
 *
 * Requisitos:
 * - Arduino-ESP32
 * - esp_camera
 * - HTTPClient
 * - WiFi
 */

#include "esp_camera.h"
#include <esp_err.h>
#include <esp_system.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#include <vector>

// =====================================================
// CONFIGURAÇÕES DE REDE
// =====================================================

// Valores iniciais usados apenas quando ainda não houver credenciais salvas.
// Configure a rede pelo app móvel via Bluetooth LE.
String wifiSsid;
String wifiPassword;
Preferences wifiPreferences;
volatile bool wifiCredentialsChanged = false;

static const char* WIFI_SERVICE_UUID = "7d2ea28a-f7bd-485a-bd9d-92ad6ecfe93e";
static const char* WIFI_SSID_UUID = "7d2ea28b-f7bd-485a-bd9d-92ad6ecfe93e";
static const char* WIFI_PASSWORD_UUID = "7d2ea28c-f7bd-485a-bd9d-92ad6ecfe93e";
static const char* WIFI_APPLY_UUID = "7d2ea28d-f7bd-485a-bd9d-92ad6ecfe93e";
static const char* BLE_DEVICE_NAME = "Visao-Ativa-ESP32";

// Endpoint público FastAPI no Render. O painel dashboard.render.com não recebe quadros.
const char* SERVER_URL = "https://dispositivo-de-assistencia-para-pessoas.onrender.com/api/frame";

// =====================================================
// CONFIGURAÇÕES DE TRANSMISSÃO
// =====================================================

// Tempo mínimo entre POSTs completos. A taxa real também depende do Wi-Fi,
// do processamento no Render e da gravação dos quadros no armazenamento.
constexpr uint32_t FRAME_INTERVAL_MS = 250;

constexpr uint16_t HTTP_CONNECT_TIMEOUT_MS = 10000;
// O Render Free pode levar cerca de 50 s para acordar após ficar inativo.
constexpr uint16_t HTTP_READ_TIMEOUT_MS = 65000;

// =====================================================
// PINAGEM DA CÂMERA
// Perfil: Freenove ESP32-S3-WROOM
// =====================================================

constexpr int PWDN_GPIO_NUM = -1;
constexpr int RESET_GPIO_NUM = -1;

constexpr int XCLK_GPIO_NUM = 15;
constexpr int SIOD_GPIO_NUM = 4;
constexpr int SIOC_GPIO_NUM = 5;

constexpr int Y9_GPIO_NUM = 16;
constexpr int Y8_GPIO_NUM = 17;
constexpr int Y7_GPIO_NUM = 18;
constexpr int Y6_GPIO_NUM = 12;
constexpr int Y5_GPIO_NUM = 10;
constexpr int Y4_GPIO_NUM = 8;
constexpr int Y3_GPIO_NUM = 9;
constexpr int Y2_GPIO_NUM = 11;

constexpr int VSYNC_GPIO_NUM = 6;
constexpr int HREF_GPIO_NUM = 7;
constexpr int PCLK_GPIO_NUM = 13;

// =====================================================
// DIAGNÓSTICO: MOTIVO DO RESET
// =====================================================

const char* getResetReasonText(esp_reset_reason_t reason) {

  switch (reason) {

    case ESP_RST_POWERON:
      return "Inicialização por alimentação";

    case ESP_RST_EXT:
      return "Reset externo";

    case ESP_RST_SW:
      return "Reset por software";

    case ESP_RST_PANIC:
      return "Falha crítica (PANIC)";

    case ESP_RST_INT_WDT:
      return "Watchdog de interrupção";

    case ESP_RST_TASK_WDT:
      return "Watchdog de tarefa";

    case ESP_RST_WDT:
      return "Watchdog";

    case ESP_RST_BROWNOUT:
      return "Queda de tensão";

    case ESP_RST_DEEPSLEEP:
      return "Retorno do Deep Sleep";

    default:
      return "Outro motivo";
  }
}

// =====================================================
// INICIALIZAÇÃO DA CÂMERA
// =====================================================

bool initializeCamera() {

  const bool hasPsram = psramFound();

  Serial.println("[CAM] Preparando configuração da câmera...");

  Serial.printf(
    "[CAM] Sensor esperado: OV5640; PSRAM: %s (%u bytes)\n",
    hasPsram ? "detectada" : "não detectada",
    static_cast<unsigned>(ESP.getPsramSize())
  );

  Serial.printf(
    "[CAM] GPIO XCLK=%d SCCB-SDA=%d SCCB-SCL=%d PCLK=%d VSYNC=%d HREF=%d\n",
    XCLK_GPIO_NUM,
    SIOD_GPIO_NUM,
    SIOC_GPIO_NUM,
    PCLK_GPIO_NUM,
    VSYNC_GPIO_NUM,
    HREF_GPIO_NUM
  );

  Serial.printf(
    "[CAM] GPIO D0..D7=%d,%d,%d,%d,%d,%d,%d,%d\n",
    Y2_GPIO_NUM,
    Y3_GPIO_NUM,
    Y4_GPIO_NUM,
    Y5_GPIO_NUM,
    Y6_GPIO_NUM,
    Y7_GPIO_NUM,
    Y8_GPIO_NUM,
    Y9_GPIO_NUM
  );

  camera_config_t config = {};

  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;

  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;

  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;

  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;

  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;

  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;

  config.xclk_freq_hz = 20000000;

  config.pixel_format = PIXFORMAT_JPEG;

  config.frame_size = hasPsram
      ? FRAMESIZE_VGA
      : FRAMESIZE_QVGA;

  config.jpeg_quality = 14;

  config.fb_count = hasPsram ? 2 : 1;

  config.fb_location = hasPsram
      ? CAMERA_FB_IN_PSRAM
      : CAMERA_FB_IN_DRAM;

  config.grab_mode = hasPsram ? CAMERA_GRAB_LATEST : CAMERA_GRAB_WHEN_EMPTY;

  Serial.printf(
    "[CAM] Inicializando driver (frame_size=%s, qualidade JPEG=%d, buffers=%u)...\n",
    hasPsram ? "VGA" : "QVGA",
    config.jpeg_quality,
    static_cast<unsigned>(config.fb_count)
  );

  const esp_err_t result = esp_camera_init(&config);

  if (result != ESP_OK) {

    Serial.printf(
      "[CAM][ERRO] esp_camera_init falhou: 0x%x (%s)\n",
      result,
      esp_err_to_name(result)
    );

    Serial.println(
      "[CAM][DICA] Confira modelo da placa, GPIO, cabo FPC e alimentação."
    );

    return false;
  }

  sensor_t* sensor = esp_camera_sensor_get();

  if (sensor == nullptr) {

    Serial.println(
      "[CAM][ERRO] esp_camera_sensor_get retornou null."
    );

    esp_camera_deinit();

    return false;
  }

  Serial.printf(
    "[CAM] Sensor detectado: PID=0x%04X\n",
    sensor->id.PID
  );

  // A câmera fica montada de cabeça para baixo no suporte do protótipo.
  // As duas inversões giram a imagem 180 graus e mantêm o texto legível.
  sensor->set_vflip(sensor, 1);
  sensor->set_hmirror(sensor, 1);
  Serial.println("[CAM] Orientação corrigida: rotação de 180 graus.");

  Serial.printf(
    "[CAM] Inicialização concluída: JPEG %s.\n",
    hasPsram ? "VGA" : "QVGA"
  );

  return true;
}

// =====================================================
// CONEXÃO WI-FI
// =====================================================

class WifiCredentialCallbacks : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* characteristic) override {
    const String uuid = String(characteristic->getUUID().toString().c_str());
    // Arduino-ESP32 BLECharacteristic::getValue() retorna String.
    const String value = characteristic->getValue();
    if (uuid.equalsIgnoreCase(WIFI_SSID_UUID)) {
      wifiSsid = String(value.c_str());
      wifiPreferences.putString("ssid", wifiSsid);
      Serial.println("[BLE] Nome da rede recebido.");
    } else if (uuid.equalsIgnoreCase(WIFI_PASSWORD_UUID)) {
      wifiPassword = String(value.c_str());
      wifiPreferences.putString("password", wifiPassword);
      Serial.println("[BLE] Senha recebida.");
    } else if (uuid.equalsIgnoreCase(WIFI_APPLY_UUID) && value == "1") {
      wifiCredentialsChanged = true;
    }
  }
};

void initializeBluetoothProvisioning() {
  BLEDevice::init(BLE_DEVICE_NAME);
  BLEDevice::setMTU(128);
  BLEServer* server = BLEDevice::createServer();
  BLEService* service = server->createService(WIFI_SERVICE_UUID);
  BLECharacteristic* ssid = service->createCharacteristic(
    WIFI_SSID_UUID, BLECharacteristic::PROPERTY_WRITE
  );
  BLECharacteristic* password = service->createCharacteristic(
    WIFI_PASSWORD_UUID, BLECharacteristic::PROPERTY_WRITE
  );
  BLECharacteristic* apply = service->createCharacteristic(
    WIFI_APPLY_UUID, BLECharacteristic::PROPERTY_WRITE
  );
  static WifiCredentialCallbacks callbacks;
  ssid->setCallbacks(&callbacks);
  password->setCallbacks(&callbacks);
  apply->setCallbacks(&callbacks);
  service->start();
  BLEAdvertising* advertising = BLEDevice::getAdvertising();
  advertising->addServiceUUID(WIFI_SERVICE_UUID);
  // Publish the GAP name in scan-response data so Android BLE scanners that
  // look up the device by its exact advertised name can find this peripheral.
  advertising->setScanResponse(true);
  advertising->start();
  Serial.println("[BLE] Provisionamento ativo: Visao-Ativa-ESP32.");
}

void connectWiFi() {

  if (WiFi.status() == WL_CONNECTED) {
    return;
  }

  Serial.printf("[WiFi] Conectando à rede configurada");

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);

  if (wifiSsid.isEmpty()) {
    Serial.println("\n[WiFi] Sem credenciais. Configure pelo app via Bluetooth.");
    return;
  }

  WiFi.begin(wifiSsid.c_str(), wifiPassword.c_str());

  uint8_t attempts = 0;

  while (WiFi.status() != WL_CONNECTED) {

    delay(500);

    Serial.print(".");

    if (++attempts >= 20) break;
  }

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("\n[WiFi][AVISO] Falha ao conectar; confirme a rede 2,4 GHz e senha.");
    return;
  }

  Serial.printf(
    "\n[WiFi] Conectado. IP da ESP32: %s\n",
    WiFi.localIP().toString().c_str()
  );

  Serial.printf(
    "[WiFi] Intensidade do sinal: %d dBm\n",
    WiFi.RSSI()
  );

  Serial.printf(
    "[HTTP] Backend configurado: %s\n",
    SERVER_URL
  );
}

// =====================================================
// ENVIO DE IMAGENS AO BACKEND
// =====================================================

bool sendFrame(camera_fb_t* frame) {

  if (frame == nullptr || frame->format != PIXFORMAT_JPEG) {

    Serial.println(
      "[CAM][ERRO] Quadro inválido ou fora do formato JPEG."
    );

    return false;
  }

  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[HTTP][AVISO] Quadro não enviado: ESP32 sem conexão Wi-Fi.");
    return false;
  }

  WiFiClientSecure client;
  // TEMPORÁRIO: HTTPS cifra o tráfego, mas setInsecure() não valida o servidor.
  // Em produção, troque por setCACert() com uma CA confiável para o domínio Render.
  client.setInsecure();
  HTTPClient http;

  if (!http.begin(client, SERVER_URL)) {

    Serial.println(
      "[HTTP][ERRO] Não foi possível abrir conexão HTTP."
    );

    return false;
  }

  http.setConnectTimeout(HTTP_CONNECT_TIMEOUT_MS);
  http.setTimeout(HTTP_READ_TIMEOUT_MS);

  const String boundary = "----NewVisionEsp32Boundary";

  const String header =
      "--" + boundary + "\r\n"
      "Content-Disposition: form-data; name=\"file\"; filename=\"esp32-frame.jpg\"\r\n"
      "Content-Type: image/jpeg\r\n\r\n";

  const String footer =
      "\r\n--" + boundary + "--\r\n";

  std::vector<uint8_t> body;

  body.reserve(
    header.length() +
    frame->len +
    footer.length()
  );

  body.insert(
    body.end(),
    header.begin(),
    header.end()
  );

  body.insert(
    body.end(),
    frame->buf,
    frame->buf + frame->len
  );

  body.insert(
    body.end(),
    footer.begin(),
    footer.end()
  );

  http.addHeader(
    "Content-Type",
    "multipart/form-data; boundary=" + boundary
  );

  const int status = http.POST(
    body.data(),
    body.size()
  );

  const String response =
      status > 0
      ? http.getString()
      : http.errorToString(status);

  Serial.printf(
    "[HTTP] Quadro %ux%u (%u bytes), status=%d, heap=%u\n",
    static_cast<unsigned>(frame->width),
    static_cast<unsigned>(frame->height),
    static_cast<unsigned>(frame->len),
    status,
    static_cast<unsigned>(ESP.getFreeHeap())
  );

  if (status < 200 || status >= 300) {

    Serial.printf(
      "[HTTP][ERRO] Resposta do servidor: %s\n",
      response.c_str()
    );

  } else {

    Serial.printf(
      "[HTTP] Envio concluído: %s\n",
      response.c_str()
    );
  }

  http.end();

  return status >= 200 && status < 300;
}

// =====================================================
// SETUP
// =====================================================

void setup() {

  Serial.begin(115200);

  delay(1200);

  Serial.println();

  Serial.println("================================================");

  wifiPreferences.begin("wifi", false);
  wifiSsid = wifiPreferences.getString("ssid", "");
  wifiPassword = wifiPreferences.getString("password", "");

  Serial.println(
    "[BOOT] Visão Ativa — ESP32-S3 + OV5640"
  );

  Serial.printf(
    "[BOOT] Chip: %s, revisão %u, CPU %u MHz\n",
    ESP.getChipModel(),
    ESP.getChipRevision(),
    ESP.getCpuFreqMHz()
  );

  // CORREÇÃO: utiliza a API oficial do ESP-IDF
  Serial.printf(
    "[BOOT] Motivo do reset: %s\n",
    getResetReasonText(esp_reset_reason())
  );

  Serial.printf(
    "[BOOT] Heap livre: %u bytes\n",
    static_cast<unsigned>(ESP.getFreeHeap())
  );

  Serial.println(
    "[BOOT] Perfil GPIO selecionado: Freenove ESP32-S3-WROOM"
  );

  Serial.println("================================================");

  // Inicializa câmera
  if (!initializeCamera()) {

    Serial.println(
      "[BOOT][PARADO] A câmera não iniciou. O ESP não será reiniciado automaticamente."
    );

    Serial.println(
      "[BOOT][AÇÃO] Verifique GPIO e conexão da câmera; depois pressione RESET."
    );

    while (true) {

      delay(5000);

      Serial.println(
        "[BOOT][PARADO] Aguardando correção da câmera e reset manual."
      );
    }
  }

  Serial.println(
    "[BOOT] Câmera inicializada; conectando à rede Wi-Fi..."
  );

  connectWiFi();
  initializeBluetoothProvisioning();

  Serial.println(
    "[BOOT] Sistema pronto para enviar quadros."
  );
}

// =====================================================
// LOOP PRINCIPAL
// =====================================================

void loop() {

  if (wifiCredentialsChanged) {
    wifiCredentialsChanged = false;
    Serial.println("[WiFi] Novas credenciais recebidas; reconectando...");
    WiFi.disconnect(true);
    delay(300);
    connectWiFi();
  }

  // Verifica conexão Wi-Fi
  if (WiFi.status() != WL_CONNECTED) {

    Serial.println(
      "[WiFi][AVISO] Conexão perdida; tentando reconectar."
    );

    connectWiFi();
  }

  // Captura imagem
  camera_fb_t* frame = esp_camera_fb_get();

  if (frame == nullptr) {

    Serial.printf(
      "[CAM][ERRO] Captura falhou; heap livre=%u bytes\n",
      static_cast<unsigned>(ESP.getFreeHeap())
    );

    delay(FRAME_INTERVAL_MS);

    return;
  }

  // Envia imagem ao servidor
  sendFrame(frame);

  // Libera buffer da câmera
  esp_camera_fb_return(frame);

  // Intervalo entre capturas
  delay(FRAME_INTERVAL_MS);
}
