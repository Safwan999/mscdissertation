
#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <HX711.h>
#include "secrets.h"

#define HX711_DATA D2
#define HX711_SCK D3

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64

const char* serverURL =
  "http://192.168.1.38:5001/sensor";

const char* deviceID = "shelf_001";

HX711 scale;

Adafruit_SSD1306 display(
  SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1
);

// Signal processing
const int WINDOW_SIZE = 10;
long readings[WINDOW_SIZE] = {0};

int indexPosition = 0;
int sampleCount = 0;
int64_t total = 0;

float sma = 0;
float ema = 0;
const float alpha = 0.2;

bool firstReading = true;
bool oledReady = false;

// Timing
unsigned long lastTransmission = 0;
unsigned long lastDisplay = 0;

const unsigned long sendInterval = 5000;
const unsigned long displayInterval = 500;

int lastHTTPCode = 0;

void setup() {
  Serial.begin(115200);

  Wire.begin();

  oledReady = display.begin(
    SSD1306_SWITCHCAPVCC, 0x3C
  );

  scale.begin(HX711_DATA, HX711_SCK);

  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(ssid, password);

  Serial.println("Connecting to WiFi...");
}

void loop() {

  if (!scale.is_ready()) {
    delay(10);
    return;
  }

  long raw = scale.read();

  // Simple Moving Average
  total -= readings[indexPosition];
  readings[indexPosition] = raw;
  total += raw;

  indexPosition =
    (indexPosition + 1) % WINDOW_SIZE;

  if (sampleCount < WINDOW_SIZE) {
    sampleCount++;
  }

  sma = (float)total / sampleCount;

  // Exponential Moving Average
  if (firstReading) {
    ema = raw;
    firstReading = false;
  } else {
    ema = alpha * raw + (1 - alpha) * ema;
  }

  unsigned long now = millis();

  // Update OLED
  if (now - lastDisplay >= displayInterval) {
    lastDisplay = now;

    if (oledReady) {
      display.clearDisplay();
      display.setTextColor(SSD1306_WHITE);
      display.setTextSize(1);

      display.setCursor(0, 0);
      display.println("BIRYANIWALA");

      display.setCursor(0, 12);
      display.print("WiFi: ");
      display.println(
        WiFi.status() == WL_CONNECTED
        ? "ONLINE" : "OFFLINE"
      );

      display.setCursor(0, 24);
      display.println("Filtered ADC:");

      display.setTextSize(2);
      display.setCursor(0, 35);
      display.println(ema, 0);

      display.setTextSize(1);
      display.setCursor(0, 56);
      display.print("HTTP: ");
      display.println(lastHTTPCode);

      display.display();
    }
  }

  // Transmit sensor data
  if (now - lastTransmission >= sendInterval) {
    lastTransmission = now;

    if (WiFi.status() == WL_CONNECTED) {

      HTTPClient http;

      http.begin(serverURL);
      http.setConnectTimeout(2000);
      http.setTimeout(2000);

      http.addHeader(
        "Content-Type", "application/json"
      );

      String data = "{";

      data += "\"device_id\":\"";
      data += deviceID;
      data += "\",";

      data += "\"raw_adc\":";
      data += String(raw);
      data += ",";

      data += "\"sma_adc\":";
      data += String(sma, 2);
      data += ",";

      data += "\"ema_adc\":";
      data += String(ema, 2);

      data += "}";

      lastHTTPCode = http.POST(data);

      Serial.println(data);
      Serial.print("HTTP response: ");
      Serial.println(lastHTTPCode);

      http.end();

    } else {
      lastHTTPCode = 0;
      Serial.println("WiFi disconnected");
    }
  }

  delay(100);
}
