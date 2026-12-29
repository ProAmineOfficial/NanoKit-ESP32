// SPDX-License-Identifier: AGPL-3.0-only
#pragma once

#include <algorithm> // std::min and std::max provide portable limits without custom clamp code.

namespace nanokit { // © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir

class PidController { // PidController is a small reusable proportional-integral-derivative controller.
 public:
  PidController(float kp, float ki, float kd, float outputLimit) // Store fixed gains and one symmetric output limit for this control axis.
      : kp_(kp), ki_(ki), kd_(kd), outputLimit_(outputLimit) {}

  float update(float target, float measurement, float dtSeconds) { // Calculate one bounded PID output from the target, measurement, and elapsed time.
    if (dtSeconds <= 0.0f) return 0.0f; // A non-positive time step would make the derivative invalid, so return no correction.
    const float error = target - measurement; // Error is positive when the requested value is above the measured value.
    integral_ = std::max(-outputLimit_, std::min(outputLimit_, integral_ + error * dtSeconds)); // Clamp the integral term to reduce windup during a sustained large error.
    const float derivative = initialized_ ? (error - previousError_) / dtSeconds : 0.0f; // Skip the derivative on the first sample because no previous error exists yet.
    initialized_ = true; // Save the current sample so the next call can calculate a derivative.
    previousError_ = error;
    const float output = kp_ * error + ki_ * integral_ + kd_ * derivative; // Combine the three PID terms using the configured gains.
    return std::max(-outputLimit_, std::min(outputLimit_, output)); // Limit the final correction so one axis cannot demand an unsafe mixer value.
  }

  void reset() { // Reset all time-dependent state when control authority is removed.
    integral_ = 0.0f;
    previousError_ = 0.0f;
    initialized_ = false;
  }

 private:
  float kp_; // These constants define proportional, integral, derivative, and output strength.
  float ki_; // Execute this statement as part of the current subsystem operation.
  float kd_; // Execute this statement as part of the current subsystem operation.
  float outputLimit_; // Execute this statement as part of the current subsystem operation.
  float integral_ = 0.0f; // These values preserve state between consecutive control-loop updates.
  float previousError_ = 0.0f;
  bool initialized_ = false;
};

}  // namespace nanokit
