// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Camera-Based Autonomous Lane-Following Robot - motor controller on NanoKit Integrated ESP32.
// It never sees an image: it receives lane frames from the camera node over UART2, checks them
// and steers. Status: compiles; the logic is tested on a computer; NOT yet tested on a robot.
#include <Arduino.h>

#include "lane_logic.h"
#include "robot_base.h"

namespace {

using namespace lane;

constexpr uint8_t VISION_RX_PIN = 16;          // NanoKit Pin 40, GPIO16. UART2 RX, wired to TX of the camera node.

constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t LINK_BAUD = 115200;
constexpr uint32_t STALE_AFTER_MS = 250;       // No valid frame for this long: the picture is unknown, stop.
constexpr uint8_t MINIMUM_CONFIDENCE = 50;     // Percent of image rows in which the lane was found.
constexpr uint8_t MAXIMUM_WEAK_FRAMES = 5;     // This many weak frames in a row stop the robot.
constexpr uint32_t REPORT_PERIOD_MS = 300;
constexpr int16_t BASE_SPEED = 110;            // Start slowly: the camera delivers only a few frames per second.

enum class State : uint8_t { Idle, Running, Stopped };

robot::Button button;
State state = State::Idle;
LaneWatch watch;
Frame lastFrame{0, 0, 0};
int16_t previousOffset = 0;
float kp = 0.09f;                              // PWM counts per offset unit.
float kd = 0.20f;
char lineBuffer[40];
size_t lineLength = 0;
uint32_t rejectedFrames = 0;
uint32_t lastReportMs = 0;

const char* stateName(State s) {
  return s == State::Idle ? "IDLE" : s == State::Running ? "RUNNING" : "STOPPED";
}

void enterState(State next) {
  if (next != State::Running) robot::stop();
  state = next;
  Serial.printf("[STATE] %s\n", stateName(state));
}

// Collect characters from the camera node; a complete line is checked and either accepted or counted as rejected.
bool readFrame() {
  bool accepted = false;
  while (Serial2.available() > 0) {
    const char c = static_cast<char>(Serial2.read());
    if (c == '\n') {
      lineBuffer[lineLength] = '\0';
      Frame frame;
      if (parseFrame(lineBuffer, frame)) {
        lastFrame = frame;
        watch.accept(frame, millis(), MINIMUM_CONFIDENCE);
        accepted = true;
      } else if (lineLength > 0) {
        ++rejectedFrames;
      }
      lineLength = 0;
    } else if (c != '\r') {
      if (lineLength < sizeof(lineBuffer) - 1) lineBuffer[lineLength++] = c;
      else lineLength = 0;                       // Overlong line: drop it and wait for the next one.
    }
  }
  return accepted;
}

}  // namespace

void setup() {
  robot::begin();                                // Driver asleep, button and LED ready.
  Serial.begin(SERIAL_BAUD);
  Serial2.begin(LINK_BAUD, SERIAL_8N1, VISION_RX_PIN, -1);   // Receive only: the controller sends nothing back.
  Serial.println("\nNanoKit Camera-Based Lane-Following Robot - motor controller");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Serial.println("Waiting for lane frames from the camera node. Press the button to start.");
  enterState(State::Idle);
}

void loop() {
  const bool newFrame = readFrame();
  const bool pressed = button.pressed();
  const uint32_t now = millis();
  const bool trusted = watch.trusted(now, STALE_AFTER_MS, MAXIMUM_WEAK_FRAMES);

  if (now - lastReportMs >= REPORT_PERIOD_MS) {
    lastReportMs = now;
    Serial.printf("[RUN] state=%s trusted=%d seq=%u offset=%d confidence=%u rejected=%lu\n", stateName(state),
                  trusted ? 1 : 0, lastFrame.sequence, lastFrame.offset, lastFrame.confidence,
                  static_cast<unsigned long>(rejectedFrames));
  }

  switch (state) {
    case State::Idle:
    case State::Stopped:
      robot::led(state == State::Idle ? 2000 : 1000, state == State::Idle ? 100 : 800);
      if (pressed) {
        if (trusted) {
          previousOffset = lastFrame.offset;
          enterState(State::Running);
        } else {
          Serial.println("[REFUSED] no fresh, confident lane frame: check the camera node and the link");
        }
      }
      break;

    case State::Running:
      robot::led(500, 250);
      if (pressed) {                             // The button always stops the robot.
        enterState(State::Idle);
        break;
      }
      if (!trusted) {                            // Stale or weak picture: stop and wait for a person.
        Serial.println("[STOP] lane lost or link stale");
        enterState(State::Stopped);
        break;
      }
      if (newFrame) {                            // Steer once per frame, so the derivative uses real frame steps.
        const Speeds speeds = steer(lastFrame.offset, previousOffset, kp, kd, BASE_SPEED, robot::MAXIMUM_SPEED);
        previousOffset = lastFrame.offset;
        robot::drive(speeds.left, speeds.right);
      }
      break;
  }
}
