// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - how the one servo may move the head.
//
// Pure logic, no pin access. Whatever asks for an angle (the state machine, the dashboard, a reply of the gateway),
// the head only ever goes where this class lets it: inside the calibrated travel, no faster than the speed limit,
// with a limited acceleration, and not at all while motion is inhibited. It starts at the centre and never sweeps
// to find its ends. The angle is a commanded angle: a hobby servo reports nothing back.
#pragma once

#include <math.h>
#include <stdint.h>

namespace bashir {

struct PanLimits {
  float minDeg = -45.0f;           // conservative first limits; the owner widens them after calibration
  float maxDeg = 45.0f;
  float hardLimitDeg = 90.0f;      // never more than about 90 degrees either side of the centre
  float maxSpeedDps = 60.0f;
  float maxAccelDps2 = 180.0f;
};

class PanLimiter {
 public:
  explicit PanLimiter(PanLimits limits = PanLimits()) { setLimits(limits); }

  // Limits outside the hard travel, or the wrong way round, are refused and the old ones stay.
  bool setLimits(PanLimits limits) {
    if (!(limits.minDeg < limits.maxDeg) || limits.minDeg < -limits.hardLimitDeg || limits.maxDeg > limits.hardLimitDeg) return false;
    if (limits.hardLimitDeg > 90.0f || limits.maxSpeedDps <= 0.0f || limits.maxSpeedDps > 120.0f || limits.maxAccelDps2 <= 0.0f) return false;
    limits_ = limits;
    target_ = clamp(target_);
    return true;
  }
  const PanLimits &limits() const { return limits_; }

  void request(float targetDeg) { if (!isnan(targetDeg)) target_ = clamp(targetDeg); }
  // Motion disable: the manual switch, a severe tilt of the base, or a fault. The head stays where it is.
  void inhibit(bool on) { inhibited_ = on; if (on) { speed_ = 0.0f; target_ = commanded_; } }
  bool inhibited() const { return inhibited_; }
  bool moving() const { return fabsf(speed_) > 0.01f; }
  float commanded() const { return commanded_; }
  float target() const { return target_; }

  // Advances by dtMs and returns the angle to command now.
  float update(uint32_t dtMs) {
    if (inhibited_ || dtMs == 0) return commanded_;
    const float dt = static_cast<float>(dtMs > 100 ? 100 : dtMs) / 1000.0f;   // a long pause never becomes a jump
    const float error = target_ - commanded_;
    // The fastest speed from which the head can still stop at the target with the allowed deceleration.
    // It is taken for where the head will be after this step, so that braking begins one step early, not one late.
    const float ahead = fabsf(error) - fabsf(speed_) * dt;
    const float stopSpeed = ahead > 0.0f ? sqrtf(2.0f * limits_.maxAccelDps2 * ahead) : 0.0f;
    float wanted = error > 0.0f ? stopSpeed : -stopSpeed;
    if (wanted > limits_.maxSpeedDps) wanted = limits_.maxSpeedDps;
    if (wanted < -limits_.maxSpeedDps) wanted = -limits_.maxSpeedDps;
    const float maxChange = limits_.maxAccelDps2 * dt;
    if (wanted > speed_ + maxChange) wanted = speed_ + maxChange;
    if (wanted < speed_ - maxChange) wanted = speed_ - maxChange;
    speed_ = wanted;
    float next = commanded_ + speed_ * dt;
    // Arrived: the last step ends exactly on the target. By then the speed is what one step of deceleration removes.
    if ((error > 0.0f && next >= target_) || (error < 0.0f && next <= target_) || error == 0.0f) { next = target_; speed_ = 0.0f; }
    commanded_ = clamp(next);
    return commanded_;
  }

  // Servo pulse for a commanded angle: 1500 us at the centre, usPerDeg from the calibration of the real servo.
  static uint16_t pulseUs(float commandedDeg, float usPerDeg = 10.0f) {
    float us = 1500.0f + commandedDeg * usPerDeg;
    if (us < 600.0f) us = 600.0f;
    if (us > 2400.0f) us = 2400.0f;
    return static_cast<uint16_t>(us + 0.5f);
  }

 private:
  float clamp(float deg) const { return deg < limits_.minDeg ? limits_.minDeg : deg > limits_.maxDeg ? limits_.maxDeg : deg; }
  PanLimits limits_;
  float commanded_ = 0.0f;      // starts at the centre: no sweep at start-up
  float target_ = 0.0f;
  float speed_ = 0.0f;
  bool inhibited_ = false;
};

}  // namespace bashir
