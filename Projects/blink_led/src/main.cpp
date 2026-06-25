#include <Arduino.h>

const int LED_PINS[] = {5, 16, 17};
const int NUM_LEDS = 3;

int currentLed = 0;
int direction = 1;
unsigned long lastTime = 0;
unsigned long interval = 1000;
int mode = 1;        // 1=bounce, 2=blink all, 3=chase
bool blinkState = false;

void setAllLeds(bool state) {
  for (int i = 0; i < NUM_LEDS; i++) {
    digitalWrite(LED_PINS[i], state ? HIGH : LOW);
  }
}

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
      if (val >= 50 && val <= 5000) interval = val;
    } else if (cmd.startsWith("M:")) {
      int newMode = cmd.substring(2).toInt();
      if (newMode >= 1 && newMode <= 3 && newMode != mode) {
        // Tắt tất cả LED khi đổi mode
        setAllLeds(false);
        mode = newMode;
        currentLed = 0;
        direction = 1;
        blinkState = false;
        lastTime = 0;
      }
    }
  }

  unsigned long now = millis();
  if (now - lastTime < interval) return;
  lastTime = now;

  if (mode == 1) {
    // Bounce: lên xuống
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

  } else if (mode == 2) {
    // Blink: nhấp nháy cả 3
    blinkState = !blinkState;
    setAllLeds(blinkState);
    Serial.print("A:");
    Serial.println(blinkState ? 1 : 0);

  } else if (mode == 3) {
    // Chase: rượt đuổi vòng tròn
    digitalWrite(LED_PINS[currentLed], LOW);
    currentLed = (currentLed + 1) % NUM_LEDS;
    digitalWrite(LED_PINS[currentLed], HIGH);
    Serial.println(currentLed);
  }
}
