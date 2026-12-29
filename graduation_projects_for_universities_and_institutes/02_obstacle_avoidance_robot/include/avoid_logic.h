// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure obstacle-avoidance logic: distance conversion, filtering and the turn decision.
// No pin access, so the same code runs on the robot and in test/test_avoid_logic.cpp.
#pragma once

#include <stdint.h>

namespace avoid {

constexpr float SOUND_CM_PER_US = 0.0343f;  // Speed of sound near 20 degrees Celsius.
constexpr float NO_ECHO = -1.0f;            // Marks a measurement without an echo.

// Echo time is the way there and back, so the distance is half of it.
inline float echoToCm(uint32_t echoUs) {
  return echoUs == 0 ? NO_ECHO : echoUs * SOUND_CM_PER_US / 2.0f;
}

// Middle value of three: removes one wrong reading without averaging it in.
inline float median3(float a, float b, float c) {
  if ((a >= b && a <= c) || (a <= b && a >= c)) return a;
  if ((b >= a && b <= c) || (b <= a && b >= c)) return b;
  return c;
}

// Counts pings without an echo. A few of them mean open space; many in a row mean the sensor
// can no longer be trusted (unplugged, pointing at foam, out of range) and the robot must stop.
struct EchoWatch {
  uint8_t missing = 0;
  bool seenValid = false;   // The robot may not start before the sensor produced one real echo.

  void update(float cm) {
    if (cm == NO_ECHO) {
      if (missing < 255) ++missing;
    } else {
      missing = 0;
      seenValid = true;
    }
  }
};

// Stop for a close obstacle, and also when the sensor has been silent for too long.
inline bool mustStop(float frontCm, const EchoWatch& watch, float stopCm, uint8_t maximumMissing) {
  if (watch.missing >= maximumMissing) return true;
  return frontCm != NO_ECHO && frontCm < stopCm;
}

enum class Turn : uint8_t { Left, Right, Blocked };

// A side without an echo counts as open. Both sides closer than `clearCm` means no way out.
inline Turn chooseTurn(float leftCm, float rightCm, float clearCm) {
  const float left = leftCm == NO_ECHO ? 1000.0f : leftCm;
  const float right = rightCm == NO_ECHO ? 1000.0f : rightCm;
  if (left < clearCm && right < clearCm) return Turn::Blocked;
  return left >= right ? Turn::Left : Turn::Right;
}

// LEDC duty for a servo angle: 0..180 degrees map to a pulse of minimumUs..maximumUs in a 20 ms period.
inline uint32_t servoDuty(float angleDeg, uint8_t resolutionBits, uint32_t minimumUs, uint32_t maximumUs) {
  if (angleDeg < 0.0f) angleDeg = 0.0f;
  if (angleDeg > 180.0f) angleDeg = 180.0f;
  const float pulseUs = minimumUs + (maximumUs - minimumUs) * angleDeg / 180.0f;
  const uint32_t fullScale = (1UL << resolutionBits) - 1UL;
  return static_cast<uint32_t>(pulseUs / 20000.0f * fullScale + 0.5f);
}

}  // namespace avoid
