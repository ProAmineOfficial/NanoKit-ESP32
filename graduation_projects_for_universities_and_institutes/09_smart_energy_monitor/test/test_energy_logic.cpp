// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/energy_logic.h. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_energy_logic.cpp -o test_energy_logic && ./test_energy_logic
#include <cmath>
#include <cstdio>
#include <cstdlib>

#include "energy_logic.h"

using namespace energy;

static int failures = 0;

#define CHECK(condition)                                                      \
  do {                                                                        \
    if (!(condition)) {                                                       \
      std::printf("FAIL line %d: %s\n", __LINE__, #condition);                \
      ++failures;                                                             \
    }                                                                         \
  } while (0)

static bool near(double a, double b, double tolerance) { return std::fabs(a - b) <= tolerance; }

int main() {
  // Register formats: 12.000 V is 3000 steps of 4 mV shifted left by 3; 1 A through 0.1 ohm is 100 mV = 10000 steps.
  CHECK(near(busVolts(static_cast<uint16_t>(3000 << 3)), 12.0, 1e-4));
  CHECK(!busOverflow(static_cast<uint16_t>(3000 << 3)) && busOverflow(static_cast<uint16_t>((3000 << 3) | 1)));
  CHECK(near(shuntMilliVolts(10000), 100.0, 1e-4) && near(shuntMilliVolts(-2500), -25.0, 1e-4));
  CHECK(near(currentAmps(100.0f, 0.1f), 1.0, 1e-5) && near(currentAmps(-25.0f, 0.1f), -0.25, 1e-5));
  CHECK(near(powerWatts({12.0f, 0.5f, true}), 6.0, 1e-5));

  // Constant 6 W for one hour, sampled every 100 ms: both rules give 6 Wh.
  Integrator steady;
  for (uint32_t t = 0; t <= 3600000; t += 100) integrate(steady, {12.0f, 0.5f, true}, t);
  CHECK(near(steady.trapezoidWh, 6.0, 1e-6) && near(steady.rectangleWh, 6.0, 1e-6));
  CHECK(steady.samples == 36001 && steady.dropped == 0);

  // A linear ramp from 0 to 10 W in one hour holds 5 Wh. With coarse sampling the trapezoid rule is exact,
  // the rectangle rule overestimates by half a step.
  Integrator ramp;
  for (uint32_t minute = 0; minute <= 60; minute += 6) {
    const float watts = 10.0f * minute / 60.0f;
    integrate(ramp, {10.0f, watts / 10.0f, true}, minute * 60000U);
  }
  CHECK(near(ramp.trapezoidWh, 5.0, 1e-5));
  CHECK(near(ramp.rectangleWh, 5.5, 1e-5));

  // An invalid sample is counted and the time around it is not integrated.
  Integrator gap;
  integrate(gap, {10.0f, 1.0f, true}, 0);
  integrate(gap, {10.0f, 1.0f, true}, 360000);          // 0.1 h at 10 W = 1 Wh
  integrate(gap, {0.0f, 0.0f, false}, 720000);
  integrate(gap, {10.0f, 1.0f, true}, 1080000);         // First sample after the gap: nothing added yet.
  integrate(gap, {10.0f, 1.0f, true}, 1440000);         // Another 0.1 h = 1 Wh
  CHECK(near(gap.trapezoidWh, 2.0, 1e-6) && gap.dropped == 1 && gap.samples == 4);

  // Trip: needs three samples in a row above the limit, ignores invalid samples, and latches.
  Trip trip;
  watch(trip, {12.0f, 1.2f, true}, 1.0f, 3);
  watch(trip, {12.0f, 1.2f, true}, 1.0f, 3);
  watch(trip, {12.0f, 0.8f, true}, 1.0f, 3);            // One sample below: the count starts again.
  CHECK(!trip.tripped && trip.above == 0);
  watch(trip, {12.0f, 1.2f, true}, 1.0f, 3);
  watch(trip, {12.0f, 9.9f, false}, 1.0f, 3);           // Invalid: neither counts nor clears.
  watch(trip, {12.0f, 1.2f, true}, 1.0f, 3);
  CHECK(!trip.tripped);
  watch(trip, {12.0f, 1.2f, true}, 1.0f, 3);
  CHECK(trip.tripped);
  watch(trip, {12.0f, 0.0f, true}, 1.0f, 3);
  CHECK(trip.tripped);                                  // Stays tripped until it is reset on purpose.

  CHECK(limitValid(1.0f) && limitValid(0.05f) && limitValid(3.0f) && !limitValid(0.0f) && !limitValid(3.5f));

  if (failures == 0) std::printf("test_energy_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
