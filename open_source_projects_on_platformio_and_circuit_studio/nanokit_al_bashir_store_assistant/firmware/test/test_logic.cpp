// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - host tests of the decision logic, with synthetic traces. No board is needed:
//
//   g++ -std=c++17 -Wall -Wextra -I ../include test_logic.cpp -o /tmp/al_bashir_logic && /tmp/al_bashir_logic
//
// Every trace here is made up by the test. A pass says that the logic does what it promises with these numbers;
// it says nothing about a real sensor, a real servo or a real room.
#include <cmath>
#include <cstdio>
#include <string>
#include <cstdlib>
#include <functional>

#include "climate_logic.h"
#include "motion_classifier.h"
#include "motion_limiter.h"
#include "presence_logic.h"
#include "robot_logic.h"

using namespace bashir;

static int failures = 0, checks = 0;
#define CHECK(condition) do { ++checks; if (!(condition)) { ++failures; std::printf("  FAIL line %d: %s\n", __LINE__, #condition); } } while (0)
static void section(const char *name) { std::printf("%s\n", name); }

// ---------------------------------------------------------------------------------------------- range and presence
static void test_range() {
  section("range: a missing echo is unknown, never zero");
  CHECK(!rangeFromEcho(0).known);
  CHECK(!rangeFromEcho(60).known);                       // about 1 cm: the module's own ring-down
  CHECK(!rangeFromEcho(30000).known);                    // beyond the trusted range
  const RangeReading one = rangeFromEcho(1166);
  CHECK(one.known && std::fabs(one.cm - 20.0f) < 0.1f);
  RangeFilter filter;
  CHECK(!filter.push(rangeFromEcho(1166)).known);        // one sample is not enough
  CHECK(!filter.push(rangeFromEcho(0)).known);
  filter.push(rangeFromEcho(1170));
  const RangeReading three = filter.push(rangeFromEcho(1160));
  CHECK(three.known && std::fabs(three.cm - 20.0f) < 0.2f);
  filter.push(rangeFromEcho(9000));                      // one odd echo does not move the median
  CHECK(std::fabs(filter.push(rangeFromEcho(1166)).cm - 20.0f) < 0.3f);
  RangeFilter silent;
  for (int i = 0; i < 8; ++i) CHECK(!silent.push(rangeFromEcho(0)).known);   // only timeouts: still unknown
}

static void test_presence() {
  section("presence: a shelf is not a visitor; one stable approach, one departure");
  SceneModel scene;
  PresenceTracker tracker;
  // Not calibrated: nobody is greeted on a guess.
  CHECK(!tracker.update(0, 1, {true, 60.0f}, scene).present);
  scene.learnEmpty(0, {true, 95.0f});                    // a shelf on the left at 95 cm
  scene.learnEmpty(1, {false, 0.0f});                    // nothing within range at the centre
  scene.learnEmpty(2, {true, 250.0f});
  tracker.reset();
  uint32_t t = 1000;
  for (int i = 0; i < 40; ++i, t += 100) CHECK(!tracker.update(t, 0, {true, 94.0f}, scene).present);   // the shelf answers for 4 s
  for (int i = 0; i < 10; ++i, t += 100) CHECK(!tracker.update(t, 2, {true, 200.0f}, scene).present);  // far away on the right
  int arrivals = 0, departures = 0;
  for (int i = 0; i < 30; ++i, t += 100) {               // someone at 70 cm in front, with two missing echoes in between
    const RangeReading reading = (i == 7 || i == 8) ? RangeReading{false, 0.0f} : RangeReading{true, 70.0f};
    const PresenceState s = tracker.update(t, 1, reading, scene);
    arrivals += s.arrived;
    if (i < 5) CHECK(!s.present);                        // not before it lasted 700 ms
  }
  CHECK(arrivals == 1);
  CHECK(tracker.update(t, 1, {true, 70.0f}, scene).present);
  for (int i = 0; i < 20; ++i, t += 100) departures += tracker.update(t, 1, {false, 0.0f}, scene).departed;   // 2 s of unknown: still here
  CHECK(departures == 0);
  for (int i = 0; i < 40; ++i, t += 100) departures += tracker.update(t, 1, {true, 300.0f}, scene).departed;
  CHECK(departures == 1);
  CHECK(sectorOfAngle(30.0f) == 0 && sectorOfAngle(0.0f) == 1 && sectorOfAngle(-30.0f) == 2);
  // A wrong angle: a reading taken while the head looks left is never booked on the centre sector.
  tracker.reset();
  for (int i = 0; i < 20; ++i, t += 100) CHECK(!tracker.update(t, sectorOfAngle(28.0f), {true, 94.0f}, scene).present);
}

// ------------------------------------------------------------------------------------------------- head motion
static void test_limiter() {
  section("head: inside the travel, limited speed and acceleration, no motion while inhibited");
  PanLimiter pan;
  CHECK(pan.commanded() == 0.0f && !pan.moving());       // starts centred, no sweep
  pan.request(170.0f);
  CHECK(pan.target() == 45.0f);                          // clamped to the conservative limit
  float previous = 0.0f, fastest = 0.0f, previousSpeed = 0.0f, hardestAccel = 0.0f;
  for (int i = 0; i < 400; ++i) {
    const float now = pan.update(10);
    const float speed = (now - previous) / 0.01f;
    if (std::fabs(speed) > fastest) fastest = std::fabs(speed);
    if (std::fabs(speed - previousSpeed) / 0.01f > hardestAccel) hardestAccel = std::fabs(speed - previousSpeed) / 0.01f;
    CHECK(now >= -45.0f && now <= 45.0f);
    previous = now; previousSpeed = speed;
  }
  CHECK(std::fabs(pan.commanded() - 45.0f) < 0.01f && !pan.moving());
  CHECK(fastest <= 60.5f);
  std::printf("  head move 0 to 45 degrees: fastest %.1f deg/s, hardest change of speed %.0f deg/s2\n", fastest, hardestAccel);
  CHECK(hardestAccel <= 180.0f * 1.02f);
  pan.request(-45.0f);
  for (int i = 0; i < 30; ++i) pan.update(10);
  const float held = pan.commanded();
  pan.inhibit(true);
  for (int i = 0; i < 100; ++i) pan.update(10);
  CHECK(pan.commanded() == held);                        // inhibited: it stays where it is
  pan.request(40.0f);
  CHECK(pan.update(10) == held);
  pan.inhibit(false);
  PanLimits wide; wide.minDeg = -120.0f; wide.maxDeg = 120.0f;
  CHECK(!pan.setLimits(wide));                           // never beyond about 90 degrees either side
  PanLimits calibrated; calibrated.minDeg = -85.0f; calibrated.maxDeg = 85.0f;
  CHECK(pan.setLimits(calibrated));
  CHECK(PanLimiter::pulseUs(0.0f) == 1500 && PanLimiter::pulseUs(45.0f) == 1950 && PanLimiter::pulseUs(500.0f) == 2400);
  pan.request(NAN);
  CHECK(!std::isnan(pan.target()));
  for (int i = 0; i < 5; ++i) pan.update(5000);          // a long pause between updates is not a jump
  CHECK(std::fabs(pan.commanded() - held) < 40.0f);
}

// ------------------------------------------------------------------------------------------------------ climate
static void test_climate() {
  section("climate: warm must last; a silent sensor is a fault, not heat");
  ClimateMonitor monitor;
  CHECK(monitor.update(0, {false, 0, 0}) == ClimateStatus::Unknown);
  uint32_t t = 0;
  for (; t <= 20000; t += 2500) monitor.update(t, {true, 24.0f, 45.0f});
  CHECK(monitor.status() == ClimateStatus::Ok);
  CHECK(monitor.update(t += 2500, {true, 41.0f, 30.0f}) == ClimateStatus::Ok);        // one warm reading is not a warning
  for (int i = 0; i < 30; ++i) monitor.update(t += 2500, {true, 41.5f, 30.0f});
  CHECK(monitor.status() == ClimateStatus::Warm);
  CHECK(monitor.update(t += 2500, {true, 39.0f, 30.0f}) == ClimateStatus::Warm);      // inside the hysteresis band
  CHECK(monitor.update(t += 2500, {true, 37.5f, 30.0f}) == ClimateStatus::Ok);
  CHECK(monitor.update(t += 2500, {true, 150.0f, 30.0f}) == ClimateStatus::Ok);       // impossible value: ignored
  CHECK(std::fabs(monitor.lastValid().tempC - 37.5f) < 0.01f);
  for (int i = 0; i < 4; ++i) monitor.update(t += 2500, {false, 0, 0});
  CHECK(monitor.status() == ClimateStatus::Ok && monitor.ageMs(t) == 12500);          // the age of the last valid reading is known
  for (int i = 0; i < 3; ++i) monitor.update(t += 2500, {false, 0, 0});
  CHECK(monitor.status() == ClimateStatus::SensorFault);
  CHECK(!monitor.setWarmThreshold(90.0f) && monitor.setWarmThreshold(45.0f));
  ClimateMonitor dead;
  for (uint32_t s = 0; s <= 16000; s += 2000) dead.update(s, {false, 0, 0});          // a sensor that never answered
  CHECK(dead.status() == ClimateStatus::SensorFault && !dead.hasReading());
}

// --------------------------------------------------------------------------------------------------- the IMU
struct Trace {
  MotionClassifier classifier;
  uint32_t t = 0;
  int events[9] = {0, 0, 0, 0, 0, 0, 0, 0, 0};
  // Runs for `ms` at 100 Hz; `shape` fills each sample from the time inside the segment.
  void run(uint32_t ms, const std::function<void(uint32_t, ImuSample &)> &shape) {
    for (uint32_t k = 0; k < ms; k += 10, t += 10) {
      ImuSample s = {t, true, 0.0f, 0.0f, 1.0f, 0.4f, -0.2f, 0.1f};
      shape(k, s);
      const MotionState &state = classifier.update(s);
      if (state.eventNew) ++events[static_cast<int>(state.event)];
    }
  }
  void rest(uint32_t ms) { run(ms, [](uint32_t k, ImuSample &s) { s.az += 0.002f * std::sin(k * 0.7f); }); }
  int count(MotionClass cls) const { return events[static_cast<int>(cls)]; }
  MotionClass cls() const { return classifier.state().cls; }
  bool calibrate() { classifier.beginCalibration(); rest(2100); return classifier.calibrationResult() == 1; }
};
static void tilted(ImuSample &s, float degrees) { const float r = degrees * 0.0174533f; s.ax = std::sin(r); s.az = std::cos(r); }

static void test_motion() {
  section("IMU: calibration is refused while moving or tipped");
  { Trace moving; moving.classifier.beginCalibration();
    moving.run(2100, [](uint32_t k, ImuSample &s) { s.gx = 25.0f * std::sin(k * 0.05f); s.ax = 0.1f * std::sin(k * 0.3f); });
    CHECK(moving.classifier.calibrationResult() == 2 && !moving.classifier.state().calibrated); }
  { Trace tipped; tipped.classifier.beginCalibration();
    tipped.run(2100, [](uint32_t, ImuSample &s) { tilted(s, 30.0f); });
    CHECK(tipped.classifier.calibrationResult() == 3 && !tipped.classifier.state().calibrated); }     // a tipped pose is never learned as upright

  section("IMU: rest, a brief knock, sustained shaking and recovery");
  Trace a; CHECK(a.calibrate());
  a.rest(5000);
  CHECK(a.cls() == MotionClass::Rest && a.count(MotionClass::Knock) == 0 && a.count(MotionClass::Shaking) == 0);
  CHECK(std::fabs(a.classifier.state().rateDps) < 1.0f);                                              // the gyro bias was removed
  a.run(60, [](uint32_t, ImuSample &s) { s.ax += 0.45f; });                                           // a knock of 60 ms
  a.rest(4000);
  CHECK(a.count(MotionClass::Knock) == 1 && a.count(MotionClass::Shaking) == 0 && a.count(MotionClass::Recovery) == 0);
  CHECK(a.cls() == MotionClass::Rest);
  a.run(4000, [](uint32_t k, ImuSample &s) { s.ax += 0.12f * std::sin(k * 0.19f); s.ay += 0.10f * std::cos(k * 0.23f); });   // 4 s of oscillation
  CHECK(a.count(MotionClass::Shaking) == 1 && a.cls() == MotionClass::Shaking);
  CHECK(!a.classifier.state().panInhibit);
  a.rest(4000);
  CHECK(a.count(MotionClass::Recovery) == 1 && a.cls() == MotionClass::Rest);

  section("IMU: tilt, severe tilt with owner acknowledgement, rotation");
  Trace b; CHECK(b.calibrate());
  b.run(3000, [](uint32_t, ImuSample &s) { tilted(s, 12.0f); });
  CHECK(b.cls() == MotionClass::Tilt && b.count(MotionClass::Tilt) == 1);
  CHECK(b.classifier.state().panInhibit && std::fabs(b.classifier.state().tiltDeg - 12.0f) < 1.5f);
  b.rest(5000);
  CHECK(b.cls() == MotionClass::Rest && !b.classifier.state().panInhibit && b.count(MotionClass::Recovery) == 1);
  b.run(3000, [](uint32_t, ImuSample &s) { tilted(s, 40.0f); });
  CHECK(b.cls() == MotionClass::SevereTilt && b.classifier.state().needsOwnerAck);
  b.classifier.ownerAcknowledge();
  CHECK(b.classifier.state().needsOwnerAck);                                                          // not while it is still tipped
  b.rest(6000);
  CHECK(b.cls() == MotionClass::Rest && b.classifier.state().panInhibit);                             // upright again, but waiting for the owner
  b.classifier.ownerAcknowledge();
  CHECK(!b.classifier.state().panInhibit && !b.classifier.state().needsOwnerAck);
  b.run(1200, [](uint32_t, ImuSample &s) { s.gz = 140.0f; });                                          // the body is turned by hand
  CHECK(b.count(MotionClass::Rotation) == 1);
  b.rest(3000);
  CHECK(b.cls() == MotionClass::Rest);

  section("IMU: the robot's own noise is counted, not announced; sustained motion is still seen");
  Trace c; CHECK(c.calibrate());
  c.classifier.setSelfMotion(true, c.t);
  c.run(60, [](uint32_t, ImuSample &s) { s.ax += 0.45f; });                                           // the head starts moving: a bump
  c.run(1500, [](uint32_t k, ImuSample &s) { s.ax += 0.06f * std::sin(k * 0.2f); });                  // servo and speaker buzz for 1.5 s
  c.classifier.setSelfMotion(false, c.t);
  c.rest(3000);
  CHECK(c.count(MotionClass::Knock) == 0 && c.count(MotionClass::Shaking) == 0);
  CHECK(c.classifier.state().suppressedSelfEvents >= 1);
  c.classifier.setSelfMotion(true, c.t);
  c.run(6000, [&c](uint32_t k, ImuSample &s) { s.ax += 0.12f * std::sin(k * 0.19f); c.classifier.setSelfMotion(true, s.tMs); });   // it goes on far longer than a head move
  CHECK(c.count(MotionClass::Shaking) == 1 && c.classifier.state().selfInduced);
  c.classifier.setSelfMotion(false, c.t);
  c.rest(4000);
  c.classifier.setSelfMotion(true, c.t);
  c.run(2500, [&c](uint32_t, ImuSample &s) { tilted(s, 35.0f); c.classifier.setSelfMotion(true, s.tMs); });                        // a severe tilt is checked whatever the robot does
  CHECK(c.cls() == MotionClass::SevereTilt);

  section("IMU: missing samples mean unavailable, and invent no event");
  Trace d; CHECK(d.calibrate());
  d.rest(1000);
  const int before = d.count(MotionClass::Knock) + d.count(MotionClass::Shaking) + d.count(MotionClass::Tilt);
  for (uint32_t k = 0; k < 2000; k += 10, d.t += 10) d.classifier.update({d.t, false, 0, 0, 0, 0, 0, 0});
  CHECK(d.cls() == MotionClass::Unavailable && d.classifier.state().sampleAgeMs >= 1900);
  CHECK(d.count(MotionClass::Knock) + d.count(MotionClass::Shaking) + d.count(MotionClass::Tilt) == before);
  MotionClassifier absent;                                                                             // an IMU that never answered
  CHECK(absent.update({0, false, 0, 0, 0, 0, 0, 0}).cls == MotionClass::Unavailable);
  MotionClassifier fresh;
  CHECK(fresh.update({0, true, 0, 0, 1, 0, 0, 0}).cls == MotionClass::Uncalibrated);
  for (int cls = 0; cls <= 8; ++cls) {                                                                 // no class says earthquake
    const char *name = motionName(static_cast<MotionClass>(cls));
    for (const char *p = name; *p; ++p) CHECK(!(p[0] == 'q' && p[1] == 'u' && p[2] == 'a' && p[3] == 'k'));
  }
}

// ------------------------------------------------------------------------------------------- the state machine
struct Scene {
  Robot robot;
  RobotInputs in;
  int greetings = 0, welcomes = 0;
  Phrase lastPhrase = Phrase::None;
  const RobotOutputs &tick(uint32_t ms = 100) {
    in.nowMs += ms;
    const RobotOutputs &out = robot.step(in);
    if (out.phraseNew) { lastPhrase = out.phrase; if (out.phrase == Phrase::Welcome) ++welcomes; }
    in.presenceArrived = in.presenceDeparted = in.talkPressed = in.questionArrived = in.replyReady = in.playbackDone = false;
    return out;
  }
  const RobotOutputs &run(uint32_t ms) { const RobotOutputs *out = &robot.outputs(); for (uint32_t k = 0; k < ms; k += 100) out = &tick(); return *out; }
  void arrive(uint8_t sector = 1) { in.presenceArrived = true; in.present = true; in.presenceSector = sector; }
  void leave() { in.presenceDeparted = true; in.present = false; }
};

static void test_robot() {
  section("robot: boot, one greeting per approach, cooldown, departure required");
  Scene s;
  CHECK(s.tick().state == State::Boot);
  CHECK(s.run(2000).state == State::Idle);
  s.arrive(0);
  CHECK(s.tick().state == State::Approach);
  CHECK(s.robot.outputs().panTargetDeg == 30.0f);                       // it turns towards the sector
  s.run(1500);
  CHECK(s.robot.state() == State::Greet && s.welcomes == 1);
  s.in.playbackDone = true;
  CHECK(s.tick().state == State::Waiting && s.lastPhrase == Phrase::PressToTalk);
  s.run(10000);
  CHECK(s.welcomes == 1);                                               // still the same person: no second greeting
  s.leave(); s.tick();
  CHECK(s.robot.state() == State::Idle);
  s.run(5000);
  s.arrive(1); s.run(2000);
  CHECK(s.welcomes == 1 && s.robot.state() == State::Waiting);          // back within the quiet time: attended to, not greeted again
  s.leave(); s.run(70000);
  s.arrive(2); s.run(2000);
  CHECK(s.welcomes == 2 && s.robot.outputs().panTargetDeg == -30.0f);

  section("robot: talk, bounded listening, reply, and no scan while someone is attended to");
  s.in.gatewayOnline = true;
  s.in.talkPressed = true; s.in.talkHeld = true;
  CHECK(s.tick().state == State::Listening && s.robot.outputs().wantCapture);
  CHECK(!s.robot.outputs().scanning);
  s.run(9000);                                                          // the button is held far too long
  CHECK(s.robot.state() == State::Thinking && !s.robot.outputs().wantCapture);
  s.in.talkHeld = false;
  s.in.replyReady = true;
  CHECK(s.tick().state == State::Speaking && s.robot.outputs().expression == Expression::Talking);
  s.run(26000);
  CHECK(s.robot.state() == State::Waiting);                             // playback never reported its end: the time limit did
  s.in.talkPressed = true; s.in.talkHeld = true; s.tick(); s.in.talkHeld = false; s.tick();
  CHECK(s.robot.state() == State::Thinking);
  s.run(11000);
  CHECK(s.robot.state() == State::Speaking && s.lastPhrase == Phrase::Timeout);   // no reply in time: say so, offer staff

  section("robot: muted capture, network loss, after hours, fault");
  Scene m; m.run(2000);
  m.in.micMuted = true; m.in.talkPressed = true; m.in.talkHeld = true;
  CHECK(m.tick().state == State::Muted && !m.robot.outputs().wantCapture && m.lastPhrase == Phrase::MicMuted);
  CHECK(m.robot.outputs().light == Light::MicMuted && m.robot.outputs().expression == Expression::MicMuted);
  m.in.micMuted = false; m.in.talkPressed = true;
  CHECK(m.tick().state == State::Listening);
  m.in.micMuted = true;                                                 // muted in the middle of a capture
  CHECK(m.tick().state == State::Muted && !m.robot.outputs().wantCapture);
  m.in.micMuted = false; m.in.talkHeld = false; m.run(5000);
  m.in.gatewayOnline = false; m.in.talkPressed = true; m.in.talkHeld = true; m.tick(); m.in.talkHeld = false;
  CHECK(m.tick().state == State::Offline && m.lastPhrase == Phrase::Offline);         // no gateway: said plainly, local controls go on
  m.run(5000);
  CHECK(m.robot.state() == State::Waiting);
  m.in.gatewayOnline = true; m.in.talkPressed = true; m.in.talkHeld = true; m.tick(); m.in.talkHeld = false; m.tick();
  CHECK(m.robot.state() == State::Thinking);
  m.in.gatewayOnline = false;                                           // the network drops while waiting for a reply
  CHECK(m.tick().state == State::Offline);
  m.in.afterHours = true; m.arrive(1);
  CHECK(m.tick().state == State::AfterHours);
  m.run(5000);
  CHECK(m.welcomes == 0 && m.robot.outputs().expression == Expression::Sleepy);       // nobody is greeted after hours
  m.in.afterHours = false; m.in.present = false; m.in.fault = true;
  CHECK(m.tick().state == State::Fault && m.robot.outputs().light == Light::Fault);
  m.in.fault = false;
  CHECK(m.tick().state == State::Idle);

  section("robot: occasional scan, never while tilted; expressions are the robot's own state");
  Scene q; q.run(2000);
  int scans = 0; bool wasScanning = false;
  for (int i = 0; i < 900; ++i) { const bool now = q.tick().scanning; scans += (now && !wasScanning); wasScanning = now; }   // 90 s alone
  CHECK(scans >= 2 && scans <= 4);                                      // a look around now and then, not a continuous sweep
  q.in.panInhibited = true; q.in.tilted = true;
  scans = 0; wasScanning = false;
  for (int i = 0; i < 900; ++i) { const bool now = q.tick().scanning; scans += (now && !wasScanning); wasScanning = now; }
  CHECK(scans == 0 && q.robot.outputs().expression == Expression::Concerned);
  q.in.panInhibited = false; q.in.tilted = false; q.in.dizzy = true;
  CHECK(q.tick().expression == Expression::Dizzy);
  q.in.dizzy = false; q.in.warm = true;
  CHECK(q.tick().expression == Expression::Hot && q.robot.outputs().light == Light::Warm);
  q.in.micMuted = true;
  CHECK(q.tick().light == Light::MicMuted);                             // privacy wins over the warm indication
  Scene setup; setup.in.setupDone = false; setup.run(2500);
  CHECK(setup.robot.state() == State::OwnerSetup);
  setup.arrive(1); setup.run(3000);
  CHECK(setup.welcomes == 0);                                           // no public greeting before the owner finished the setup
  setup.in.setupDone = true; setup.in.present = false;
  CHECK(setup.tick().state == State::Idle);

  section("robot: a typed question shows thinking and the answer, and never opens the microphone");
  Scene w; w.in.gatewayOnline = true; w.run(2000);
  w.in.questionArrived = true;
  CHECK(w.tick().state == State::Thinking && !w.robot.outputs().wantCapture);
  CHECK(w.robot.outputs().expression == Expression::Thinking && w.robot.outputs().light == Light::Thinking);
  bool captured = false;
  for (int i = 0; i < 20; ++i) captured = captured || w.tick().wantCapture;
  CHECK(!captured);                                                     // two seconds of thinking: the microphone stayed off
  w.in.replyReady = true;
  CHECK(w.tick().state == State::Speaking);
  w.in.playbackDone = true;
  CHECK(w.tick().state == State::Waiting);
  w.in.gatewayOnline = false; w.in.questionArrived = true;
  CHECK(w.tick().state == State::Waiting);                              // a cue without a live gateway changes nothing
  w.in.gatewayOnline = true; w.in.afterHours = true; w.in.questionArrived = true;
  CHECK(w.tick().state == State::AfterHours);                           // closed is closed
  w.in.afterHours = false; w.in.micMuted = true; w.run(300); w.in.questionArrived = true;
  CHECK(w.tick().state == State::Thinking && w.robot.outputs().light == Light::MicMuted && !w.robot.outputs().wantCapture);   // typing works while muted, and the mute stays visible

  section("robot: it says how it stands, once per event, and never while it is busy with a person");
  Scene b; b.run(2000);
  int said = 0; Phrase heard = Phrase::None;
  auto listen = [&](uint32_t ms) { said = 0; for (uint32_t k = 0; k < ms; k += 100) { const RobotOutputs &o = b.tick(); if (o.phraseNew) { ++said; heard = o.phrase; } } };
  b.in.tilted = true; listen(3000);
  CHECK(said == 1 && heard == Phrase::TiltMild);                         // three seconds of leaning, one sentence
  b.in.tilted = false; listen(1000);
  CHECK(said == 1 && heard == Phrase::Recovered);
  listen(2000);
  CHECK(said == 0);                                                     // standing well is said once, not repeated
  b.in.dizzy = true; listen(1500);
  CHECK(said == 1 && heard == Phrase::Rotation);
  b.in.dizzy = false; listen(500);
  CHECK(said == 1 && heard == Phrase::Recovered);
  b.in.tilted = true; b.in.severeTilt = true; listen(1000);
  CHECK(said == 1 && heard == Phrase::PlaceStable);                      // tipped far: it asks for a level place
  b.in.tilted = false; b.in.severeTilt = false; listen(500);
  b.in.tilted = true; listen(600);
  CHECK(said == 1 && heard == Phrase::TiltMild);
  b.in.severeTilt = true; listen(600);
  CHECK(said == 1 && heard == Phrase::PlaceStable);                      // a lean that grows past the limit gets the request for a level place
  listen(2000);
  CHECK(said == 0);
  b.in.tilted = false; b.in.severeTilt = false; listen(500);
  CHECK(said == 1 && heard == Phrase::Recovered);
  b.in.talkPressed = true; b.in.talkHeld = true; b.tick();
  CHECK(b.robot.state() == State::Listening);
  b.in.tilted = true; listen(1000);
  CHECK(said == 0);                                                     // while it listens it does not talk about itself
  b.in.talkHeld = false; b.in.tilted = false; b.run(6000);
  Scene closed; closed.run(2000); closed.in.afterHours = true; closed.tick();
  closed.in.talkPressed = true;
  CHECK(closed.tick().phrase == Phrase::AfterHours && !closed.robot.outputs().wantCapture && closed.robot.state() == State::AfterHours);
  closed.in.tilted = true;
  bool spoke = false; for (int i = 0; i < 20; ++i) spoke = spoke || closed.tick().phraseNew;
  CHECK(!spoke);                                                        // closed: no sentence about the base either
  CHECK(std::string(phraseName(Phrase::TiltMild)) == "tilt-mild" && std::string(phraseName(Phrase::AfterHours)) == "after-hours");
}

int main() {
  test_range();
  test_presence();
  test_limiter();
  test_climate();
  test_motion();
  test_robot();
  std::printf("%d checks, %d failed\n", checks, failures);
  return failures ? EXIT_FAILURE : EXIT_SUCCESS;
}
