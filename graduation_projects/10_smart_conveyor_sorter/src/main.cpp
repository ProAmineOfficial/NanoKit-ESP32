// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Smart Conveyor and Automatic Object Sorting System - reference firmware for NanoKit Integrated ESP32.
// Status: compiles; the sorting logic is tested on a computer; NOT yet tested on a machine.
#include <Arduino.h>
#include <Preferences.h>
#include <Wire.h>

#include "sorter_logic.h"

namespace {

using namespace sorter;

constexpr uint8_t I2C_SDA_PIN = 21;          // NanoKit Pin 23, GPIO21. I2C0 data to the colour sensor.
constexpr uint8_t I2C_SCL_PIN = 22;          // NanoKit Pin 18, GPIO22. I2C0 clock to the colour sensor.
constexpr uint8_t PRESENCE_PIN = 32;         // NanoKit Pin 7, GPIO32. Break-beam receiver, LOW = object present.
constexpr uint8_t BELT_PWM_PIN = 25;         // NanoKit Pin 3, GPIO25. PWM speed input PWMA of the driver.
constexpr uint8_t BELT_IN1_PIN = 26;         // NanoKit Pin 37, GPIO26. Direction input AIN1.
constexpr uint8_t BELT_IN2_PIN = 27;         // NanoKit Pin 19, GPIO27. Direction input AIN2.
constexpr uint8_t DRIVER_STANDBY_PIN = 13;   // NanoKit Pin 8, GPIO13. LOW = driver asleep, the safe state.
constexpr uint8_t GATE_SERVO_PIN = 33;       // NanoKit Pin 20, GPIO33. 50 Hz signal of the gate servo.
constexpr uint8_t START_BUTTON_PIN = 4;      // NanoKit Pin 10, GPIO4. Button to GND with the internal pull-up.
constexpr uint8_t STATUS_LED_PIN = 2;        // NanoKit Pin 17, GPIO2. Onboard LED shows the state.

// ---- Values of the machine. Measure them on your own conveyor. ----
constexpr float SENSOR_TO_GATE_MM = 150.0f;  // Distance from the colour sensor to the gate.
constexpr float BELT_MM_PER_S = 60.0f;       // Belt speed at BELT_SPEED; measure it with a mark and a stopwatch.
constexpr int16_t BELT_SPEED = 150;          // PWM duty 0..255.
constexpr uint32_t GATE_MOVE_MS = 300;       // Time the servo needs between two bins.
constexpr float GATE_ANGLES[CLASS_COUNT + 1] = {90.0f, 40.0f, 65.0f, 140.0f};   // Reject (straight on), bins 1 to 3.
constexpr uint32_t SETTLE_MS = 60;           // Wait after detection so the object is fully under the sensor.
constexpr uint32_t MINIMUM_GAP_MS = 1500;    // Objects closer than this cannot be gated separately.
constexpr uint32_t JAM_MS = 4000;            // Beam blocked this long means a jam.
constexpr uint16_t MINIMUM_CLEAR = 200;      // Clear-channel counts below this are too dark to classify.
constexpr float MAXIMUM_DISTANCE = 0.06f;    // Largest colour distance that still counts as a match.
constexpr float MINIMUM_MARGIN = 0.02f;      // The best match must beat the second best by this much.
constexpr uint8_t TCS_ADDRESS = 0x29;
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t DEBOUNCE_MS = 40;

enum class State : uint8_t { Idle, Running, Fault };

Preferences store;
State state = State::Idle;
Reference references[CLASS_COUNT];
GateQueue queue;
PresenceWatch presence;
uint32_t counts[CLASS_COUNT + 1] = {0, 0, 0, 0};
uint32_t tooClose = 0;
bool sensorOk = false;
bool buttonWasDown = false;
uint32_t buttonChangedMs = 0;
String commandLine;

bool tcsWrite(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(TCS_ADDRESS);
  Wire.write(static_cast<uint8_t>(0x80 | reg));          // The command bit selects a register.
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool startColourSensor() {
  return tcsWrite(0x00, 0x01)        // ENABLE: power on.
      && (delay(3), true)
      && tcsWrite(0x00, 0x03)        // ENABLE: power on and start the converter.
      && tcsWrite(0x01, 0xF6)        // ATIME: 24 ms integration, short enough for a moving object.
      && tcsWrite(0x0F, 0x01);       // CONTROL: gain 4x.
}

// Read clear, red, green and blue of one finished integration.
bool readColour(Colour& colour) {
  Wire.beginTransmission(TCS_ADDRESS);
  Wire.write(static_cast<uint8_t>(0x80 | 0x20 | 0x14)); // Command bit, auto-increment, CDATAL.
  if (Wire.endTransmission() != 0) return false;
  if (Wire.requestFrom(TCS_ADDRESS, static_cast<uint8_t>(8)) != 8) return false;
  uint16_t channel[4];
  for (uint16_t& value : channel) {
    const uint8_t low = static_cast<uint8_t>(Wire.read());
    value = static_cast<uint16_t>(low | (static_cast<uint8_t>(Wire.read()) << 8));
  }
  colour = chromaticity(channel[1], channel[2], channel[3], channel[0], MINIMUM_CLEAR);
  return true;
}

void gateTo(uint8_t classNumber) {
  const float pulseUs = 500.0f + (2400.0f - 500.0f) * GATE_ANGLES[classNumber] / 180.0f;
  ledcWrite(GATE_SERVO_PIN, static_cast<uint32_t>(pulseUs / 20000.0f * 65535.0f));
}

void belt(bool on) {
  digitalWrite(BELT_IN1_PIN, on ? HIGH : LOW);
  digitalWrite(BELT_IN2_PIN, LOW);
  ledcWrite(BELT_PWM_PIN, on ? static_cast<uint32_t>(BELT_SPEED) : 0);
  digitalWrite(DRIVER_STANDBY_PIN, on ? HIGH : LOW);     // Standby whenever the belt is not meant to move.
}

void enterState(State next, const char* reason) {
  state = next;
  belt(state == State::Running);
  if (state != State::Running) {
    clear(queue);                                        // Objects on a stopped belt are no longer tracked.
    gateTo(REJECT);
  }
  Serial.printf("[STATE] %s%s%s\n", state == State::Idle ? "IDLE" : state == State::Running ? "RUNNING" : "FAULT",
                reason[0] ? ": " : "", reason);
}

void saveReference(uint8_t index) {
  char key[4] = {'c', static_cast<char>('1' + index), 'r', '\0'};
  store.putFloat(key, references[index].r);
  key[2] = 'g';
  store.putFloat(key, references[index].g);
  key[2] = 'b';
  store.putFloat(key, references[index].b);
}

void loadReferences() {
  for (uint8_t i = 0; i < CLASS_COUNT; ++i) {
    char key[4] = {'c', static_cast<char>('1' + i), 'r', '\0'};
    references[i].r = store.getFloat(key, -1.0f);
    key[2] = 'g';
    references[i].g = store.getFloat(key, -1.0f);
    key[2] = 'b';
    references[i].b = store.getFloat(key, -1.0f);
    references[i].learned = references[i].r >= 0.0f && references[i].g >= 0.0f && references[i].b >= 0.0f;
  }
}

void printStatus() {
  Serial.printf("[STATUS] sensor=%s bins: 1=%lu 2=%lu 3=%lu reject=%lu too-close=%lu queued=%u\n", sensorOk ? "ok" : "FAULT",
                static_cast<unsigned long>(counts[1]), static_cast<unsigned long>(counts[2]),
                static_cast<unsigned long>(counts[3]), static_cast<unsigned long>(counts[REJECT]),
                static_cast<unsigned long>(tooClose), queue.count);
  for (uint8_t i = 0; i < CLASS_COUNT; ++i) {
    if (references[i].learned) Serial.printf("[STATUS] reference %u: r=%.3f g=%.3f b=%.3f\n", i + 1, references[i].r, references[i].g, references[i].b);
    else Serial.printf("[STATUS] reference %u: not learned\n", i + 1);
  }
}

void handleCommand(const String& line) {
  if (line == "start") {
    if (!sensorOk) { Serial.println("[REFUSED] colour sensor does not answer"); return; }
    if (digitalRead(PRESENCE_PIN) == LOW) { Serial.println("[REFUSED] clear the beam first"); return; }
    presence = PresenceWatch{};
    enterState(State::Running, "");
  } else if (line == "stop") {
    enterState(State::Idle, "stopped by command");
  } else if (line == "status") {
    printStatus();
  } else if (line.startsWith("learn ")) {
    const int number = line.substring(6).toInt();
    if (state == State::Running || number < 1 || number > CLASS_COUNT) { Serial.println("[REFUSED] stop the belt and use learn 1, 2 or 3"); return; }
    delay(60);                                           // Let one integration finish with the object at rest.
    Colour colour{};
    if (!readColour(colour) || !colour.valid) { Serial.println("[REFUSED] no valid colour reading: too dark or sensor fault"); return; }
    references[number - 1] = {colour.r, colour.g, colour.b, true};
    saveReference(static_cast<uint8_t>(number - 1));
    Serial.printf("[LEARN] reference %d: r=%.3f g=%.3f b=%.3f\n", number, colour.r, colour.g, colour.b);
  } else {
    Serial.println("Commands: start | stop | status | learn 1 | learn 2 | learn 3");
  }
}

bool buttonPressed() {
  const bool down = digitalRead(START_BUTTON_PIN) == LOW;
  const uint32_t now = millis();
  if (down != buttonWasDown && now - buttonChangedMs >= DEBOUNCE_MS) {
    buttonWasDown = down;
    buttonChangedMs = now;
    return down;
  }
  return false;
}

}  // namespace

void setup() {
  pinMode(DRIVER_STANDBY_PIN, OUTPUT);       // pinMode first, then write: core 3.x ignores a write before pinMode.
  digitalWrite(DRIVER_STANDBY_PIN, LOW);     // The belt cannot move before anything else happens.
  for (const uint8_t pin : {BELT_IN1_PIN, BELT_IN2_PIN, STATUS_LED_PIN}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  ledcAttach(BELT_PWM_PIN, 20000, 8);
  ledcAttach(GATE_SERVO_PIN, 50, 16);
  pinMode(PRESENCE_PIN, INPUT_PULLUP);
  pinMode(START_BUTTON_PIN, INPUT_PULLUP);

  Serial.begin(SERIAL_BAUD);
  Serial.println("\nNanoKit Smart Conveyor and Automatic Object Sorting System");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  sensorOk = startColourSensor();
  if (!sensorOk) Serial.println("[FAULT] TCS34725 does not answer at 0x29");
  store.begin("sorter", false);
  loadReferences();
  enterState(State::Idle, "");
  printStatus();
}

void loop() {
  while (Serial.available() > 0) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\n' || c == '\r') {
      commandLine.trim();
      if (commandLine.length() > 0) handleCommand(commandLine);
      commandLine = "";
    } else if (commandLine.length() < 24) {
      commandLine += c;
    }
  }
  const uint32_t now = millis();
  if (buttonPressed()) {                     // The button toggles between running and stopped.
    if (state == State::Running) enterState(State::Idle, "stopped by the button");
    else handleCommand("start");
  }
  digitalWrite(STATUS_LED_PIN, state == State::Running ? ((now % 500) < 250) : state == State::Fault ? ((now % 1000) < 800) : ((now % 2000) < 100));
  if (state != State::Running) return;

  const Event event = watch(presence, digitalRead(PRESENCE_PIN) == LOW, now, MINIMUM_GAP_MS, JAM_MS);
  switch (event) {
    case Event::Jam:
      enterState(State::Fault, "jam: the beam stayed blocked");
      return;
    case Event::Arrived:
    case Event::ArrivedTooClose: {
      delay(SETTLE_MS);
      Colour colour{};
      uint8_t classNumber = REJECT;
      if (readColour(colour)) classNumber = classify(colour, references, MAXIMUM_DISTANCE, MINIMUM_MARGIN);
      else sensorOk = false;
      if (event == Event::ArrivedTooClose) {   // The gate cannot move between two objects this close: reject the follower.
        ++tooClose;
        classNumber = REJECT;
      }
      if (!push(queue, classNumber, now + travelMs(SENSOR_TO_GATE_MM, BELT_MM_PER_S, GATE_MOVE_MS))) {
        enterState(State::Fault, "too many objects on the belt");
        return;
      }
      Serial.printf("[OBJECT] r=%.3f g=%.3f b=%.3f -> bin %u\n", colour.r, colour.g, colour.b, classNumber);
      break;
    }
    case Event::None:
      break;
  }

  uint8_t due = REJECT;
  if (pop(queue, now, due)) {
    gateTo(due);                             // The object is about to reach the gate.
    ++counts[due];
  }
}
