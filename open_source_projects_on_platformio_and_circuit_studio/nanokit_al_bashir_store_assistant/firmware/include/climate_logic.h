// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - ambient temperature and humidity of the base.
//
// Pure logic, no pin access. It tells three things apart that must never be confused: a warm reading that lasted,
// a sensor that stopped answering, and no reading yet. It measures the air around the base. It is not a fire
// detector and says nothing about fire: real premises need their own approved detection.
#pragma once

#include <stdint.h>

namespace bashir {

struct ClimateSample { bool valid; float tempC; float humidity; };

enum class ClimateStatus : uint8_t { Unknown, Ok, Warm, SensorFault };

struct ClimateConfig {
  float warmC = 40.0f;             // configurable by the owner within documented bounds
  float clearBelowC = 38.0f;       // hysteresis
  uint32_t sustainMs = 60000;      // a warm reading must last this long
  uint32_t faultAfterMs = 15000;   // no valid reading for this long is a sensor fault
};

// A DHT22 reports -40..80 C and 0..100 %. Anything else is a transmission error, not weather.
inline bool plausible(const ClimateSample &sample) {
  return sample.valid && sample.tempC >= -40.0f && sample.tempC <= 80.0f && sample.humidity >= 0.0f && sample.humidity <= 100.0f;
}

class ClimateMonitor {
 public:
  explicit ClimateMonitor(ClimateConfig config = ClimateConfig()) : config_(config) {}
  bool setWarmThreshold(float warmC) {                       // bounds the owner may choose from
    if (warmC < 30.0f || warmC > 60.0f) return false;
    config_.warmC = warmC;
    config_.clearBelowC = warmC - 2.0f;
    return true;
  }
  ClimateStatus update(uint32_t nowMs, ClimateSample sample) {
    if (!started_) { started_ = true; startMs_ = nowMs; }
    if (plausible(sample)) {
      last_ = sample;
      lastValidMs_ = nowMs;
      everValid_ = true;
      if (sample.tempC >= config_.warmC) { if (!above_) { above_ = true; aboveSince_ = nowMs; } }
      else if (sample.tempC < config_.clearBelowC) { above_ = false; warm_ = false; }
      if (above_ && nowMs - aboveSince_ >= config_.sustainMs) warm_ = true;
    }
    const uint32_t silentSince = everValid_ ? lastValidMs_ : startMs_;
    if (nowMs - silentSince >= config_.faultAfterMs) return status_ = ClimateStatus::SensorFault;   // a dead sensor is never "hot"
    if (!everValid_) return status_ = ClimateStatus::Unknown;
    return status_ = warm_ ? ClimateStatus::Warm : ClimateStatus::Ok;
  }
  ClimateStatus status() const { return status_; }
  ClimateSample lastValid() const { return last_; }
  bool hasReading() const { return everValid_; }
  uint32_t ageMs(uint32_t nowMs) const { return everValid_ ? nowMs - lastValidMs_ : 0; }

 private:
  ClimateConfig config_;
  ClimateSample last_ = {false, 0.0f, 0.0f};
  ClimateStatus status_ = ClimateStatus::Unknown;
  bool started_ = false, everValid_ = false, above_ = false, warm_ = false;
  uint32_t startMs_ = 0, lastValidMs_ = 0, aboveSince_ = 0;
};

}  // namespace bashir
