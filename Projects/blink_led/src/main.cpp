#include <Arduino.h>

const int LED_PINS[] = {5, 16, 17};
const int NUM_LEDS = 3;
const unsigned long INTERVAL = 1000;

int currentLed = 0;
int direction = 1; // 1: lên, -1: xuống
unsigned long lastTime = 0;

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < NUM_LEDS; i++) {
    pinMode(LED_PINS[i], OUTPUT);
  }
  digitalWrite(LED_PINS[currentLed], HIGH);
  Serial.println(currentLed);
}

void loop() {
  unsigned long now = millis();
  if (now - lastTime >= INTERVAL) {
    lastTime = now;

    digitalWrite(LED_PINS[currentLed], LOW);

    currentLed += direction;

    if (currentLed >= NUM_LEDS) {
      currentLed = NUM_LEDS - 2;
      direction = -1;
    } else if (currentLed < 0) {
      currentLed = 1;
      direction = 1;
    }

    digitalWrite(LED_PINS[currentLed], HIGH);
    Serial.println(currentLed);
  }
}
