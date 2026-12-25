// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/avoid_logic.h. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_avoid_logic.cpp -o test_avoid_logic && ./test_avoid_logic
#include <cmath>
#include <cstdio>
#include <cstdlib>

#include "avoid_logic.h"

using namespace avoid;

static int failures = 0;

#define CHECK(condition)                                                      \
  do {                                                                        \
    if (!(condition)) {                                                       \
      std::printf("FAIL line %d: %s\n", __LINE__, #condition);                \
      ++failures;                                                             \
    }                                                                         \
  } while (0)

int main() {
  // 1166 microseconds there and back is about 20 cm.
  CHECK(std::fabs(echoToCm(1166) - 20.0f) < 0.05f);
  CHECK(echoToCm(0) == NO_ECHO);

  CHECK(median3(10, 30, 20) == 20);
  CHECK(median3(400, 22, 21) == 22);            // One wild reading does not win.
  CHECK(median3(5, 5, 9) == 5);

  // The watch counts silent pings and remembers that the sensor worked once.
  EchoWatch watch;
  CHECK(!watch.seenValid);
  watch.update(NO_ECHO);
  watch.update(NO_ECHO);
  CHECK(watch.missing == 2 && !watch.seenValid);
  watch.update(80.0f);
  CHECK(watch.missing == 0 && watch.seenValid);

  // Stop for a close obstacle, keep going in open space, stop after a long silence.
  CHECK(mustStop(18.0f, watch, 25.0f, 8));
  CHECK(!mustStop(60.0f, watch, 25.0f, 8));
  CHECK(!mustStop(NO_ECHO, watch, 25.0f, 8));
  for (int i = 0; i < 8; ++i) watch.update(NO_ECHO);
  CHECK(mustStop(NO_ECHO, watch, 25.0f, 8));

  // Turn to the clearer side; a silent side counts as open; two close sides mean blocked.
  CHECK(chooseTurn(80, 40, 35) == Turn::Left);
  CHECK(chooseTurn(30, 90, 35) == Turn::Right);
  CHECK(chooseTurn(NO_ECHO, 90, 35) == Turn::Left);
  CHECK(chooseTurn(20, 30, 35) == Turn::Blocked);

  // 16-bit duty at 50 Hz: 0.5 ms, 1.45 ms and 2.4 ms pulses.
  CHECK(servoDuty(0, 16, 500, 2400) == 1638);
  CHECK(servoDuty(90, 16, 500, 2400) == 4751);
  CHECK(servoDuty(180, 16, 500, 2400) == 7864);
  CHECK(servoDuty(250, 16, 500, 2400) == 7864);  // Angles are clamped.

  if (failures == 0) std::printf("test_avoid_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
