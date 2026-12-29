// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Two-Axis CNC Pen Plotter - reference firmware for NanoKit Integrated ESP32.
// Status: compiles; parser and planner are tested on a computer; NOT yet tested on a machine.
#include <Arduino.h>

#include "plotter_logic.h"

namespace {

using namespace plotter;

constexpr uint8_t X_STEP_PIN = 26;          // NanoKit Pin 37, GPIO26. STEP input of the X driver.
constexpr uint8_t X_DIR_PIN = 25;           // NanoKit Pin 3, GPIO25. DIR input of the X driver.
constexpr uint8_t Y_STEP_PIN = 27;          // NanoKit Pin 19, GPIO27. STEP input of the Y driver.
constexpr uint8_t Y_DIR_PIN = 14;           // NanoKit Pin 15, GPIO14. DIR input of the Y driver.
constexpr uint8_t DRIVERS_ENABLE_PIN = 13;  // NanoKit Pin 8, GPIO13. LOW powers both motors; HIGH releases them.
constexpr uint8_t PEN_SERVO_PIN = 33;       // NanoKit Pin 20, GPIO33. 50 Hz signal of the pen-lift servo.
constexpr uint8_t X_MIN_PIN = 32;           // NanoKit Pin 7, GPIO32. X end switch, normally closed to GND.
constexpr uint8_t Y_MIN_PIN = 4;            // NanoKit Pin 10, GPIO4. Y end switch, normally closed to GND.

// ---- Values of the machine. Measure them on your own frame before the first drawing. ----
constexpr Machine MACHINE = {80.0f, 200.0f, 150.0f, 3000.0f};  // steps/mm, X travel, Y travel, top feed in mm/min
constexpr float RAPID_FEED = 2400.0f;       // mm/min for G0 and homing approach.
constexpr float HOMING_FEED = 600.0f;
constexpr float HOME_BACKOFF_MM = 2.0f;     // Distance to leave the switch after it was found.
constexpr float START_RATE = 200.0f;        // steps/s at which a move may start from rest.
constexpr float ACCELERATION = 4000.0f;     // steps/s^2
constexpr bool X_DIR_POSITIVE = HIGH;       // DIR level that moves X away from its switch.
constexpr bool Y_DIR_POSITIVE = HIGH;
constexpr float PEN_UP_DEG = 60.0f;
constexpr float PEN_DOWN_DEG = 100.0f;
constexpr uint32_t PEN_SETTLE_MS = 250;
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr size_t LINE_LIMIT = 80;

Modal modal;
int32_t positionX = 0;                      // Current position in steps from the home corner.
int32_t positionY = 0;
bool homed = false;
bool penIsDown = false;
char lineBuffer[LINE_LIMIT + 1];
size_t lineLength = 0;
bool lineOverflow = false;

void penTo(float angleDeg) {
  const float pulseUs = 500.0f + (2400.0f - 500.0f) * angleDeg / 180.0f;
  ledcWrite(PEN_SERVO_PIN, static_cast<uint32_t>(pulseUs / 20000.0f * 65535.0f));
}

void setPen(bool down) {
  if (down == penIsDown) return;
  penTo(down ? PEN_DOWN_DEG : PEN_UP_DEG);
  penIsDown = down;
  delay(PEN_SETTLE_MS);                     // Wait until the pen really is up or down before moving.
}

void motors(bool on) { digitalWrite(DRIVERS_ENABLE_PIN, on ? LOW : HIGH); }

bool switchPressed(uint8_t pin) { return digitalRead(pin) == HIGH; }   // Normally closed: an open contact reads HIGH.

void pulse(uint8_t stepPin) {
  digitalWrite(stepPin, HIGH);
  delayMicroseconds(4);                     // Longer than the minimum pulse of common STEP/DIR drivers.
  digitalWrite(stepPin, LOW);
}

// Any fault: pen up, motors released, position no longer trusted.
void alarm(const char* reason) {
  penTo(PEN_UP_DEG);
  penIsDown = false;
  motors(false);
  homed = false;
  Serial.printf("ALARM: %s. Motors released; home again with G28.\n", reason);
}

// Drive one straight segment in step space. Returns false when it was stopped by '!' or by an end switch.
bool runSegment(int32_t targetX, int32_t targetY, float feed, bool watchSwitches) {
  LinePlan plan = planLine(positionX, positionY, targetX, targetY);
  if (plan.total == 0) return true;
  digitalWrite(X_DIR_PIN, (plan.signX > 0) == X_DIR_POSITIVE ? HIGH : LOW);
  digitalWrite(Y_DIR_PIN, (plan.signY > 0) == Y_DIR_POSITIVE ? HIGH : LOW);
  delayMicroseconds(20);                    // DIR must be stable before the first STEP.
  const float cruise = cruiseRate(plan, feed, MACHINE.stepsPerMm);
  bool stepX = false;
  bool stepY = false;
  uint32_t nextUs = micros();
  while (stepLine(plan, stepX, stepY)) {
    nextUs += stepIntervalUs(plan.done - 1, plan.total, cruise, START_RATE, ACCELERATION);
    while (static_cast<int32_t>(micros() - nextUs) < 0) { /* wait for the step time */ }
    if (stepX) { pulse(X_STEP_PIN); positionX += plan.signX; }
    if (stepY) { pulse(Y_STEP_PIN); positionY += plan.signY; }
    if ((plan.done & 0x3F) == 0) {          // Every 64 steps: look for a stop request and for the switches.
      if (Serial.peek() == '!') { Serial.read(); alarm("stopped by '!'"); return false; }
      if (watchSwitches && (switchPressed(X_MIN_PIN) || switchPressed(Y_MIN_PIN))) {
        alarm("end switch reached during a move");
        return false;
      }
    }
  }
  return true;
}

// Move one axis towards its switch until it is pressed, then back off and call that position zero.
bool homeAxis(uint8_t stepPin, uint8_t dirPin, bool positiveLevel, uint8_t switchPin, float travelMm) {
  const uint32_t intervalUs = static_cast<uint32_t>(1000000.0f / (HOMING_FEED / 60.0f * MACHINE.stepsPerMm));
  digitalWrite(dirPin, positiveLevel ? LOW : HIGH);          // Towards the switch.
  delayMicroseconds(20);
  int32_t limit = mmToSteps(travelMm + 10.0f, MACHINE.stepsPerMm);
  while (!switchPressed(switchPin)) {
    if (--limit < 0) return false;                           // Switch never reached: wiring or mechanics.
    pulse(stepPin);
    delayMicroseconds(intervalUs);
  }
  digitalWrite(dirPin, positiveLevel ? HIGH : LOW);          // Away from the switch.
  delayMicroseconds(20);
  for (int32_t i = mmToSteps(HOME_BACKOFF_MM, MACHINE.stepsPerMm); i > 0; --i) {
    pulse(stepPin);
    delayMicroseconds(intervalUs);
  }
  return !switchPressed(switchPin);                          // The switch must be released again.
}

Error execute(const Command& command) {
  switch (command.kind) {
    case Kind::Nothing: return Error::None;
    case Kind::MotorsOn: motors(true); return Error::None;
    case Kind::MotorsOff: motors(false); homed = false; return Error::None;   // Released motors can be pushed.
    case Kind::PenUp: setPen(false); return Error::None;
    case Kind::PenDown:
      if (!homed) return Error::NotHomed;
      setPen(true);
      return Error::None;
    case Kind::Report:
      Serial.printf("X:%.2f Y:%.2f pen:%s homed:%d feed:%.0f\n", positionX / MACHINE.stepsPerMm,
                    positionY / MACHINE.stepsPerMm, penIsDown ? "down" : "up", homed ? 1 : 0, modal.feed);
      return Error::None;
    case Kind::Home:
      setPen(false);
      motors(true);
      if (!homeAxis(X_STEP_PIN, X_DIR_PIN, X_DIR_POSITIVE, X_MIN_PIN, MACHINE.maximumX) ||
          !homeAxis(Y_STEP_PIN, Y_DIR_PIN, Y_DIR_POSITIVE, Y_MIN_PIN, MACHINE.maximumY)) {
        alarm("homing failed");
        return Error::NotHomed;
      }
      positionX = 0;
      positionY = 0;
      homed = true;
      return Error::None;
    case Kind::Move: {
      if (!homed) return Error::NotHomed;
      float targetX = 0.0f;
      float targetY = 0.0f;
      const Error error = resolveTarget(command, modal, MACHINE, positionX / MACHINE.stepsPerMm,
                                        positionY / MACHINE.stepsPerMm, targetX, targetY);
      if (error != Error::None) return error;
      if (command.rapid) setPen(false);                      // Never travel fast with the pen on the paper.
      runSegment(mmToSteps(targetX, MACHINE.stepsPerMm), mmToSteps(targetY, MACHINE.stepsPerMm),
                 command.rapid ? RAPID_FEED : modal.feed, true);
      return Error::None;
    }
  }
  return Error::Unsupported;
}

void handleLine(const char* line) {
  Command command;
  Error error = parseLine(line, modal, MACHINE, command);
  if (error == Error::None) error = execute(command);
  if (error == Error::None) Serial.println("ok");
  else Serial.printf("error:%u %s\n", static_cast<unsigned>(error), errorText(error));
}

}  // namespace

void setup() {
  pinMode(DRIVERS_ENABLE_PIN, OUTPUT);       // pinMode first, then write: core 3.x ignores a write before pinMode.
  digitalWrite(DRIVERS_ENABLE_PIN, HIGH);    // Motors released until a command asks for them.
  for (const uint8_t pin : {X_STEP_PIN, X_DIR_PIN, Y_STEP_PIN, Y_DIR_PIN}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  pinMode(X_MIN_PIN, INPUT_PULLUP);
  pinMode(Y_MIN_PIN, INPUT_PULLUP);
  ledcAttach(PEN_SERVO_PIN, 50, 16);
  penTo(PEN_UP_DEG);

  Serial.begin(SERIAL_BAUD);
  Serial.println("\nNanoKit Two-Axis CNC Pen Plotter");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Serial.println("Send G28 to home. Supported: G0 G1 G21 G28 G90 G91 M3 M5 M17 M18 M114 X Y F. '!' stops a move.");
}

void loop() {
  while (Serial.available() > 0) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\n' || c == '\r') {
      if (lineOverflow) {
        Serial.printf("error:%u %s\n", static_cast<unsigned>(Error::TooLong), errorText(Error::TooLong));
      } else if (lineLength > 0) {
        lineBuffer[lineLength] = '\0';
        handleLine(lineBuffer);
      }
      lineLength = 0;
      lineOverflow = false;
    } else if (lineLength < LINE_LIMIT) {
      lineBuffer[lineLength++] = c;
    } else {
      lineOverflow = true;                   // Never execute a cut-off line.
    }
  }
}
