// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Autonomous Maze-Mapping and Navigation Robot - reference firmware for NanoKit Integrated ESP32.
// Status: compiles; the map and planner are tested on a computer; NOT yet tested on a robot.
#include <Arduino.h>

#include "maze_logic.h"
#include "robot_base.h"

namespace {

using namespace maze;

constexpr uint8_t LEFT_ENCODER_A_PIN = 16;    // NanoKit Pin 40, GPIO16. Left encoder channel A (interrupt).
constexpr uint8_t LEFT_ENCODER_B_PIN = 17;    // NanoKit Pin 39, GPIO17. Left encoder channel B (direction).
constexpr uint8_t RIGHT_ENCODER_A_PIN = 5;    // NanoKit Pin 36, GPIO5. Right encoder channel A (interrupt).
constexpr uint8_t RIGHT_ENCODER_B_PIN = 23;   // NanoKit Pin 24, GPIO23. Right encoder channel B (direction).
constexpr uint8_t FRONT_TRIGGER_PIN = 33;     // NanoKit Pin 20, GPIO33. Trigger of the front sensor.
constexpr uint8_t FRONT_ECHO_PIN = 34;        // NanoKit Pin 2, GPIO34. Echo of the front sensor, behind a divider.
constexpr uint8_t LEFT_TRIGGER_PIN = 32;      // NanoKit Pin 7, GPIO32. Trigger of the left sensor.
constexpr uint8_t LEFT_ECHO_PIN = 35;         // NanoKit Pin 6, GPIO35. Echo of the left sensor, behind a divider.
constexpr uint8_t RIGHT_TRIGGER_PIN = 21;     // NanoKit Pin 23, GPIO21. Trigger of the right sensor.
constexpr uint8_t RIGHT_ECHO_PIN = 36;        // NanoKit Pin 5, GPIO36. Echo of the right sensor, behind a divider.

// ---- Values that MUST be measured on your own robot and maze before the first run ----
constexpr float TICKS_PER_MM = 2.0f;          // Encoder ticks per millimetre of travel (starting value: measure it on your robot).
constexpr float CELL_MM = 180.0f;             // Centre-to-centre distance of two cells.
constexpr float TICKS_PER_QUARTER_TURN = 230.0f;  // Ticks per wheel for a 90 degree pivot (starting value: measure it on your robot).
constexpr float WALL_DISTANCE_CM = 12.0f;     // A reading below this at a cell centre is a wall.
constexpr float FRONT_STOP_CM = 4.0f;         // Never drive closer to a front wall than this.

constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t ECHO_TIMEOUT_US = 6000;    // About 1 m: enough inside a maze, and keeps a ping short.
constexpr uint32_t STALL_TIMEOUT_MS = 700;    // No encoder tick for this long while driving means a blocked wheel.
constexpr uint32_t MOVE_TIMEOUT_MS = 6000;    // No single move may take longer.
constexpr int16_t MOVE_SPEED = 110;
constexpr int16_t TURN_SPEED = 100;
constexpr float HEADING_GAIN = 2.0f;          // PWM counts per tick of difference between the wheels.
constexpr int8_t GOAL_X = SIZE - 1;
constexpr int8_t GOAL_Y = SIZE - 1;

enum class State : uint8_t { Idle, ToGoal, AtGoal, ToStart, Fault };
enum class MoveResult : uint8_t { Done, Stalled, TimedOut, Aborted };

robot::Button button;
State state = State::Idle;
Map wallMap;
uint8_t distanceMap[SIZE][SIZE];
int8_t cellX = 0;
int8_t cellY = 0;
Heading heading = North;
volatile int32_t leftTicks = 0;
volatile int32_t rightTicks = 0;

void IRAM_ATTR onLeftEncoder() { leftTicks += digitalRead(LEFT_ENCODER_B_PIN) ? -1 : 1; }
void IRAM_ATTR onRightEncoder() { rightTicks += digitalRead(RIGHT_ENCODER_B_PIN) ? 1 : -1; }

void readTicks(int32_t& left, int32_t& right) {
  noInterrupts();                              // Read both counters as one consistent pair.
  left = leftTicks;
  right = rightTicks;
  interrupts();
}

void clearTicks() {
  noInterrupts();
  leftTicks = 0;
  rightTicks = 0;
  interrupts();
}

float pingCm(uint8_t triggerPin, uint8_t echoPin) {
  digitalWrite(triggerPin, LOW);
  delayMicroseconds(2);
  digitalWrite(triggerPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(triggerPin, LOW);
  const uint32_t echoUs = pulseIn(echoPin, HIGH, ECHO_TIMEOUT_US);
  return echoUs == 0 ? 1000.0f : echoUs * 0.0343f / 2.0f;    // No echo inside 1 m: nothing there.
}

// A wall is reported only when two of three pings agree, so one stray echo does not draw a wall.
bool wallSeen(uint8_t triggerPin, uint8_t echoPin) {
  uint8_t hits = 0;
  for (uint8_t i = 0; i < 3; ++i) {
    if (pingCm(triggerPin, echoPin) < WALL_DISTANCE_CM) ++hits;
    delay(15);                                 // Let the echo of the previous ping fade.
  }
  return hits >= 2;
}

// Drive both wheels until `targetTicks` is reached. `leftSign` and `rightSign` choose forward, backward or a pivot.
MoveResult move(float targetTicks, int8_t leftSign, int8_t rightSign, int16_t speed, bool watchFront) {
  clearTicks();
  const uint32_t startMs = millis();
  uint32_t lastTickMs = startMs;
  int32_t lastSum = 0;
  while (true) {
    int32_t left;
    int32_t right;
    readTicks(left, right);
    const int32_t leftAbs = abs(left);
    const int32_t rightAbs = abs(right);
    const uint32_t now = millis();
    if ((leftAbs + rightAbs) / 2.0f >= targetTicks) break;
    if (leftAbs + rightAbs != lastSum) {
      lastSum = leftAbs + rightAbs;
      lastTickMs = now;
    }
    if (button.pressed()) { robot::stop(); return MoveResult::Aborted; }
    if (now - lastTickMs > STALL_TIMEOUT_MS) { robot::stop(); return MoveResult::Stalled; }
    if (now - startMs > MOVE_TIMEOUT_MS) { robot::stop(); return MoveResult::TimedOut; }
    if (watchFront && pingCm(FRONT_TRIGGER_PIN, FRONT_ECHO_PIN) < FRONT_STOP_CM) break;   // Wall closer than expected.
    const int16_t correction = static_cast<int16_t>(HEADING_GAIN * (leftAbs - rightAbs)); // Keep both wheels in step.
    robot::drive(leftSign * (speed - correction), rightSign * (speed + correction));
    delay(5);
  }
  robot::drive(0, 0);                          // Short brake phase with the driver still awake.
  delay(120);
  robot::stop();
  return MoveResult::Done;
}

void printMap() {
  Serial.println("[MAP] walls seen so far (N at the top, robot start at the bottom left):");
  for (int8_t y = SIZE - 1; y >= 0; --y) {
    String top;
    String middle;
    for (int8_t x = 0; x < SIZE; ++x) {
      top += wallAt(wallMap, x, y, North) ? "+---" : "+   ";
      middle += wallAt(wallMap, x, y, West) ? "|" : " ";
      middle += (x == cellX && y == cellY) ? " R " : wallMap.visited[x][y] ? " . " : "   ";
    }
    Serial.println(top + "+");
    Serial.println(middle + (wallAt(wallMap, SIZE - 1, y, East) ? "|" : " "));
  }
  String bottom;
  for (int8_t x = 0; x < SIZE; ++x) bottom += "+---";
  Serial.println(bottom + "+");
}

void fault(const char* reason) {
  robot::stop();
  state = State::Fault;
  Serial.printf("[FAULT] %s at cell (%d,%d): position is no longer certain\n", reason, cellX, cellY);
}

// One planning step towards (targetX,targetY). Returns true when the target cell is reached.
bool stepTowards(int8_t targetX, int8_t targetY) {
  observe(wallMap, cellX, cellY, heading, wallSeen(FRONT_TRIGGER_PIN, FRONT_ECHO_PIN),
          wallSeen(LEFT_TRIGGER_PIN, LEFT_ECHO_PIN), wallSeen(RIGHT_TRIGGER_PIN, RIGHT_ECHO_PIN));
  if (cellX == targetX && cellY == targetY) return true;
  flood(wallMap, targetX, targetY, distanceMap);
  const Step step = nextStep(wallMap, distanceMap, cellX, cellY, heading);
  if (!step.possible) { fault("no open route to the target"); return false; }

  const int8_t turns = quarterTurns(heading, step.heading);
  for (int8_t i = 0; i < abs(turns); ++i) {
    const int8_t direction = turns > 0 ? 1 : -1;            // +1 turns right: left wheel forward, right wheel back.
    const MoveResult result = move(TICKS_PER_QUARTER_TURN, direction, static_cast<int8_t>(-direction), TURN_SPEED, false);
    if (result != MoveResult::Done) { fault(result == MoveResult::Aborted ? "stopped by the button" : "turn failed"); return false; }
    heading = turned(heading, direction);
  }
  const MoveResult result = move(CELL_MM * TICKS_PER_MM, 1, 1, MOVE_SPEED, true);
  if (result != MoveResult::Done) { fault(result == MoveResult::Aborted ? "stopped by the button" : "move failed"); return false; }
  cellX = static_cast<int8_t>(cellX + DX[heading]);
  cellY = static_cast<int8_t>(cellY + DY[heading]);
  Serial.printf("[POSE] cell (%d,%d) heading %u\n", cellX, cellY, static_cast<unsigned>(heading));
  return false;
}

}  // namespace

void setup() {
  robot::begin();                              // Driver asleep, button and LED ready.
  for (const uint8_t pin : {FRONT_TRIGGER_PIN, LEFT_TRIGGER_PIN, RIGHT_TRIGGER_PIN}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  for (const uint8_t pin : {FRONT_ECHO_PIN, LEFT_ECHO_PIN, RIGHT_ECHO_PIN, LEFT_ENCODER_B_PIN, RIGHT_ENCODER_B_PIN}) {
    pinMode(pin, INPUT);
  }
  pinMode(LEFT_ENCODER_A_PIN, INPUT);
  pinMode(RIGHT_ENCODER_A_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(LEFT_ENCODER_A_PIN), onLeftEncoder, RISING);
  attachInterrupt(digitalPinToInterrupt(RIGHT_ENCODER_A_PIN), onRightEncoder, RISING);

  Serial.begin(SERIAL_BAUD);
  Serial.println("\nNanoKit Maze-Mapping and Navigation Robot");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Serial.println("Place the robot in cell (0,0) facing north, then press the button.");
  reset(wallMap);
}

void loop() {
  const bool pressed = button.pressed();
  switch (state) {
    case State::Idle:
      robot::led(2000, 100);
      if (pressed) {
        reset(wallMap);
        cellX = 0;
        cellY = 0;
        heading = North;
        state = State::ToGoal;
        Serial.println("[STATE] exploring towards the goal");
      }
      break;

    case State::ToGoal:
      robot::led(500, 250);
      if (stepTowards(GOAL_X, GOAL_Y)) {
        state = State::AtGoal;
        Serial.println("[STATE] goal reached; press the button to return to the start");
        printMap();
      }
      break;

    case State::AtGoal:
      robot::led(300, 150);
      if (pressed) {
        state = State::ToStart;
        Serial.println("[STATE] returning with the recorded map");
      }
      break;

    case State::ToStart:
      robot::led(500, 250);
      if (stepTowards(0, 0)) {
        state = State::Idle;
        Serial.println("[STATE] back at the start");
        printMap();
      }
      break;

    case State::Fault:
      robot::led(1000, 800);                   // Long on: a person must put the robot back at the start.
      if (pressed) {
        state = State::Idle;
        Serial.println("[STATE] idle; place the robot in cell (0,0) facing north");
      }
      break;
  }
}
