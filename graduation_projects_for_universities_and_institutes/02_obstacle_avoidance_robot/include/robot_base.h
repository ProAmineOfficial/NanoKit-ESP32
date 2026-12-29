// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Drive base of the robot: TB6612FNG driver with two motors, the start/stop button and the status LED.
// Status: compiles; NOT yet tested on a robot.
#pragma once

#include <Arduino.h>

namespace robot {

constexpr uint8_t LEFT_PWM_PIN = 25;        // NanoKit Pin 3, GPIO25. PWM speed input PWMA of the driver.
constexpr uint8_t LEFT_IN1_PIN = 26;        // NanoKit Pin 37, GPIO26. Direction input AIN1.
constexpr uint8_t LEFT_IN2_PIN = 27;        // NanoKit Pin 19, GPIO27. Direction input AIN2.
constexpr uint8_t RIGHT_PWM_PIN = 14;       // NanoKit Pin 15, GPIO14. PWM speed input PWMB of the driver.
constexpr uint8_t RIGHT_IN1_PIN = 18;       // NanoKit Pin 38, GPIO18. Direction input BIN1.
constexpr uint8_t RIGHT_IN2_PIN = 19;       // NanoKit Pin 16, GPIO19. Direction input BIN2.
constexpr uint8_t DRIVER_STANDBY_PIN = 13;  // NanoKit Pin 8, GPIO13. LOW = driver asleep, the safe state.
constexpr uint8_t START_BUTTON_PIN = 4;     // NanoKit Pin 10, GPIO4. Button to GND with the internal pull-up.
constexpr uint8_t STATUS_LED_PIN = 2;       // NanoKit Pin 17, GPIO2. Onboard LED shows the state.

constexpr uint32_t PWM_FREQUENCY_HZ = 20000;  // Above hearing, inside the range the driver accepts.
constexpr uint8_t PWM_RESOLUTION_BITS = 8;    // Duty 0..255.
constexpr int16_t MAXIMUM_SPEED = 220;        // Never drive the motors at full duty.
constexpr uint32_t DEBOUNCE_MS = 40;

// One motor. Positive speed = forward, negative = backward, zero = coast.
inline void setMotor(uint8_t pwmPin, uint8_t in1Pin, uint8_t in2Pin, int16_t speed) {
  const int16_t limited = constrain(speed, static_cast<int16_t>(-MAXIMUM_SPEED), MAXIMUM_SPEED);
  digitalWrite(in1Pin, limited > 0 ? HIGH : LOW);
  digitalWrite(in2Pin, limited < 0 ? HIGH : LOW);
  ledcWrite(pwmPin, static_cast<uint32_t>(abs(limited)));
}

// Stop both motors and put the driver to sleep. Every fault path ends here.
inline void stop() {
  ledcWrite(LEFT_PWM_PIN, 0);
  ledcWrite(RIGHT_PWM_PIN, 0);
  for (const uint8_t pin : {LEFT_IN1_PIN, LEFT_IN2_PIN, RIGHT_IN1_PIN, RIGHT_IN2_PIN}) digitalWrite(pin, LOW);
  digitalWrite(DRIVER_STANDBY_PIN, LOW);
}

// Wake the driver and set both wheel speeds (-220..220).
inline void drive(int16_t left, int16_t right) {
  digitalWrite(DRIVER_STANDBY_PIN, HIGH);
  setMotor(LEFT_PWM_PIN, LEFT_IN1_PIN, LEFT_IN2_PIN, left);
  setMotor(RIGHT_PWM_PIN, RIGHT_IN1_PIN, RIGHT_IN2_PIN, right);
}

inline void begin() {
  pinMode(DRIVER_STANDBY_PIN, OUTPUT);       // pinMode first, then write: core 3.x ignores a write before pinMode.
  digitalWrite(DRIVER_STANDBY_PIN, LOW);     // The driver sleeps before anything else happens.
  for (const uint8_t pin : {LEFT_IN1_PIN, LEFT_IN2_PIN, RIGHT_IN1_PIN, RIGHT_IN2_PIN, STATUS_LED_PIN}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  ledcAttach(LEFT_PWM_PIN, PWM_FREQUENCY_HZ, PWM_RESOLUTION_BITS);
  ledcAttach(RIGHT_PWM_PIN, PWM_FREQUENCY_HZ, PWM_RESOLUTION_BITS);
  stop();
  pinMode(START_BUTTON_PIN, INPUT_PULLUP);
}

// Reports one press per debounced falling edge.
class Button {
 public:
  bool pressed() {
    const bool down = digitalRead(START_BUTTON_PIN) == LOW;
    const uint32_t now = millis();
    if (down != wasDown_ && now - changedMs_ >= DEBOUNCE_MS) {
      wasDown_ = down;
      changedMs_ = now;
      return down;
    }
    return false;
  }

 private:
  bool wasDown_ = false;
  uint32_t changedMs_ = 0;
};

// Blink pattern: the LED is on for `onMs` out of every `periodMs`.
inline void led(uint32_t periodMs, uint32_t onMs) {
  digitalWrite(STATUS_LED_PIN, (millis() % periodMs) < onMs ? HIGH : LOW);
}

}  // namespace robot
