// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/irrigation_logic.h. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_irrigation_logic.cpp -o test_irrigation_logic && ./test_irrigation_logic
#include <cmath>
#include <cstdio>
#include <cstdlib>

#include "irrigation_logic.h"

using namespace irrigation;

static int failures = 0;

#define CHECK(condition)                                                      \
  do {                                                                        \
    if (!(condition)) {                                                       \
      std::printf("FAIL line %d: %s\n", __LINE__, #condition);                \
      ++failures;                                                             \
    }                                                                         \
  } while (0)

int main() {
  // SHT31: the checksum example of the sensor's data sheet (0xBEEF -> 0x92) and the two ends of each scale.
  const uint8_t example[2] = {0xBE, 0xEF};
  CHECK(shtCrc(example, 2) == 0x92);
  CHECK(std::fabs(shtTemperatureC(0) + 45.0f) < 1e-3f && std::fabs(shtTemperatureC(65535) - 130.0f) < 1e-3f);
  CHECK(std::fabs(shtHumidityPercent(32768) - 50.0f) < 0.01f);

  // Soil probe: dry reads high, wet reads low; far outside the span is a fault.
  const SoilCalibration calibration = {2800, 1300};
  CHECK(moisturePercent(2800, calibration) == 0.0f && moisturePercent(1300, calibration) == 100.0f);
  CHECK(std::fabs(moisturePercent(2050, calibration) - 50.0f) < 0.01f);
  CHECK(moisturePercent(4000, calibration) == 0.0f && moisturePercent(100, calibration) == 100.0f);
  CHECK(soilPlausible(2000, calibration) && soilPlausible(2900, calibration));
  CHECK(!soilPlausible(4095, calibration) && !soilPlausible(0, calibration));
  CHECK(!soilPlausible(2000, {1500, 1500}));

  const Settings settings = {35.0f, 55.0f, 20000, 120000};
  CHECK(settingsValid(settings));
  CHECK(!settingsValid({50.0f, 51.0f, 20000, 120000}));      // Hysteresis too small.
  CHECK(!settingsValid({35.0f, 55.0f, 500, 120000}));        // Run time too short.
  CHECK(!settingsValid({35.0f, 55.0f, 900000, 120000}));     // Run time too long.

  // Automatic: starts when dry, stops when wet enough, then rests.
  Controller c;
  update(c, settings, {50.0f, true, true, true, false}, 1000);
  CHECK(!c.pumpOn);                                          // Between the thresholds: stay off.
  update(c, settings, {30.0f, true, true, true, false}, 2000);
  CHECK(c.pumpOn);
  update(c, settings, {45.0f, true, true, true, false}, 5000);
  CHECK(c.pumpOn);                                           // Hysteresis: keeps running until the stop threshold.
  update(c, settings, {56.0f, true, true, true, false}, 8000);
  CHECK(!c.pumpOn);
  update(c, settings, {20.0f, true, true, true, false}, 60000);
  CHECK(!c.pumpOn && c.block == Block::Resting);             // Dry again, but still resting.
  update(c, settings, {20.0f, true, true, true, false}, 8000 + 120000);
  CHECK(c.pumpOn);

  // The longest run stops the pump even if the soil never gets wet.
  update(c, settings, {20.0f, true, true, true, false}, 8000 + 120000 + 19999);
  CHECK(c.pumpOn);
  update(c, settings, {20.0f, true, true, true, false}, 8000 + 120000 + 20000);
  CHECK(!c.pumpOn);

  // Interlocks win: empty tank and implausible probe stop a running pump at once.
  Controller d;
  update(d, settings, {10.0f, true, true, true, false}, 0);
  CHECK(d.pumpOn);
  update(d, settings, {10.0f, true, false, true, false}, 100);
  CHECK(!d.pumpOn && d.block == Block::TankEmpty);
  Controller e;
  update(e, settings, {10.0f, false, true, true, false}, 0);
  CHECK(!e.pumpOn && e.block == Block::SoilSensorFault);

  // Manual: runs only on request, also with a faulty probe, and stops when released or after the longest run.
  Controller m;
  update(m, settings, {10.0f, false, true, false, false}, 0);
  CHECK(!m.pumpOn);
  update(m, settings, {10.0f, false, true, false, true}, 100);
  CHECK(m.pumpOn);
  update(m, settings, {10.0f, false, true, false, false}, 200);
  CHECK(!m.pumpOn);
  update(m, settings, {10.0f, false, false, false, true}, 500000);
  CHECK(!m.pumpOn && m.block == Block::TankEmpty);           // Manual mode cannot override the empty tank.

  if (failures == 0) std::printf("test_irrigation_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
