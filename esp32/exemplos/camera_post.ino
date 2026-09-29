#include "esp_camera.h"
#include <WiFi.h>
#include <HTTPClient.h>
#include <vector>

const char* WIFI_SSID = "SUA_REDE";
const char* WIFI_PASSWORD = "SUA_SENHA";
const char* SERVER_URL = "http://192.168.1.10:8000/api/frame";

void setup() {
  Serial.begin(115200);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) { delay(500); }
  // Configure esp_camera with the pin map for the exact ESP32-CAM board in use.
  // Check esp_camera_init() result before sending frames.
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) { delay(1000); return; }
  camera_fb_t* frame = esp_camera_fb_get();
  if (!frame) { delay(1000); return; }
  if (frame->format == PIXFORMAT_JPEG) {
    HTTPClient http;
    http.begin(SERVER_URL);
    const String boundary = "----VisionAtivaBoundary";
    http.addHeader("Content-Type", "multipart/form-data; boundary=" + boundary);
    const String header = "--" + boundary + "\r\nContent-Disposition: form-data; name=\"file\"; filename=\"frame.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n";
    const String footer = "\r\n--" + boundary + "--\r\n";
    std::vector<uint8_t> body;
    body.reserve(header.length() + frame->len + footer.length());
    body.insert(body.end(), header.begin(), header.end());
    body.insert(body.end(), frame->buf, frame->buf + frame->len);
    body.insert(body.end(), footer.begin(), footer.end());
    int status = http.POST(body.data(), body.size());
    Serial.printf("POST status: %d\n", status);
    http.end();
  }
  esp_camera_fb_return(frame);
  delay(1000);
}
