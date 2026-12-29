// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Stand-in for <Arduino.h> used only by the computer test of the flight logic (test/test_flight_logic.cpp).
// It supplies the few names the tested files need and records every LEDC write instead of driving a pin,
// so the test can prove which pulse would have reached each motor channel. It is never part of a firmware build.
#pragma once

#include <cstddef>
#include <cstdint>
#include <vector>

typedef unsigned int UBaseType_t;          // FreeRTOS priority type named in board_config.h

struct LedcWrite {
  uint8_t channel;
  uint32_t duty;
};

inline std::vector<LedcWrite> &ledcLog() {
  static std::vector<LedcWrite> log;
  return log;
}

inline bool ledcAttachChannel(uint8_t, uint32_t, uint8_t, int8_t) { return true; }

inline bool ledcWriteChannel(uint8_t channel, uint32_t duty) {
  ledcLog().push_back({channel, duty});
  return true;
}
