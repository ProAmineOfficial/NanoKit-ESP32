// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Ultrasonic Obstacle-Avoidance Robot with Servo Scanning - reference firmware for NanoKit Integrated ESP32.
// Status: compiles; the decision logic is tested on a computer; NOT yet tested on a robot.
#include <Arduino.h>

#include "avoid_logic.h"
#include "robot_base.h"

namespace {

using namespace avoid;

constexpr uint8_t TRIGGER_PIN = 5;    // NanoKit Pin 36, GPIO5. Trigger output of the HC-SR04.
constexpr uint8_t ECHO_PIN = 34;      // NanoKit Pin 2, GPIO34. Echo input, behind a 5 V to 3.3 V divider.
constexpr uint8_t SERVO_PIN = 33;     // NanoKit Pin 20, GPIO33. 50 Hz signal of the scan servo.

constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t ECHO_TIMEOUT_US = 25000;    // 25 ms covers about 4 m; no echo inside it counts as "nothing seen".
constexpr uint32_t PING_PERIOD_MS = 60;        // Leave time for the previous echo to fade.
constexpr uint32_t SERVO_SETTLE_MS = 400;      // Time for the servo to reach a new angle.
constexpr uint32_t TURN_TIME_MS = 450;         // Length of one pivot; tune it for about 90 degrees on your floor.
constexpr uint32_t REPORT_PERIOD_MS = 300;
constexpr uint8_t SERVO_RESOLUTION_BITS = 16;
constexpr uint32_t SERVO_MINIMUM_US = 500;     // Pulse for 0 degrees. Measure your own servo.
constexpr uint32_t SERVO_MAXIMUM_US = 2400;    // Pulse for 180 degrees.
constexpr float ANGLE_FRONT = 90.0f;
constexpr float ANGLE_LEFT = 150.0f;
constexpr float ANGLE_RIGHT = 30.0f;
constexpr float STOP_DISTANCE_CM = 25.0f;      // Stop when something is closer than this in front.
constexpr float CLEAR_DISTANCE_CM = 35.0f;     // A side is usable when it is at least this far.
constexpr uint8_t MAXIMUM_MISSING_PINGS = 8;   // About half a second without any echo stops the robot.
constexpr uint8_t MAXIMUM_TURNS_IN_A_ROW = 4;  // More turns without real progress means the robot is trapped.
constexpr uint32_t PROGRESS_TIME_MS = 800;     // Driving this long counts as progress.
constexpr int16_t CRUISE_SPEED = 130;
constexpr int16_t TURN_SPEED = 120;

enum class State : uint8_t { Idle, Driving, LookLeft, LookRight, LookFront, Turning, Blocked };

robot::Button button;
State state = State::Idle;
EchoWatch echoWatch;
float recent[3] = {NO_ECHO, NO_ECHO, NO_ECHO};
uint8_t recentIndex = 0;
float leftCm = NO_ECHO;
float rightCm = NO_ECHO;
Turn pendingTurn = Turn::Blocked;
uint8_t turnsInARow = 0;
uint32_t stateSinceMs = 0;
uint32_t lastPingMs = 0;
uint32_t lastReportMs = 0;

const char* stateName(State s) {
  switch (s) {
    case State::Idle: return "IDLE";
    case State::Driving: return "DRIVING";
    case State::LookLeft: return "LOOK_LEFT";
    case State::LookRight: return "LOOK_RIGHT";
    case State::LookFront: return "LOOK_FRONT";
    case State::Turning: return "TURNING";
    default: return "BLOCKED";
  }
}

void pointServo(float angleDeg) {
  ledcWrite(SERVO_PIN, servoDuty(angleDeg, SERVO_RESOLUTION_BITS, SERVO_MINIMUM_US, SERVO_MAXIMUM_US));
}

// One measurement. Blocks for the echo time, at most 25 ms.
float pingCm() {
  digitalWrite(TRIGGER_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIGGER_PIN, HIGH);
  delayMicroseconds(10);                       // The module needs a trigger pulse of at least 10 microseconds.
  digitalWrite(TRIGGER_PIN, LOW);
  return echoToCm(pulseIn(ECHO_PIN, HIGH, ECHO_TIMEOUT_US));
}

// Median of three pings taken at the current servo angle, with the wheels stopped.
float measureSideCm() {
  float values[3];
  for (float& value : values) {
    value = pingCm();
    delay(PING_PERIOD_MS);
  }
  if (values[0] == NO_ECHO && values[1] == NO_ECHO && values[2] == NO_ECHO) return NO_ECHO;
  for (float& value : values) {
    if (value == NO_ECHO) value = 1000.0f;     // Mixed result: treat the silent pings as far away.
  }
  return median3(values[0], values[1], values[2]);
}

void enterState(State next) {
  if (next != State::Driving && next != State::Turning) robot::stop();
  state = next;
  stateSinceMs = millis();
  Serial.printf("[STATE] %s\n", stateName(state));
}

void startDriving() {
  echoWatch.missing = 0;
  enterState(State::Driving);
  robot::drive(CRUISE_SPEED, CRUISE_SPEED);
}

}  // namespace

void setup() {
  robot::begin();                               // Driver asleep, button and LED ready.
  pinMode(TRIGGER_PIN, OUTPUT);
  digitalWrite(TRIGGER_PIN, LOW);
  pinMode(ECHO_PIN, INPUT);                     // Input-only pin; the divider defines its level.
  ledcAttach(SERVO_PIN, 50, SERVO_RESOLUTION_BITS);
  pointServo(ANGLE_FRONT);

  Serial.begin(SERIAL_BAUD);
  Serial.println("\nNanoKit Ultrasonic Obstacle-Avoidance Robot");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Serial.println("Hold an object 20 to 100 cm in front of the sensor, then press the button to start.");
  enterState(State::Idle);
}

void loop() {
  const bool pressed = button.pressed();
  const uint32_t now = millis();

  // The front distance is measured in IDLE too, so the sensor is proven alive before the first start.
  if ((state == State::Idle || state == State::Driving) && now - lastPingMs >= PING_PERIOD_MS) {
    lastPingMs = now;
    const float cm = pingCm();
    echoWatch.update(cm);
    recent[recentIndex] = cm == NO_ECHO ? 1000.0f : cm;
    recentIndex = (recentIndex + 1) % 3;
  }
  const float frontCm = median3(recent[0], recent[1], recent[2]);

  if (now - lastReportMs >= REPORT_PERIOD_MS) {
    lastReportMs = now;
    Serial.printf("[RUN] state=%s front=%.0f cm missing=%u\n", stateName(state), frontCm, echoWatch.missing);
  }

  if (pressed && state != State::Idle) {        // The button always stops the robot.
    turnsInARow = 0;
    pointServo(ANGLE_FRONT);
    enterState(State::Idle);
    return;
  }

  switch (state) {
    case State::Idle:
      robot::led(2000, 100);
      if (pressed) {
        if (echoWatch.seenValid) {
          startDriving();
        } else {
          Serial.println("[REFUSED] no echo seen yet: check the sensor wiring before starting");
        }
      }
      break;

    case State::Driving:
      robot::led(500, 250);
      if (now - stateSinceMs > PROGRESS_TIME_MS) turnsInARow = 0;
      if (mustStop(frontCm, echoWatch, STOP_DISTANCE_CM, MAXIMUM_MISSING_PINGS)) {
        if (echoWatch.missing >= MAXIMUM_MISSING_PINGS) {
          Serial.println("[FAULT] sensor silent: stopping");
          enterState(State::Blocked);
        } else {
          pointServo(ANGLE_LEFT);
          enterState(State::LookLeft);
        }
      }
      break;

    case State::LookLeft:
      if (now - stateSinceMs >= SERVO_SETTLE_MS) {
        leftCm = measureSideCm();
        pointServo(ANGLE_RIGHT);
        enterState(State::LookRight);
      }
      break;

    case State::LookRight:
      if (now - stateSinceMs >= SERVO_SETTLE_MS + 200) {   // The sweep from left to right is the longest move.
        rightCm = measureSideCm();
        pointServo(ANGLE_FRONT);
        enterState(State::LookFront);
      }
      break;

    case State::LookFront:
      if (now - stateSinceMs >= SERVO_SETTLE_MS) {
        pendingTurn = chooseTurn(leftCm, rightCm, CLEAR_DISTANCE_CM);
        Serial.printf("[SCAN] left=%.0f cm right=%.0f cm\n", leftCm, rightCm);
        if (pendingTurn == Turn::Blocked || ++turnsInARow > MAXIMUM_TURNS_IN_A_ROW) {
          enterState(State::Blocked);
        } else {
          enterState(State::Turning);
          const int16_t direction = pendingTurn == Turn::Left ? 1 : -1;
          robot::drive(-direction * TURN_SPEED, direction * TURN_SPEED);   // Pivot on the spot.
        }
      }
      break;

    case State::Turning:
      robot::led(200, 100);
      if (now - stateSinceMs >= TURN_TIME_MS) {
        recent[0] = recent[1] = recent[2] = 1000.0f;       // Old readings belong to the previous heading.
        startDriving();
      }
      break;

    case State::Blocked:
      robot::led(1000, 800);                               // Long on: waiting for a person.
      break;
  }
}
