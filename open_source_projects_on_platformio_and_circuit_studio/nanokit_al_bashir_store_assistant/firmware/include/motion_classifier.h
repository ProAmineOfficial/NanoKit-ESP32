// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - Local Vibration Monitoring: what the IMU on the fixed base can and cannot tell.
//
// Pure logic, no bus access: the firmware feeds it samples of the MPU-6050 on the rigid base, and the host tests
// feed it synthetic traces. It tells apart rest, a tilted base, a severe tilt, fast rotation of the body, a brief
// knock, sustained shaking and the return to rest, and it says "unavailable" when samples stop.
//
// What it does not do, by design: it has no class for an earthquake and no probability of one. A sensor on a table
// feels the table. It cannot say why the table moves, how high the robot is, or where north is, and one pan servo
// cannot level a tilted base, so the head is never driven to compensate. Thresholds are engineering hypotheses in
// g and degrees per second, to be set from traces recorded on the real robot.
#pragma once

#include <math.h>
#include <stdint.h>

namespace bashir {

struct ImuSample {
  uint32_t tMs;
  bool valid;                  // false: the bus read failed or the sample is stale
  float ax, ay, az;            // acceleration in g, in the base frame after the axis transform
  float gx, gy, gz;            // angular rate in degrees per second
};

enum class MotionClass : uint8_t { Unavailable, Uncalibrated, Rest, Knock, Shaking, Tilt, SevereTilt, Rotation, Recovery };

struct MotionConfig {
  float tiltEnterDeg = 8.0f, tiltExitDeg = 5.0f, severeTiltDeg = 25.0f;
  uint32_t tiltHoldMs = 800, severeHoldMs = 500, recoverHoldMs = 1500;
  float rotationDps = 60.0f;            uint32_t rotationHoldMs = 150;
  float vibrationEnterG = 0.035f;       // RMS of acceleration without gravity, over the window
  float vibrationExitG = 0.020f;
  float knockPeakG = 0.25f;
  uint32_t windowMs = 250, shakeHoldMs = 1500, quietMs = 1000, cooldownMs = 5000, selfSustainMs = 4000;
  uint32_t freshMs = 300;               // shaking needs new energy this recently; one knock only rings down
  uint32_t staleMs = 500;               // no valid sample for this long: unavailable
  float calibrationMaxTiltDeg = 12.0f;  // a tipped robot is never learned as upright
  float calibrationMaxRateDps = 3.0f, calibrationMaxSpreadG = 0.02f;
  uint16_t calibrationSamples = 200;    // about 2 s at 100 Hz
};

struct MotionState {
  MotionClass cls = MotionClass::Uncalibrated;
  MotionClass event = MotionClass::Rest;   // one-shot: the class that was just entered, or Rest when nothing new
  bool eventNew = false;
  bool selfInduced = false;                // the latest vibration fell together with the robot's own servo or speaker
  bool panInhibit = false;                 // tilted too far: the head does not pan
  bool needsOwnerAck = false;              // a severe tilt happened; the owner confirms before motion resumes
  bool calibrated = false;
  float rollDeg = 0, pitchDeg = 0, tiltDeg = 0, rateDps = 0, vibrationRmsG = 0, vibrationPeakG = 0;
  uint32_t sampleAgeMs = 0;
  uint32_t suppressedSelfEvents = 0;
};

class MotionClassifier {
 public:
  explicit MotionClassifier(MotionConfig config = MotionConfig()) : c_(config) {}

  // ---- calibration: the owner asks for it with the robot on a level, stable surface --------------------------
  void beginCalibration() { calibrating_ = true; calN_ = 0; for (float &v : sum_) v = 0; minA_ = 9; maxA_ = -9; maxRate_ = 0; }
  bool calibrating() const { return calibrating_; }
  // Result of the last calibration attempt: 0 none yet, 1 accepted, 2 refused because it moved, 3 refused because tilted.
  uint8_t calibrationResult() const { return calResult_; }

  // Tells the classifier that the robot itself is making noise (head moving or settling, speaker playing).
  void setSelfMotion(bool on, uint32_t nowMs) { if (on) selfUntilMs_ = nowMs + 400; selfNow_ = on; }
  void ownerAcknowledge() { if (state_.cls != MotionClass::SevereTilt) { state_.needsOwnerAck = false; refreshInhibit(); } }

  const MotionState &state() const { return state_; }

  const MotionState &update(const ImuSample &s) {
    state_.eventNew = false;
    state_.event = MotionClass::Rest;
    if (!s.valid) {
      if (haveSample_ && s.tMs - lastValidMs_ >= c_.staleMs) enter(MotionClass::Unavailable, s.tMs, false);
      else if (!haveSample_) state_.cls = MotionClass::Unavailable;
      state_.sampleAgeMs = haveSample_ ? s.tMs - lastValidMs_ : 0;
      return state_;
    }
    const uint32_t dtMs = haveSample_ ? s.tMs - lastValidMs_ : 10;
    haveSample_ = true;
    lastValidMs_ = s.tMs;
    state_.sampleAgeMs = 0;
    if (calibrating_) { calibrate(s); return state_; }
    if (!state_.calibrated) { state_.cls = MotionClass::Uncalibrated; return state_; }

    const float gx = s.gx - bias_[0], gy = s.gy - bias_[1], gz = s.gz - bias_[2];
    const float rate = sqrtf(gx * gx + gy * gy + gz * gz);
    const float magnitude = sqrtf(s.ax * s.ax + s.ay * s.ay + s.az * s.az);
    // Gravity estimate: follows the accelerometer quickly at rest and slowly while something shakes it.
    const float alpha = (fabsf(magnitude - 1.0f) < 0.06f && rate < 20.0f) ? 0.04f : 0.004f;
    g_[0] += alpha * (s.ax - g_[0]); g_[1] += alpha * (s.ay - g_[1]); g_[2] += alpha * (s.az - g_[2]);
    const float gNorm = sqrtf(g_[0] * g_[0] + g_[1] * g_[1] + g_[2] * g_[2]);
    float dot = gNorm > 0.01f ? (g_[0] * ref_[0] + g_[1] * ref_[1] + g_[2] * ref_[2]) / gNorm : 1.0f;
    if (dot > 1.0f) dot = 1.0f;
    if (dot < -1.0f) dot = -1.0f;
    state_.tiltDeg = acosf(dot) * 57.29578f;
    state_.rollDeg = atan2f(g_[1], g_[2]) * 57.29578f - refRoll_;
    state_.pitchDeg = atan2f(-g_[0], sqrtf(g_[1] * g_[1] + g_[2] * g_[2])) * 57.29578f - refPitch_;
    state_.rateDps = rate;

    // Vibration: acceleration without the gravity estimate, as RMS and peak over a sliding window.
    const float lx = s.ax - g_[0], ly = s.ay - g_[1], lz = s.az - g_[2];
    const float linear = sqrtf(lx * lx + ly * ly + lz * lz);
    const float keep = expf(-static_cast<float>(dtMs) / static_cast<float>(c_.windowMs));
    meanSquare_ = meanSquare_ * keep + linear * linear * (1.0f - keep);
    peak_ = peak_ * keep > linear ? peak_ * keep : linear;
    state_.vibrationRmsG = sqrtf(meanSquare_);
    state_.vibrationPeakG = peak_;
    const bool self = selfNow_ || s.tMs < selfUntilMs_;
    if (linear >= c_.vibrationEnterG) lastStrongMs_ = s.tMs ? s.tMs : 1;
    const bool fresh = lastStrongMs_ != 0 && s.tMs - lastStrongMs_ <= c_.freshMs;
    if (selfWas_ && !self) shakeSince_ = 0;             // what shook during the robot's own noise does not count afterwards
    selfWas_ = self;

    // ---- tilt first: it is checked whatever else happens, also during the robot's own noise --------------------
    hold(severeSince_, state_.tiltDeg >= c_.severeTiltDeg, s.tMs);
    hold(tiltSince_, state_.tiltDeg >= c_.tiltEnterDeg, s.tMs);
    hold(levelSince_, state_.tiltDeg < c_.tiltExitDeg, s.tMs);
    hold(rotationSince_, rate >= c_.rotationDps, s.tMs);
    hold(shakeSince_, state_.vibrationRmsG >= c_.vibrationEnterG && fresh, s.tMs);
    hold(quietSince_, state_.vibrationRmsG < c_.vibrationExitG && rate < c_.rotationDps * 0.5f, s.tMs);

    if (lasted(severeSince_, c_.severeHoldMs, s.tMs)) { state_.needsOwnerAck = true; enter(MotionClass::SevereTilt, s.tMs, false); }
    else if (lasted(rotationSince_, c_.rotationHoldMs, s.tMs) && !self) enter(MotionClass::Rotation, s.tMs, false);
    else if (lasted(tiltSince_, c_.tiltHoldMs, s.tMs) && state_.cls != MotionClass::Rotation) enter(MotionClass::Tilt, s.tMs, false);
    else if (lasted(shakeSince_, self ? c_.selfSustainMs : c_.shakeHoldMs, s.tMs)) enter(MotionClass::Shaking, s.tMs, self);
    else if (peak_ >= c_.knockPeakG && linear >= c_.knockPeakG && state_.cls == MotionClass::Rest) {
      if (self) { ++state_.suppressedSelfEvents; state_.selfInduced = true; }      // the robot's own bump: counted, not announced
      else if (s.tMs - lastKnockMs_ >= c_.cooldownMs || lastKnockMs_ == 0) { lastKnockMs_ = s.tMs; enter(MotionClass::Knock, s.tMs, false); }
    } else if (state_.cls == MotionClass::Knock) {
      if (lasted(quietSince_, c_.quietMs, s.tMs)) { state_.cls = MotionClass::Rest; state_.selfInduced = false; }   // a knock just passes: no "recovered" notice
    } else if (state_.cls != MotionClass::Rest && state_.cls != MotionClass::Recovery) {
      const bool level = lasted(levelSince_, c_.recoverHoldMs, s.tMs), quiet = lasted(quietSince_, c_.quietMs, s.tMs);
      const bool wasTilt = state_.cls == MotionClass::Tilt || state_.cls == MotionClass::SevereTilt;
      if ((wasTilt && level && quiet) || (!wasTilt && quiet && state_.tiltDeg < c_.tiltEnterDeg)) enter(MotionClass::Recovery, s.tMs, false);
    } else if (state_.cls == MotionClass::Recovery && s.tMs - enteredMs_ >= c_.quietMs) {
      state_.cls = MotionClass::Rest;
      state_.selfInduced = false;
    }
    refreshInhibit();
    return state_;
  }

 private:
  static void hold(uint32_t &since, bool condition, uint32_t nowMs) { if (!condition) since = 0; else if (since == 0) since = nowMs ? nowMs : 1; }
  static bool lasted(uint32_t since, uint32_t forMs, uint32_t nowMs) { return since != 0 && nowMs - since >= forMs; }
  void refreshInhibit() { state_.panInhibit = state_.cls == MotionClass::SevereTilt || state_.cls == MotionClass::Tilt || state_.needsOwnerAck; }
  void enter(MotionClass cls, uint32_t nowMs, bool self) {
    if (state_.cls == cls) return;
    state_.cls = cls;
    state_.selfInduced = self;
    state_.event = cls;
    state_.eventNew = true;
    enteredMs_ = nowMs;
    refreshInhibit();
  }
  void calibrate(const ImuSample &s) {
    const float magnitude = sqrtf(s.ax * s.ax + s.ay * s.ay + s.az * s.az);
    const float rate = sqrtf(s.gx * s.gx + s.gy * s.gy + s.gz * s.gz);
    sum_[0] += s.ax; sum_[1] += s.ay; sum_[2] += s.az; sum_[3] += s.gx; sum_[4] += s.gy; sum_[5] += s.gz;
    if (magnitude < minA_) minA_ = magnitude;
    if (magnitude > maxA_) maxA_ = magnitude;
    if (calN_ == 0) { first_[0] = s.gx; first_[1] = s.gy; first_[2] = s.gz; }
    const float drift = sqrtf((s.gx - first_[0]) * (s.gx - first_[0]) + (s.gy - first_[1]) * (s.gy - first_[1]) + (s.gz - first_[2]) * (s.gz - first_[2]));
    if (drift > maxRate_) maxRate_ = drift;
    (void)rate;
    if (++calN_ < c_.calibrationSamples) return;
    calibrating_ = false;
    const float n = static_cast<float>(calN_);
    const float ax = sum_[0] / n, ay = sum_[1] / n, az = sum_[2] / n;
    const float norm = sqrtf(ax * ax + ay * ay + az * az);
    if (maxA_ - minA_ > c_.calibrationMaxSpreadG || maxRate_ > c_.calibrationMaxRateDps || norm < 0.9f || norm > 1.1f) { calResult_ = 2; return; }   // it moved
    const float tilt = acosf(az / norm) * 57.29578f;         // against the base frame's own up axis
    if (tilt > c_.calibrationMaxTiltDeg) { calResult_ = 3; return; }                                                                               // it is tipped
    ref_[0] = ax / norm; ref_[1] = ay / norm; ref_[2] = az / norm;
    g_[0] = ax; g_[1] = ay; g_[2] = az;
    refRoll_ = atan2f(ay, az) * 57.29578f;
    refPitch_ = atan2f(-ax, sqrtf(ay * ay + az * az)) * 57.29578f;
    bias_[0] = sum_[3] / n; bias_[1] = sum_[4] / n; bias_[2] = sum_[5] / n;
    meanSquare_ = 0; peak_ = 0;
    severeSince_ = tiltSince_ = levelSince_ = rotationSince_ = shakeSince_ = quietSince_ = 0;
    state_ = MotionState();
    state_.calibrated = true;
    state_.cls = MotionClass::Rest;
    calResult_ = 1;
  }

  MotionConfig c_;
  MotionState state_;
  bool haveSample_ = false, calibrating_ = false, selfNow_ = false, selfWas_ = false;
  uint8_t calResult_ = 0;
  uint16_t calN_ = 0;
  uint32_t lastValidMs_ = 0, selfUntilMs_ = 0, enteredMs_ = 0, lastKnockMs_ = 0, lastStrongMs_ = 0;
  uint32_t severeSince_ = 0, tiltSince_ = 0, levelSince_ = 0, rotationSince_ = 0, shakeSince_ = 0, quietSince_ = 0;
  float sum_[6] = {0, 0, 0, 0, 0, 0}, first_[3] = {0, 0, 0}, minA_ = 9, maxA_ = -9, maxRate_ = 0;
  float bias_[3] = {0, 0, 0}, ref_[3] = {0, 0, 1}, g_[3] = {0, 0, 1}, refRoll_ = 0, refPitch_ = 0;
  float meanSquare_ = 0, peak_ = 0;
};

inline const char *motionName(MotionClass cls) {
  switch (cls) {
    case MotionClass::Unavailable: return "unavailable";
    case MotionClass::Uncalibrated: return "uncalibrated";
    case MotionClass::Rest: return "rest";
    case MotionClass::Knock: return "knock";
    case MotionClass::Shaking: return "shaking";
    case MotionClass::Tilt: return "tilt";
    case MotionClass::SevereTilt: return "severe-tilt";
    case MotionClass::Rotation: return "rotation";
    case MotionClass::Recovery: return "recovery";
  }
  return "unavailable";
}

}  // namespace bashir
