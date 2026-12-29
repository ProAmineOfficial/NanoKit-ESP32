// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/line_logic.h. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_line_logic.cpp -o test_line_logic && ./test_line_logic
#include <cstdio>
#include <cstdlib>

#include "line_logic.h"

using namespace linefollow;

static int failures = 0;

#define CHECK(condition)                                                      \
  do {                                                                        \
    if (!(condition)) {                                                       \
      std::printf("FAIL line %d: %s\n", __LINE__, #condition);                \
      ++failures;                                                             \
    }                                                                         \
  } while (0)

int main() {
  // Calibration follows the smallest and largest value of each sensor.
  Calibration calibration;
  resetCalibration(calibration);
  const uint16_t floorValues[SENSOR_COUNT] = {300, 320, 310, 305, 315};
  const uint16_t lineValues[SENSOR_COUNT] = {3000, 3100, 3050, 2950, 3020};
  updateCalibration(calibration, floorValues);
  CHECK(!calibrationUsable(calibration, 400));   // Only the floor was seen: span is zero.
  updateCalibration(calibration, lineValues);
  CHECK(calibrationUsable(calibration, 400));
  CHECK(calibration.minimum[0] == 300 && calibration.maximum[0] == 3000);

  // Normalising clamps at both ends and is linear between them.
  CHECK(normalise(300, 300, 3000) == 0);
  CHECK(normalise(3000, 300, 3000) == 1000);
  CHECK(normalise(1650, 300, 3000) == 500);
  CHECK(normalise(100, 300, 3000) == 0);
  CHECK(normalise(4000, 300, 3000) == 1000);
  CHECK(normalise(500, 800, 800) == 0);          // No span: never divide by zero.

  // Position: centre, both ends, and between two sensors.
  const uint16_t centre[SENSOR_COUNT] = {0, 0, 1000, 0, 0};
  const uint16_t farLeft[SENSOR_COUNT] = {1000, 0, 0, 0, 0};
  const uint16_t farRight[SENSOR_COUNT] = {0, 0, 0, 0, 1000};
  const uint16_t between[SENSOR_COUNT] = {0, 0, 500, 500, 0};
  const uint16_t nothing[SENSOR_COUNT] = {20, 10, 0, 30, 15};
  CHECK(locateLine(centre, 0, 300).onLine && locateLine(centre, 0, 300).position == 0);
  CHECK(locateLine(farLeft, 0, 300).position == -2000);
  CHECK(locateLine(farRight, 0, 300).position == 2000);
  CHECK(locateLine(between, 0, 300).position == 500);

  // A lost line saturates towards the side where it was seen last.
  CHECK(!locateLine(nothing, -700, 300).onLine && locateLine(nothing, -700, 300).position == -2000);
  CHECK(!locateLine(nothing, 900, 300).onLine && locateLine(nothing, 900, 300).position == 2000);

  // Steering: centred line drives straight, a line to the right speeds up the left wheel.
  PdState state{0};
  MotorCommand command = steer(0, state, 0.08f, 0.6f, 130, 220);
  CHECK(command.left == 130 && command.right == 130);
  state.previousError = 500;
  command = steer(500, state, 0.08f, 0.6f, 130, 220);           // No change in error: P term only.
  CHECK(command.left == 170 && command.right == 90);
  state.previousError = 0;
  command = steer(2000, state, 0.08f, 0.6f, 130, 220);          // Large step: outputs are clamped.
  CHECK(command.left == 220 && command.right == 0);
  CHECK(state.previousError == 2000);

  if (failures == 0) std::printf("test_line_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
