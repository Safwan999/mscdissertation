
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <HX711.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64

#define HX711_DATA D2
#define HX711_SCK D3

Adafruit_SSD1306 display(
  SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, -1
);

HX711 scale;

void setup() {
  Serial.begin(115200);

  Wire.begin();
  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);

  scale.begin(HX711_DATA, HX711_SCK);

  Serial.println("HX711 sensor test started");
}

void loop() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setCursor(0, 0);
  display.println("BIRYANIWALA");
  display.println("Sensor Test");
  display.drawLine(0, 20, 127, 20, SSD1306_WHITE);

  if (scale.wait_ready_timeout(1000)) {
    long reading = scale.read();

    Serial.print("Raw reading: ");
    Serial.println(reading);

    display.setCursor(0, 27);
    display.println("Raw sensor value:");

    display.setTextSize(2);
    display.setCursor(0, 40);
    display.println(reading);

  } else {
    Serial.println("HX711 not detected");

    display.setCursor(0, 30);
    display.println("SENSOR ERROR");
    display.println("Check wiring");
  }

  display.display();
  delay(500);
}
