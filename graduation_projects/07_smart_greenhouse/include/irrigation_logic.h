// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure greenhouse logic: sensor conversions and the irrigation controller with its interlocks.
// No pin access, so the same code runs on the board and in test/test_irrigation_logic.cpp.
#pragma once

#include <stddef.h>
#include <stdint.h>

namespace irrigation {

// ---- SHT31 conversions (formulas and CRC of the sensor's data format) ----
inline float shtTemperatureC(uint16_t raw) { return -45.0f + 175.0f * raw / 65535.0f; }
inline float shtHumidityPercent(uint16_t raw) { return 100.0f * raw / 65535.0f; }

// CRC-8, polynomial 0x31, start value 0xFF: protects each two-byte value of the sensor.
inline uint8_t shtCrc(const uint8_t* data, size_t length) {
  uint8_t crc = 0xFF;
  for (size_t i = 0; i < length; ++i) {
    crc ^= data[i];
    for (uint8_t bit = 0; bit < 8; ++bit) crc = (crc & 0x80) ? static_cast<uint8_t>((crc << 1) ^ 0x31) : static_cast<uint8_t>(crc << 1);
  }
  return crc;
}

// ---- Soil moisture ----
struct SoilCalibration {
  uint16_t rawDry;   // reading in dry air or dry soil (the higher value on a capacitive probe)
  uint16_t rawWet;   // reading in water or saturated soil
};

// A reading far outside the calibrated span means an unplugged or shorted probe.
inline bool soilPlausible(uint16_t raw, const SoilCalibration& calibration) {
  if (calibration.rawDry <= calibration.rawWet + 100) return false;         // Calibration itself is unusable.
  const uint16_t margin = static_cast<uint16_t>((calibration.rawDry - calibration.rawWet) / 4);
  return raw + margin >= calibration.rawWet && raw <= calibration.rawDry + margin;
}

inline float moisturePercent(uint16_t raw, const SoilCalibration& calibration) {
  if (calibration.rawDry <= calibration.rawWet) return 0.0f;
  const float percent = 100.0f * (static_cast<float>(calibration.rawDry) - raw) / (calibration.rawDry - calibration.rawWet);
  return percent < 0.0f ? 0.0f : percent > 100.0f ? 100.0f : percent;
}

// ---- Irrigation controller ----
struct Settings {
  float startBelow;      // percent: start watering under this moisture
  float stopAbove;       // percent: stop watering above this moisture
  uint32_t maximumRunMs; // the pump never runs longer than this in one go
  uint32_t minimumRestMs;// the pump rests at least this long between two runs
};

inline bool settingsValid(const Settings& s) {
  return s.startBelow >= 0.0f && s.stopAbove <= 100.0f && s.stopAbove >= s.startBelow + 2.0f &&
         s.maximumRunMs >= 1000 && s.maximumRunMs <= 300000 && s.minimumRestMs >= 5000;
}

enum class Block : uint8_t { None = 0, TankEmpty = 1, SoilSensorFault = 2, Resting = 3 };

struct Inputs {
  float moisture;
  bool soilValid;
  bool waterAvailable;
  bool automatic;        // false = manual mode
  bool manualRequest;    // "run once" asked from the web page, manual mode only
};

struct Controller {
  bool pumpOn = false;
  bool everRan = false;
  uint32_t changedMs = 0;
  Block block = Block::None;
};

inline void switchPump(Controller& c, bool on, uint32_t nowMs) {
  if (c.pumpOn == on) return;
  c.pumpOn = on;
  c.changedMs = nowMs;
  if (on) c.everRan = true;
}

// One control step. Interlocks come first and always win over a request to run.
inline void update(Controller& c, const Settings& s, const Inputs& in, uint32_t nowMs) {
  c.block = Block::None;
  if (!in.waterAvailable) {                        // Dry-run protection.
    c.block = Block::TankEmpty;
    switchPump(c, false, nowMs);
    return;
  }
  if (in.automatic && !in.soilValid) {             // Never water blind.
    c.block = Block::SoilSensorFault;
    switchPump(c, false, nowMs);
    return;
  }
  if (c.pumpOn) {
    const bool tooLong = nowMs - c.changedMs >= s.maximumRunMs;
    const bool wetEnough = in.automatic && in.moisture >= s.stopAbove;
    const bool released = !in.automatic && !in.manualRequest;
    if (tooLong || wetEnough || released) switchPump(c, false, nowMs);
    return;
  }
  if (c.everRan && nowMs - c.changedMs < s.minimumRestMs) {   // Let the water spread before deciding again.
    c.block = Block::Resting;
    return;
  }
  const bool wanted = in.automatic ? in.moisture < s.startBelow : in.manualRequest;
  if (wanted) switchPump(c, true, nowMs);
}

}  // namespace irrigation
