#include <Arduino.h>

const int LED_PINS[] = {5, 16, 17};
const int NUM_LEDS = 3;

int currentLed = 0;
int direction = 1;
unsigned long lastTime = 0;
unsigned long interval = 1000;

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < NUM_LEDS; i++) {
    pinMode(LED_PINS[i], OUTPUT);
  }
  digitalWrite(LED_PINS[currentLed], HIGH);
  Serial.println(currentLed);
}

void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();
    if (cmd.startsWith("S:")) {
      unsigned long val = (unsigned long)cmd.substring(2).toInt();
      if (val >= 50 && val <= 5000) {
        interval = val;
      }
    }
  }

  unsigned long now = millis();
  if (now - lastTime >= interval) {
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
