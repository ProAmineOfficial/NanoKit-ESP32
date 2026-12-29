// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Line-Following Mobile Robot - reference firmware for NanoKit Integrated ESP32.
// Status: compiles; the control logic is tested on a computer; NOT yet tested on a robot.
#include <Arduino.h>

#include "line_logic.h"

namespace {

using namespace linefollow;

// ---- Pins (the same numbers are declared in nanokit.yaml and checked by the Genius generator) ----
constexpr uint8_t SENSOR_1_PIN = 36;        // NanoKit Pin 5, GPIO36. ADC1 input-only pin for the far-left sensor.
constexpr uint8_t SENSOR_2_PIN = 39;        // NanoKit Pin 4, GPIO39. ADC1 input-only pin for the left sensor.
constexpr uint8_t SENSOR_3_PIN = 34;        // NanoKit Pin 2, GPIO34. ADC1 input-only pin for the centre sensor.
constexpr uint8_t SENSOR_4_PIN = 35;        // NanoKit Pin 6, GPIO35. ADC1 input-only pin for the right sensor.
constexpr uint8_t SENSOR_5_PIN = 32;        // NanoKit Pin 7, GPIO32. ADC1 pin for the far-right sensor.
constexpr uint8_t LEFT_PWM_PIN = 25;        // NanoKit Pin 3, GPIO25. PWM speed input PWMA of the driver.
constexpr uint8_t LEFT_IN1_PIN = 26;        // NanoKit Pin 37, GPIO26. Direction input AIN1.
constexpr uint8_t LEFT_IN2_PIN = 27;        // NanoKit Pin 19, GPIO27. Direction input AIN2.
constexpr uint8_t RIGHT_PWM_PIN = 14;       // NanoKit Pin 15, GPIO14. PWM speed input PWMB of the driver.
constexpr uint8_t RIGHT_IN1_PIN = 18;       // NanoKit Pin 38, GPIO18. Direction input BIN1.
constexpr uint8_t RIGHT_IN2_PIN = 19;       // NanoKit Pin 16, GPIO19. Direction input BIN2.
constexpr uint8_t DRIVER_STANDBY_PIN = 13;  // NanoKit Pin 8, GPIO13. LOW = driver asleep, the safe state.
constexpr uint8_t START_BUTTON_PIN = 4;     // NanoKit Pin 10, GPIO4. Button to GND with the internal pull-up.
constexpr uint8_t STATUS_LED_PIN = 2;       // NanoKit Pin 17, GPIO2. Onboard LED shows the state.

const uint8_t SENSOR_PINS[SENSOR_COUNT] = {SENSOR_1_PIN, SENSOR_2_PIN, SENSOR_3_PIN, SENSOR_4_PIN, SENSOR_5_PIN};

// ---- Settings a student is expected to tune on the real robot ----
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t PWM_FREQUENCY_HZ = 20000;   // Above hearing, inside the range the driver accepts.
constexpr uint8_t PWM_RESOLUTION_BITS = 8;     // Duty 0..255.
constexpr uint32_t CONTROL_PERIOD_MS = 5;      // 200 control steps per second.
constexpr uint32_t CALIBRATION_TIME_MS = 5000; // Time to sweep the sensors across the line by hand.
constexpr uint32_t LINE_LOST_TIMEOUT_MS = 800; // Search this long for a lost line, then stop.
constexpr uint32_t DEBOUNCE_MS = 40;
constexpr uint32_t REPORT_PERIOD_MS = 250;
constexpr uint16_t MINIMUM_SPAN = 400;         // A sensor must see at least this raw difference between floor and line.
constexpr uint16_t DETECT_THRESHOLD = 300;     // Normalised value that counts as "this sensor sees the line".
constexpr int16_t MAXIMUM_SPEED = 220;         // Never drive the motors at full duty.
constexpr int16_t SEARCH_SPEED = 90;           // Slow pivot while looking for a lost line.

enum class State : uint8_t { Idle, Calibrating, Ready, Running, Fault };

State state = State::Idle;
Calibration calibration;
PdState pdState{0};
float kp = 0.08f;                 // Proportional gain: PWM counts per position unit.
float kd = 0.60f;                 // Derivative gain: damps the swing after a correction.
int16_t baseSpeed = 130;          // Forward speed with the line centred.
int16_t lastPosition = 0;
uint32_t stateSinceMs = 0;
uint32_t lineLostSinceMs = 0;
uint32_t lastControlMs = 0;
uint32_t lastReportMs = 0;
bool buttonWasDown = false;
uint32_t buttonChangedMs = 0;
String commandLine;

const char* stateName(State s) {
  switch (s) {
    case State::Idle: return "IDLE";
    case State::Calibrating: return "CALIBRATING";
    case State::Ready: return "READY";
    case State::Running: return "RUNNING";
    default: return "FAULT";
  }
}

// One motor: sign of `speed` is not used here because the reference robot only drives forward.
void driveMotor(uint8_t pwmPin, uint8_t in1Pin, uint8_t in2Pin, int16_t speed) {
  digitalWrite(in1Pin, speed > 0 ? HIGH : LOW);  // IN1 HIGH, IN2 LOW = forward on the TB6612FNG.
  digitalWrite(in2Pin, LOW);
  ledcWrite(pwmPin, static_cast<uint32_t>(speed > 0 ? speed : 0));
}

void stopMotors() {
  ledcWrite(LEFT_PWM_PIN, 0);
  ledcWrite(RIGHT_PWM_PIN, 0);
  digitalWrite(LEFT_IN1_PIN, LOW);
  digitalWrite(LEFT_IN2_PIN, LOW);
  digitalWrite(RIGHT_IN1_PIN, LOW);
  digitalWrite(RIGHT_IN2_PIN, LOW);
  digitalWrite(DRIVER_STANDBY_PIN, LOW);         // Standby: both outputs high impedance.
}

void enterState(State next) {
  if (next != State::Running) stopMotors();      // Every state except RUNNING keeps the driver asleep.
  state = next;
  stateSinceMs = millis();
  Serial.printf("[STATE] %s\n", stateName(state));
}

void readSensors(uint16_t raw[SENSOR_COUNT]) {
  for (size_t i = 0; i < SENSOR_COUNT; ++i) raw[i] = static_cast<uint16_t>(analogRead(SENSOR_PINS[i]));
}

// A press is reported once, on the debounced falling edge.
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

void updateLed() {
  const uint32_t now = millis();
  bool on = false;
  switch (state) {
    case State::Idle: on = (now % 2000) < 100; break;        // Short flash: waiting.
    case State::Calibrating: on = (now % 200) < 100; break;  // Fast blink: sweep the sensors now.
    case State::Ready: on = true; break;                     // Solid: calibrated, press to start.
    case State::Running: on = (now % 500) < 250; break;      // Slow blink: following.
    case State::Fault: on = (now % 1000) < 800; break;       // Long on: calibration failed or line lost.
  }
  digitalWrite(STATUS_LED_PIN, on ? HIGH : LOW);
}

void printHelp() {
  Serial.println("Commands: kp <value> | kd <value> | speed <0-220> | status | stop | help");
}

void handleCommand(const String& line) {
  if (line == "help") { printHelp(); return; }
  if (line == "stop") { enterState(State::Idle); return; }
  if (line == "status") {
    Serial.printf("[STATUS] state=%s kp=%.3f kd=%.3f speed=%d\n", stateName(state), kp, kd, baseSpeed);
    return;
  }
  const int space = line.indexOf(' ');
  if (space < 0) { Serial.println("[CMD] unknown, type help"); return; }
  const String name = line.substring(0, space);
  const float value = line.substring(space + 1).toFloat();
  if (name == "kp" && value >= 0.0f && value <= 2.0f) kp = value;
  else if (name == "kd" && value >= 0.0f && value <= 20.0f) kd = value;
  else if (name == "speed" && value >= 0.0f && value <= MAXIMUM_SPEED) baseSpeed = static_cast<int16_t>(value);
  else { Serial.println("[CMD] rejected: unknown name or value out of range"); return; }
  Serial.printf("[CMD] kp=%.3f kd=%.3f speed=%d\n", kp, kd, baseSpeed);
}

void readSerial() {
  while (Serial.available() > 0) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\n' || c == '\r') {
      commandLine.trim();
      if (commandLine.length() > 0) handleCommand(commandLine);
      commandLine = "";
    } else if (commandLine.length() < 32) {
      commandLine += c;
    }
  }
}

void controlStep() {
  uint16_t raw[SENSOR_COUNT];
  uint16_t normalised[SENSOR_COUNT];
  readSensors(raw);
  for (size_t i = 0; i < SENSOR_COUNT; ++i) {
    normalised[i] = normalise(raw[i], calibration.minimum[i], calibration.maximum[i]);
  }
  const LineReading reading = locateLine(normalised, lastPosition, DETECT_THRESHOLD);
  const uint32_t now = millis();

  if (reading.onLine) {
    lineLostSinceMs = 0;
    lastPosition = reading.position;
    const MotorCommand command = steer(reading.position, pdState, kp, kd, baseSpeed, MAXIMUM_SPEED);
    driveMotor(LEFT_PWM_PIN, LEFT_IN1_PIN, LEFT_IN2_PIN, command.left);
    driveMotor(RIGHT_PWM_PIN, RIGHT_IN1_PIN, RIGHT_IN2_PIN, command.right);
  } else {
    if (lineLostSinceMs == 0) lineLostSinceMs = now;
    if (now - lineLostSinceMs > LINE_LOST_TIMEOUT_MS) {
      Serial.println("[FAULT] line lost");
      enterState(State::Fault);
      return;
    }
    const bool lineWasLeft = reading.position < 0;           // Pivot towards the side where the line was last seen.
    driveMotor(LEFT_PWM_PIN, LEFT_IN1_PIN, LEFT_IN2_PIN, lineWasLeft ? 0 : SEARCH_SPEED);
    driveMotor(RIGHT_PWM_PIN, RIGHT_IN1_PIN, RIGHT_IN2_PIN, lineWasLeft ? SEARCH_SPEED : 0);
  }

  if (now - lastReportMs >= REPORT_PERIOD_MS) {
    lastReportMs = now;
    Serial.printf("[RUN] position=%d onLine=%d raw=%u,%u,%u,%u,%u\n", reading.position, reading.onLine ? 1 : 0,
                  raw[0], raw[1], raw[2], raw[3], raw[4]);
  }
}

}  // namespace

void setup() {
  pinMode(DRIVER_STANDBY_PIN, OUTPUT);           // Configure the pin first, then write: core 3.x ignores a write before pinMode.
  digitalWrite(DRIVER_STANDBY_PIN, LOW);         // The driver sleeps before anything else happens.
  for (const uint8_t pin : {LEFT_IN1_PIN, LEFT_IN2_PIN, RIGHT_IN1_PIN, RIGHT_IN2_PIN, STATUS_LED_PIN}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  ledcAttach(LEFT_PWM_PIN, PWM_FREQUENCY_HZ, PWM_RESOLUTION_BITS);
  ledcAttach(RIGHT_PWM_PIN, PWM_FREQUENCY_HZ, PWM_RESOLUTION_BITS);
  stopMotors();
  pinMode(START_BUTTON_PIN, INPUT_PULLUP);
  analogReadResolution(12);                      // Raw readings 0..4095.

  Serial.begin(SERIAL_BAUD);
  Serial.println("\nNanoKit Line-Following Mobile Robot");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Serial.println("Press the button to calibrate: sweep all five sensors across the line for 5 seconds.");
  printHelp();
  resetCalibration(calibration);
  enterState(State::Idle);
}

void loop() {
  readSerial();
  updateLed();
  const bool pressed = buttonPressed();
  const uint32_t now = millis();

  switch (state) {
    case State::Idle:
    case State::Fault:
      if (pressed) {
        resetCalibration(calibration);
        enterState(State::Calibrating);
      }
      break;

    case State::Calibrating: {
      uint16_t raw[SENSOR_COUNT];
      readSensors(raw);
      updateCalibration(calibration, raw);
      if (now - stateSinceMs >= CALIBRATION_TIME_MS) {
        if (calibrationUsable(calibration, MINIMUM_SPAN)) {
          enterState(State::Ready);
        } else {
          Serial.println("[FAULT] calibration: at least one sensor did not see both floor and line");
          enterState(State::Fault);
        }
      }
      delay(2);
      break;
    }

    case State::Ready:
      if (pressed) {
        pdState.previousError = 0;
        lastPosition = 0;
        lineLostSinceMs = 0;
        digitalWrite(DRIVER_STANDBY_PIN, HIGH);  // Wake the driver only when the run starts.
        enterState(State::Running);
      }
      break;

    case State::Running:
      if (pressed) {                             // The same button always stops the robot.
        enterState(State::Idle);
        break;
      }
      if (now - lastControlMs >= CONTROL_PERIOD_MS) {
        lastControlMs = now;
        controlStep();
      }
      break;
  }
}
