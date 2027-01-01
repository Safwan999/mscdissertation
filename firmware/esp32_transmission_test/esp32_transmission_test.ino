#include <WiFi.h>
#include <HTTPClient.h>

const char* ssid = "VodafoneEB7131";
const char* password = "N4hcaffTkkRFqtnA";

const char* serverURL = "http://192.168.1.185:5001/inventory";

void setup() {
  Serial.begin(115200);
  delay(2000);

  WiFi.begin(ssid, password);

  Serial.println("Connecting to WiFi...");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi connected!");
}

void loop() {
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;

    http.begin(serverURL);
    http.addHeader("Content-Type", "application/json");

    String data = "{\"device_id\":\"shelf_001\","
                  "\"ingredient\":\"onions\","
                  "\"weight_kg\":5.0,"
                  "\"simulated\":true}";

    int responseCode = http.POST(data);

    Serial.print("HTTP response: ");
    Serial.println(responseCode);

    http.end();
  } else {
    Serial.println("WiFi disconnected");
  }

  delay(5000);
}