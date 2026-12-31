// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - Academic Edition: a computer experiment with synthetic traces.
//
// The decision headers of the robot touch no pin, so this program compiles them unchanged and feeds them signals
// that were written, not measured: a base at rest, one knock, lasting shaking, a lean, a rotation, the robot's own
// noise; a person at a distance, a missing echo, a person too far away. For each trace it prints what the firmware
// decided and after how long.
//
// EVERY NUMBER THIS PROGRAM PRINTS IS THE ANSWER OF THE CODE TO AN INVENTED SIGNAL. None is a measurement. In a
// thesis these lines belong in the chapter on verification of the implementation, never in the results of an
// experiment. Record real traces from your robot, put them in place of the synthetic ones, and report both.
//
//   R=../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware
//   g++ -std=c++17 -Wall -Wextra -Werror -I$R/include test/experiment_traces.cpp -o experiment_traces && ./experiment_traces
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <string>

#include "motion_classifier.h"
#include "presence_logic.h"

using namespace bashir;

static int traces = 0, asExpected = 0;
static void row(const char *id, const char *signal, const std::string &expected, const std::string &decided, long afterMs) {
  ++traces;
  const bool ok = expected == decided;
  asExpected += ok;
  if (afterMs >= 0) std::printf("%-4s | %-52s | %-22s | %-22s | %6ld ms | %s\n", id, signal, expected.c_str(), decided.c_str(), afterMs, ok ? "as expected" : "DIFFERENT");
  else std::printf("%-4s | %-52s | %-22s | %-22s | %9s | %s\n", id, signal, expected.c_str(), decided.c_str(), "-", ok ? "as expected" : "DIFFERENT");
}

// ------------------------------------------------------------------------------------------- the base (MPU-6050)
// One synthetic run at 100 samples per second. `shape` writes each sample; `self` says when the robot itself is active.
struct BaseRun {
  MotionClassifier classifier;
  uint32_t t = 0, origin = 0;           // origin: when the signal under test began, after the calibration
  std::string events;
  long firstEventMs = -1;
  bool anySelf = false;
  void run(uint32_t ms, const std::function<void(uint32_t, ImuSample &)> &shape, bool self = false) {
    for (uint32_t k = 0; k < ms; k += 10, t += 10) {
      ImuSample s = {t, true, 0.0f, 0.0f, 1.0f, 0.4f, -0.2f, 0.1f};      // gravity on z, a small constant gyro offset
      s.az += 0.002f * std::sin(t * 0.07f);                               // sensor noise of a quiet table (invented)
      shape(k, s);
      classifier.setSelfMotion(self, t);
      const MotionState &state = classifier.update(s);
      if (state.eventNew) {
        if (!events.empty()) events += "+";
        events += motionName(state.event);
        if (state.selfInduced) { events += "(own)"; anySelf = true; }
        if (firstEventMs < 0) firstEventMs = static_cast<long>(t - origin);
      }
    }
  }
  bool calibrate() { classifier.beginCalibration(); run(2100, [](uint32_t, ImuSample &) {}); events.clear(); firstEventMs = -1; origin = t; return classifier.calibrationResult() == 1; }
};
static void lean(ImuSample &s, float degrees) { const float r = degrees * 0.0174533f; s.ax = std::sin(r); s.az = std::cos(r); }
static void shake(uint32_t k, ImuSample &s, float g) { s.ax += g * std::sin(k * 0.19f); s.ay += 0.8f * g * std::cos(k * 0.23f); }

static void base_traces() {
  std::printf("\nBase motion (motion_classifier.h), synthetic samples at 100 Hz after a calibration at rest\n");
  std::printf("%-4s | %-52s | %-22s | %-22s | %9s | %s\n", "ID", "Synthetic signal", "Expected events", "Events decided", "First", "");
  { BaseRun b; b.calibrate(); b.run(10000, [](uint32_t, ImuSample &) {});
    row("B1", "rest for 10 s", "", b.events, b.firstEventMs); }
  { BaseRun b; b.calibrate(); b.run(60, [](uint32_t, ImuSample &s) { s.ax += 0.45f; }); b.run(4000, [](uint32_t, ImuSample &) {});
    row("B2", "one knock: 0.45 g for 60 ms, then rest", "knock", b.events, b.firstEventMs); }
  { BaseRun b; b.calibrate(); b.run(4000, [](uint32_t k, ImuSample &s) { shake(k, s, 0.12f); });
    row("B3", "oscillation of 0.12 g for 4 s", "shaking", b.events, b.firstEventMs); }
  { BaseRun b; b.calibrate(); b.run(3000, [](uint32_t, ImuSample &s) { lean(s, 12.0f); });
    row("B4", "lean of 12 degrees held for 3 s", "tilt", b.events, b.firstEventMs); }
  { BaseRun b; b.calibrate(); b.run(3000, [](uint32_t, ImuSample &s) { lean(s, 6.0f); });
    row("B5", "lean of 6 degrees held for 3 s (under the limit)", "", b.events, b.firstEventMs); }
  // A base that is tipped passes 8 degrees before it passes 25, and the estimate of the lean follows with a delay:
  // the firmware reports tilt first and severe tilt a little later. The robot then says the second sentence too.
  { BaseRun b; b.calibrate(); b.run(1000, [](uint32_t k, ImuSample &s) { lean(s, 30.0f * k / 1000.0f); }); b.run(2000, [](uint32_t, ImuSample &s) { lean(s, 30.0f); });
    row("B6", "tipped to 30 degrees within 1 s, held for 2 s", "tilt+severe-tilt", b.events, b.firstEventMs); }
  { BaseRun b; b.calibrate(); b.run(1000, [](uint32_t, ImuSample &s) { s.gz += 90.0f; });
    row("B7", "turned at 90 degrees per second for 1 s", "rotation", b.events, b.firstEventMs); }
  { BaseRun b; b.calibrate(); b.run(900, [](uint32_t k, ImuSample &s) { shake(k, s, 0.06f); }, true); b.run(3000, [](uint32_t, ImuSample &) {});
    row("B8", "0.06 g for 0.9 s while the head turns, then rest", "", b.events, b.firstEventMs); }
  { BaseRun b; b.calibrate(); b.run(6000, [](uint32_t k, ImuSample &s) { shake(k, s, 0.12f); }, true);
    row("B9", "0.12 g for 6 s while the robot itself is active", "shaking(own)", b.events, b.firstEventMs); }
  { BaseRun b; b.classifier.beginCalibration(); b.run(2100, [](uint32_t, ImuSample &s) { lean(s, 30.0f); });
    row("B10", "calibration asked while leaning 30 degrees", "refused", b.classifier.state().calibrated ? "accepted" : "refused", -1); }
}

// --------------------------------------------------------------------------------- range and presence (HC-SR04)
struct RangeRun {
  RangeFilter filter;
  SceneModel scene;
  PresenceTracker presence;
  uint32_t t = 0;
  int arrivals = 0;
  long firstArrivalMs = -1;
  RangeReading last = {false, 0.0f};
  // One burst every 80 ms, as in the firmware. `echoUs` gives the echo time of each burst; 0 means no echo.
  void run(uint32_t ms, const std::function<uint32_t(uint32_t)> &echoUs) {
    const uint32_t start = t;
    for (uint32_t k = 0; k < ms; k += 80, t += 80) {
      last = filter.push(rangeFromEcho(echoUs(k)));
      const PresenceState state = presence.update(t, 1, last, scene);
      if (state.arrived) { ++arrivals; if (firstArrivalMs < 0) firstArrivalMs = static_cast<long>(t - start); }
    }
  }
};
static uint32_t echoOf(float cm) { return static_cast<uint32_t>(cm * 2.0f / kSoundCmPerUs); }

static void range_traces() {
  std::printf("\nRange and presence (presence_logic.h), one synthetic burst every 80 ms, empty scene learned at 180 cm\n");
  std::printf("%-4s | %-52s | %-22s | %-22s | %9s | %s\n", "ID", "Synthetic signal", "Expected", "Decided", "After", "");
  auto fresh = [](bool learned = true) { RangeRun r; if (learned) r.scene.learnEmpty(1, {true, 180.0f}); return r; };
  { RangeRun r = fresh(); r.run(2000, [](uint32_t) { return echoOf(84.0f); });
    row("R1", "a person at 84 cm for 2 s", "1 arrival", std::to_string(r.arrivals) + " arrival", r.firstArrivalMs); }
  { RangeRun r = fresh(); r.run(2000, [](uint32_t) { return 0u; });
    row("R2", "no echo at all for 2 s", "0 arrival, unknown", std::to_string(r.arrivals) + " arrival, " + (r.last.known ? "known" : "unknown"), r.firstArrivalMs); }
  { RangeRun r = fresh(); r.run(2000, [](uint32_t) { return echoOf(150.0f); });
    row("R3", "a person at 150 cm (beyond the 120 cm range)", "0 arrival", std::to_string(r.arrivals) + " arrival", r.firstArrivalMs); }
  { RangeRun r = fresh(); r.run(2000, [](uint32_t) { return echoOf(170.0f); });
    row("R4", "something at 170 cm (less than 20 cm before the scene)", "0 arrival", std::to_string(r.arrivals) + " arrival", r.firstArrivalMs); }
  { RangeRun r = fresh(); r.run(400, [](uint32_t) { return echoOf(84.0f); }); r.run(2000, [](uint32_t) { return echoOf(180.0f); });
    row("R5", "84 cm for 0.4 s only, then the empty scene", "0 arrival", std::to_string(r.arrivals) + " arrival", r.firstArrivalMs); }
  { RangeRun r = fresh(false); r.run(2000, [](uint32_t) { return echoOf(60.0f); });
    row("R6", "a person at 60 cm, empty scene never learned", "0 arrival", std::to_string(r.arrivals) + " arrival", r.firstArrivalMs); }
  { RangeRun r = fresh(); r.run(2000, [](uint32_t k) { return (k / 80) % 5 == 2 ? echoOf(31.0f) : echoOf(100.0f); });
    char cm[24]; std::snprintf(cm, sizeof(cm), "%.0f cm", r.last.known ? r.last.cm : -1.0f);
    row("R7", "100 cm with every fifth burst reading 31 cm", "100 cm", cm, -1); }
}

int main() {
  std::printf("Al-Bashir - computer experiment with SYNTHETIC traces. Nothing below is a measurement.\n");
  base_traces();
  range_traces();
  std::printf("\n%d synthetic traces, %d decided as expected.\n", traces, asExpected);
  return traces == asExpected ? EXIT_SUCCESS : EXIT_FAILURE;
}
