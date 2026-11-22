
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>

const char* ssid = "S24 FE de Yasmin";
const char* password = "yasmin2504";

const char* renderURL =
    "https://dispositivo-de-assistencia-para-pessoas.onrender.com/openapi.json";

void testarHTTPS(const char* nome, const char* url) {

    Serial.println("\n-----------------------------");
    Serial.print("TESTANDO: ");
    Serial.println(nome);

    WiFiClientSecure client;
    client.setInsecure();

    HTTPClient http;
    http.setTimeout(20000);

    if (!http.begin(client, url)) {
        Serial.println("Falha ao iniciar HTTP");
        return;
    }

    int codigo = http.GET();

    Serial.print("HTTP: ");
    Serial.println(codigo);

    if (codigo > 0) {
        Serial.println("Resposta:");
        Serial.println(http.getString());
    } else {
        Serial.print("Erro: ");
        Serial.println(http.errorToString(codigo));
    }

    http.end();
}

void setup() {

    Serial.begin(115200);
    delay(1000);

    WiFi.mode(WIFI_STA);
    WiFi.setSleep(false);

    Serial.println("Conectando ao Wi-Fi...");

    WiFi.begin(ssid, password);

    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }

    Serial.println("\nWi-Fi conectado!");

    Serial.print("IP: ");
    Serial.println(WiFi.localIP());

    // TESTE 1: DNS
    IPAddress ip;

    Serial.println("\nTESTANDO DNS...");

    if (WiFi.hostByName("google.com", ip)) {
        Serial.print("Google IP: ");
        Serial.println(ip);
    } else {
        Serial.println("Falha DNS!");
    }

    // TESTE 2: Internet
    testarHTTPS(
        "GOOGLE",
        "https://connectivitycheck.gstatic.com/generate_204"
    );

    // TESTE 3: Cloudflare
    testarHTTPS(
        "CLOUDFLARE",
        "https://1.1.1.1"
    );

    // TESTE 4: Render
    testarHTTPS(
        "RENDER",
        renderURL
    );
}

void loop() {
}
