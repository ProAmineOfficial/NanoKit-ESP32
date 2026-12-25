// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure energy-monitor logic: INA219 register conversions, energy integration and the overcurrent trip.
// No pin or bus access, so the same code runs on the board and in test/test_energy_logic.cpp.
#pragma once

#include <stdint.h>

namespace energy {

// ---- INA219 register formats ----
// Bus voltage register: bits 15..3 hold the value in steps of 4 mV, bit 0 is the overflow flag.
inline float busVolts(uint16_t reg) { return static_cast<float>(reg >> 3) * 0.004f; }
inline bool busOverflow(uint16_t reg) { return (reg & 0x0001U) != 0; }
// Shunt voltage register: signed, one step is 10 microvolts.
inline float shuntMilliVolts(int16_t reg) { return reg * 0.01f; }
inline float currentAmps(float shuntMv, float shuntOhms) { return shuntMv / 1000.0f / shuntOhms; }

struct Sample {
  float volts;
  float amps;
  bool valid;      // false: bus error or overflow, so the numbers must not be used
};

inline float powerWatts(const Sample& sample) { return sample.volts * sample.amps; }

// ---- Energy: two integration rules side by side, for the comparison experiment ----
struct Integrator {
  double trapezoidWh = 0.0;     // mean of two neighbouring power values times the interval
  double rectangleWh = 0.0;     // the newer power value times the interval
  float lastWatts = 0.0f;
  uint32_t lastMs = 0;
  bool hasLast = false;
  uint32_t samples = 0;
  uint32_t dropped = 0;         // invalid samples; the interval across them is not integrated
};

inline void integrate(Integrator& i, const Sample& sample, uint32_t nowMs) {
  if (!sample.valid) {
    ++i.dropped;
    i.hasLast = false;          // Never bridge a gap with a guessed value.
    return;
  }
  const float watts = powerWatts(sample);
  if (i.hasLast) {
    const double hours = (nowMs - i.lastMs) / 3600000.0;
    i.trapezoidWh += (watts + i.lastWatts) / 2.0 * hours;
    i.rectangleWh += watts * hours;
  }
  i.lastWatts = watts;
  i.lastMs = nowMs;
  i.hasLast = true;
  ++i.samples;
}

// ---- Overcurrent trip: latches after several samples in a row above the limit ----
struct Trip {
  bool tripped = false;
  uint8_t above = 0;
};

inline void watch(Trip& trip, const Sample& sample, float limitAmps, uint8_t samplesToTrip) {
  if (trip.tripped || !sample.valid) return;
  if (sample.amps > limitAmps) {
    if (++trip.above >= samplesToTrip) trip.tripped = true;
  } else {
    trip.above = 0;
  }
}

inline bool limitValid(float amps) { return amps >= 0.05f && amps <= 3.0f; }   // Inside the range of a 0.1 ohm shunt.

}  // namespace energy
