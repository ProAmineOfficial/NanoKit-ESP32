// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/twin_logic.h. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_twin_logic.cpp -o test_twin_logic && ./test_twin_logic
#include <cmath>
#include <cstdio>
#include <cstdlib>

#include "twin_logic.h"

using namespace twin;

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
  const Envelope envelope = {{0.0f, 0.0f, -20.0f}, {200.0f, 150.0f, 40.0f}, 3000.0f, 2400.0f, 400.0f};
  static Job job;
  Modal modal;

  // Accepted lines build segments; modal feed, G0/G1 and relative mode are followed.
  CHECK(addLine("G21 G90 ; setup", 1, modal, envelope, job) == Error::None && job.count == 0);
  CHECK(addLine("G0 X10 Y10 Z5", 2, modal, envelope, job) == Error::None && job.count == 1);
  CHECK(job.segments[0].rapid && job.segments[0].feed == 2400.0f && job.segments[0].line == 2);
  CHECK(addLine("G1 Z-2 F300 (plunge)", 3, modal, envelope, job) == Error::None && job.count == 2);
  CHECK(!job.segments[1].rapid && job.segments[1].feed == 300.0f && job.segments[1].target.z == -2.0f);
  CHECK(addLine("X110", 4, modal, envelope, job) == Error::None && job.segments[2].target.x == 110.0f);
  CHECK(addLine("G91", 5, modal, envelope, job) == Error::None);
  CHECK(addLine("G1 Y40", 6, modal, envelope, job) == Error::None && job.segments[3].target.y == 50.0f);
  CHECK(addLine("G90", 7, modal, envelope, job) == Error::None);

  // Refused lines leave the job and the position unchanged.
  const size_t before = job.count;
  CHECK(addLine("G1 X250", 8, modal, envelope, job) == Error::OutOfEnvelope);
  CHECK(addLine("G1 Z-25", 9, modal, envelope, job) == Error::OutOfEnvelope);
  CHECK(addLine("G2 X10 Y10 I5", 10, modal, envelope, job) == Error::Unsupported);
  CHECK(addLine("M3 S1000", 11, modal, envelope, job) == Error::Unsupported);
  CHECK(addLine("G1 X", 12, modal, envelope, job) == Error::BadNumber);
  CHECK(addLine("G1 X5 F0", 13, modal, envelope, job) == Error::FeedOutOfRange);
  CHECK(addLine("G1 X5 F9000", 14, modal, envelope, job) == Error::FeedOutOfRange);
  CHECK(job.count == before && modal.position.x == 110.0f && modal.position.y == 50.0f);

  // After M30 nothing more is added.
  CHECK(addLine("M30", 15, modal, envelope, job) == Error::None && job.ended);
  CHECK(addLine("G1 X0 Y0", 16, modal, envelope, job) == Error::None && job.count == before);

  // A job cannot grow past its limit.
  static Job big;
  Modal bigModal;
  Error last = Error::None;
  for (size_t i = 0; i <= MAXIMUM_SEGMENTS; ++i) last = addLine(i % 2 ? "G1 X10" : "G1 X20", 1, bigModal, envelope, big);
  CHECK(last == Error::TooManySegments && big.count == MAXIMUM_SEGMENTS);

  // Trapezoid: 100 mm at 600 mm/min (10 mm/s) with 400 mm/s^2. Ramps 0.025 s and 0.125 mm each.
  Profile profile = makeProfile(100.0f, 600.0f, 400.0f);
  CHECK(near(profile.peak, 10.0, 1e-4) && near(profile.accelTime, 0.025, 1e-5));
  CHECK(near(profile.cruiseTime, 9.975, 1e-3) && near(profile.total, 10.025, 1e-3));
  CHECK(near(travelled(profile, 0.025f, 400.0f), 0.125, 1e-4));
  CHECK(near(travelled(profile, 5.0125f, 400.0f), 50.0, 1e-2));       // Half the time is half the way.
  CHECK(near(travelled(profile, 10.0f, 400.0f), 99.875, 1e-2));
  CHECK(travelled(profile, 99.0f, 400.0f) == 100.0f && travelled(profile, -1.0f, 400.0f) == 0.0f);

  // Triangle: 0.1 mm is too short to reach 10 mm/s; peak = sqrt(400 * 0.1) = 6.32 mm/s.
  profile = makeProfile(0.1f, 600.0f, 400.0f);
  CHECK(near(profile.peak, std::sqrt(40.0), 1e-3) && profile.cruiseTime == 0.0f);
  CHECK(near(travelled(profile, profile.total / 2.0f, 400.0f), 0.05, 1e-4));

  // Simulator: follows the job, ends exactly on the last target, and its duration equals the planned one.
  static Job square;
  Modal squareModal;
  const char* lines[] = {"G1 X100 F1200", "G1 Y100", "G1 X0", "G1 Y0"};
  for (const char* text : lines) addLine(text, 1, squareModal, envelope, square);
  const Point origin = {0.0f, 0.0f, 0.0f};
  const float planned = jobSeconds(square, origin, 400.0f);
  CHECK(near(planned, 4.0 * (100.0 / 20.0 + 20.0 / 400.0), 1e-2));     // Per side: 5 s cruise equivalent + 0.05 s of ramps.
  Simulator simulator;
  start(simulator, square, origin, 400.0f);
  float clock = 0.0f;
  float largestStep = 0.0f;
  Point previous = simulator.position;
  while (!simulator.finished && clock < 100.0f) {
    advance(simulator, square, 0.02f, 400.0f);
    clock += 0.02f;
    const float step = distance(previous, simulator.position);
    if (step > largestStep) largestStep = step;
    previous = simulator.position;
    CHECK(inside(simulator.position, envelope));
  }
  CHECK(simulator.finished && near(clock, planned, 0.03));
  CHECK(near(simulator.position.x, 0.0, 1e-3) && near(simulator.position.y, 0.0, 1e-3));
  CHECK(largestStep <= 20.0f * 0.02f + 1e-3f);                         // Never faster than the feed.

  if (failures == 0) std::printf("test_twin_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
