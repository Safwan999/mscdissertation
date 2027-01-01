
#include <HX711.h>

#define HX711_DATA D2
#define HX711_SCK D3

HX711 scale;

const int WINDOW_SIZE = 10;

long readings[WINDOW_SIZE] = {0};
int indexPosition = 0;
int sampleCount = 0;

int64_t total = 0;

float ema = 0;
const float alpha = 0.2;

bool firstReading = true;

void setup() {
  Serial.begin(115200);
  scale.begin(HX711_DATA, HX711_SCK);
}

void loop() {

  if (!scale.wait_ready_timeout(1000)) {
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

  float sma = (float)total / sampleCount;

  // Exponential Moving Average
  if (firstReading) {
    ema = raw;
    firstReading = false;
  } else {
    ema = alpha * raw + (1 - alpha) * ema;
  }

  // Output for Serial Plotter
  Serial.print("Raw:");
  Serial.print(raw);

  Serial.print("\tSMA:");
  Serial.print(sma);

  Serial.print("\tEMA:");
  Serial.println(ema);

  delay(100);
}
