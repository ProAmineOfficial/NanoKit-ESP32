// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/sorter_logic.h. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_sorter_logic.cpp -o test_sorter_logic && ./test_sorter_logic
#include <cmath>
#include <cstdio>
#include <cstdlib>

#include "sorter_logic.h"

using namespace sorter;

static int failures = 0;

#define CHECK(condition)                                                      \
  do {                                                                        \
    if (!(condition)) {                                                       \
      std::printf("FAIL line %d: %s\n", __LINE__, #condition);                \
      ++failures;                                                             \
    }                                                                         \
  } while (0)

int main() {
  // Chromaticity removes brightness: the same colour at half the light gives the same shares.
  const Colour bright = chromaticity(600, 300, 100, 1000, 200);
  const Colour dim = chromaticity(300, 150, 50, 500, 200);
  CHECK(bright.valid && dim.valid);
  CHECK(std::fabs(bright.r - 0.6f) < 1e-5f && std::fabs(bright.g - 0.3f) < 1e-5f && std::fabs(bright.b - 0.1f) < 1e-5f);
  CHECK(std::fabs(bright.r - dim.r) < 1e-5f && std::fabs(bright.b - dim.b) < 1e-5f);
  CHECK(!chromaticity(30, 20, 10, 60, 200).valid);            // Too dark.
  CHECK(!chromaticity(0, 0, 0, 500, 200).valid);

  // Three learned references: red-ish, green-ish, blue-ish.
  Reference references[CLASS_COUNT];
  references[0] = {0.60f, 0.25f, 0.15f, true};
  references[1] = {0.25f, 0.55f, 0.20f, true};
  references[2] = {0.20f, 0.30f, 0.50f, true};
  CHECK(classify({0.59f, 0.26f, 0.15f, true}, references, 0.06f, 0.02f) == 1);
  CHECK(classify({0.26f, 0.54f, 0.20f, true}, references, 0.06f, 0.02f) == 2);
  CHECK(classify({0.21f, 0.31f, 0.48f, true}, references, 0.06f, 0.02f) == 3);
  CHECK(classify({0.34f, 0.33f, 0.33f, true}, references, 0.06f, 0.02f) == REJECT);   // Grey: too far from all.
  CHECK(classify({0.60f, 0.25f, 0.15f, false}, references, 0.06f, 0.02f) == REJECT);  // Invalid reading.

  // Two references that are nearly the same colour cannot be told apart, so the object is rejected.
  Reference twins[CLASS_COUNT];
  twins[0] = {0.50f, 0.30f, 0.20f, true};
  twins[1] = {0.51f, 0.30f, 0.19f, true};
  CHECK(classify({0.505f, 0.30f, 0.195f, true}, twins, 0.06f, 0.02f) == REJECT);

  // Nothing learned: everything is rejected.
  Reference empty[CLASS_COUNT];
  CHECK(classify({0.6f, 0.25f, 0.15f, true}, empty, 0.06f, 0.02f) == REJECT);

  // Travel time: 150 mm at 60 mm/s is 2.5 s, minus 0.3 s for the gate.
  CHECK(travelMs(150.0f, 60.0f, 300) == 2200);
  CHECK(travelMs(10.0f, 60.0f, 300) == 0);                    // Gate slower than the belt: act at once.
  CHECK(travelMs(150.0f, 0.0f, 300) == 0);

  // Queue: first in, first out, only when due, and it refuses to overflow.
  GateQueue queue;
  uint8_t classNumber = 99;
  CHECK(!pop(queue, 1000, classNumber));
  CHECK(push(queue, 2, 3200) && push(queue, 1, 4700));
  CHECK(!pop(queue, 3199, classNumber));
  CHECK(pop(queue, 3200, classNumber) && classNumber == 2);
  CHECK(!pop(queue, 4000, classNumber));
  CHECK(pop(queue, 5000, classNumber) && classNumber == 1 && queue.count == 0);
  for (uint8_t i = 0; i < QUEUE_SIZE; ++i) CHECK(push(queue, 1, 100U * i));
  CHECK(!push(queue, 1, 9999));
  clear(queue);
  CHECK(queue.count == 0 && push(queue, 3, 10));

  // Presence: one event per object, spacing check, and a jam when the beam stays blocked.
  PresenceWatch presence;
  CHECK(watch(presence, false, 0, 1500, 4000) == Event::None);
  CHECK(watch(presence, true, 1000, 1500, 4000) == Event::Arrived);
  CHECK(watch(presence, true, 1200, 1500, 4000) == Event::None);       // Same object, still passing.
  CHECK(watch(presence, false, 1400, 1500, 4000) == Event::None);
  CHECK(watch(presence, true, 2000, 1500, 4000) == Event::ArrivedTooClose);   // Only 1 s after the first.
  CHECK(watch(presence, false, 2300, 1500, 4000) == Event::None);
  CHECK(watch(presence, true, 6000, 1500, 4000) == Event::Arrived);
  CHECK(watch(presence, true, 9999, 1500, 4000) == Event::None);
  CHECK(watch(presence, true, 10000, 1500, 4000) == Event::Jam);

  if (failures == 0) std::printf("test_sorter_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
