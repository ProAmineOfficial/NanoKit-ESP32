// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure line-following logic. Nothing here touches a pin, so the same code runs on the
// robot and in test/test_line_logic.cpp on a computer.
#pragma once

#include <stddef.h>
#include <stdint.h>

namespace linefollow {

constexpr size_t SENSOR_COUNT = 5;          // Five sensors give a position estimate between the outer two.
constexpr int16_t POSITION_LIMIT = 2000;    // Position runs from -2000 (line under sensor 1) to +2000 (sensor 5).
constexpr uint16_t FULL_SCALE = 1000;       // Every calibrated reading is scaled to 0..1000.

// Smallest and largest raw value each sensor saw while the robot was swept across the line.
struct Calibration {
  uint16_t minimum[SENSOR_COUNT];
  uint16_t maximum[SENSOR_COUNT];
};

inline void resetCalibration(Calibration& calibration) {
  for (size_t i = 0; i < SENSOR_COUNT; ++i) {
    calibration.minimum[i] = 4095;          // Start above any 12-bit reading so the first sample replaces it.
    calibration.maximum[i] = 0;             // Start below any reading for the same reason.
  }
}

inline void updateCalibration(Calibration& calibration, const uint16_t raw[SENSOR_COUNT]) {
  for (size_t i = 0; i < SENSOR_COUNT; ++i) {
    if (raw[i] < calibration.minimum[i]) calibration.minimum[i] = raw[i];
    if (raw[i] > calibration.maximum[i]) calibration.maximum[i] = raw[i];
  }
}

// A sensor that never saw both the floor and the line has too small a span to be trusted.
inline bool calibrationUsable(const Calibration& calibration, uint16_t minimumSpan) {
  for (size_t i = 0; i < SENSOR_COUNT; ++i) {
    if (calibration.maximum[i] < calibration.minimum[i]) return false;
    if (calibration.maximum[i] - calibration.minimum[i] < minimumSpan) return false;
  }
  return true;
}

// Scale one raw reading to 0 (bright floor) .. 1000 (dark line) using that sensor's own span.
inline uint16_t normalise(uint16_t raw, uint16_t minimum, uint16_t maximum) {
  if (maximum <= minimum) return 0;
  if (raw <= minimum) return 0;
  if (raw >= maximum) return FULL_SCALE;
  return static_cast<uint16_t>((static_cast<uint32_t>(raw - minimum) * FULL_SCALE) / (maximum - minimum));
}

struct LineReading {
  bool onLine;        // false when no sensor sees the line
  int16_t position;   // -2000 .. +2000, 0 = line under the centre sensor
};

// Weighted average of the sensor positions. When the line is lost the result saturates
// to the side where the line was seen last, so the robot keeps turning towards it.
inline LineReading locateLine(const uint16_t normalised[SENSOR_COUNT], int16_t lastPosition,
                              uint16_t detectThreshold) {
  uint32_t weighted = 0;
  uint32_t sum = 0;
  bool seen = false;
  for (size_t i = 0; i < SENSOR_COUNT; ++i) {
    const uint16_t value = normalised[i];
    if (value >= detectThreshold) seen = true;
    if (value > FULL_SCALE / 20) {          // Ignore readings under 5 % so floor noise does not pull the average.
      weighted += static_cast<uint32_t>(value) * (i * 1000U);
      sum += value;
    }
  }
  if (!seen || sum == 0) {
    return {false, static_cast<int16_t>(lastPosition < 0 ? -POSITION_LIMIT : POSITION_LIMIT)};
  }
  return {true, static_cast<int16_t>(static_cast<int32_t>(weighted / sum) - POSITION_LIMIT)};
}

struct PdState {
  int16_t previousError;
};

struct MotorCommand {
  int16_t left;    // 0 .. maximumSpeed (PWM counts)
  int16_t right;
};

inline int16_t clampSpeed(float value, int16_t maximumSpeed) {
  if (value < 0.0f) return 0;               // The reference robot never reverses a wheel while following.
  if (value > maximumSpeed) return maximumSpeed;
  return static_cast<int16_t>(value);
}

// PD steering: a positive error (line to the right) speeds up the left wheel and slows the right one.
inline MotorCommand steer(int16_t error, PdState& state, float kp, float kd, int16_t baseSpeed,
                          int16_t maximumSpeed) {
  const int16_t derivative = static_cast<int16_t>(error - state.previousError);
  state.previousError = error;
  const float correction = kp * error + kd * derivative;
  return {clampSpeed(baseSpeed + correction, maximumSpeed), clampSpeed(baseSpeed - correction, maximumSpeed)};
}

}  // namespace linefollow
