// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of the flight logic of NanoKit Drone 4X: the PID controller, the Quad-X mixer with its
// ESC lock, and the safety state machine. The three files are the ones of the open-source project, compiled
// unchanged; test/host/Arduino.h stands in for the board. The test proves arithmetic and decisions only.
// It says nothing about sensors, motors, timing on the ESP32 or flight.
//
// Run from this project folder; the second line is one command:
//   R=../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/firmware
//   g++ -std=c++17 -Wall -Wextra -Werror -Itest/host -I$R/include test/test_flight_logic.cpp $R/src/core/safety_manager.cpp $R/src/control/motor_mixer.cpp -o test_flight_logic && ./test_flight_logic
#include <cmath>
#include <cstdio>
#include <cstring>

#include "config/board_config.h"
#include "config/feature_flags.h"
#include "control/motor_mixer.h"
#include "control/pid_controller.h"
#include "core/safety_manager.h"

namespace {

int failures = 0;

void check(bool condition, const char *what) {
  if (!condition) {
    ++failures;
    std::printf("FAILED: %s\n", what);
  }
}

bool near(float a, float b, float tolerance = 1e-3f) { return std::fabs(a - b) <= tolerance; }

// ---- PID controller ------------------------------------------------------------------------------------------
void testPid() {
  nanokit::PidController pid(4.2f, 0.04f, 0.45f, 180.0f);    // Reference roll and pitch gains of flight_controller.h.
  check(pid.update(10.0f, 0.0f, 0.0f) == 0.0f, "a time step of zero gives no correction");

  // First sample: error 10, integral 10 * 0.004 = 0.04, no derivative yet.
  check(near(pid.update(10.0f, 0.0f, 0.004f), 4.2f * 10.0f + 0.04f * 0.04f), "first sample uses P and I only");
  // Same error again: the derivative is zero and the integral has grown to 0.08.
  check(near(pid.update(10.0f, 0.0f, 0.004f), 42.0f + 0.04f * 0.08f), "second sample with unchanged error");
  // Error falls from 10 to 8 in 4 ms: derivative -500 per second, so the sum is below the limit of -180.
  check(near(pid.update(10.0f, 2.0f, 0.004f), -180.0f), "output is clamped to the negative limit");

  // Anti-windup: a large error held for a long time cannot push the integral past the output limit.
  nanokit::PidController wound(0.0f, 1.0f, 0.0f, 180.0f);
  float last = 0.0f;
  for (int i = 0; i < 50; ++i) last = wound.update(1000.0f, 0.0f, 1.0f);
  check(near(last, 180.0f), "integral term stops at the output limit");
  check(near(wound.update(-1000.0f, 0.0f, 0.1f), 80.0f), "integral leaves saturation at once when the error reverses");

  // reset() removes the stored integral and the previous error.
  pid.reset();
  check(near(pid.update(1.0f, 0.0f, 0.004f), 4.2f + 0.04f * 0.004f), "after reset the next sample is a first sample");
  check(pid.update(-5.0f, 0.0f, 0.004f) < 0.0f, "a negative error gives a negative correction");
}

// ---- Quad-X mixer and ESC lock ---------------------------------------------------------------------------------
void testMixer() {
  nanokit::MotorMixer mixer;
  using namespace nanokit::config;
  const uint16_t middle = static_cast<uint16_t>(ESC_IDLE_US + (ESC_MAXIMUM_US - ESC_IDLE_US) / 2);   // 1530 us

  nanokit::MotorOutput level = mixer.mix(500, 0.0f, 0.0f, 0.0f);
  check(level.m1Us == middle && level.m2Us == middle && level.m3Us == middle && level.m4Us == middle,
        "half throttle without corrections gives the middle of the armed range on all four motors");

  nanokit::MotorOutput roll = mixer.mix(500, 40.0f, 0.0f, 0.0f);
  check(roll.m1Us == middle + 40 && roll.m4Us == middle + 40 && roll.m2Us == middle - 40 && roll.m3Us == middle - 40,
        "roll correction raises the left motors M1 and M4 and lowers the right motors M2 and M3");
  nanokit::MotorOutput pitch = mixer.mix(500, 0.0f, 40.0f, 0.0f);
  check(pitch.m1Us == middle + 40 && pitch.m2Us == middle + 40 && pitch.m3Us == middle - 40 && pitch.m4Us == middle - 40,
        "pitch correction raises the front motors M1 and M2 and lowers the rear motors M3 and M4");
  nanokit::MotorOutput yaw = mixer.mix(500, 0.0f, 0.0f, 40.0f);
  check(yaw.m2Us == middle + 40 && yaw.m4Us == middle + 40 && yaw.m1Us == middle - 40 && yaw.m3Us == middle - 40,
        "yaw correction raises the clockwise motors M2 and M4 and lowers the counter-clockwise motors M1 and M3");

  nanokit::MotorOutput low = mixer.mix(0, -500.0f, -500.0f, -500.0f);
  check(low.m1Us >= ESC_IDLE_US && low.m2Us >= ESC_IDLE_US && low.m3Us >= ESC_IDLE_US && low.m4Us >= ESC_IDLE_US,
        "an armed output never falls below the idle pulse");
  nanokit::MotorOutput high = mixer.mix(5000, 500.0f, 500.0f, 500.0f);
  check(high.m1Us <= ESC_MAXIMUM_US && high.m2Us <= ESC_MAXIMUM_US && high.m3Us <= ESC_MAXIMUM_US && high.m4Us <= ESC_MAXIMUM_US,
        "an output never exceeds the maximum pulse, even with a throttle above 1000");

  // The pulse that reaches a channel. 1000 us at 50 Hz and 16 bits is 1000 * 50 * 65535 / 1000000 = 3276.
  const uint32_t stopDuty = (static_cast<uint32_t>(ESC_MINIMUM_US) * ESC_PWM_FREQUENCY_HZ * 65535UL) / 1000000UL;
  check(stopDuty == 3276, "the stop pulse of 1000 us is duty 3276");
  ledcLog().clear();
  mixer.write(high, false);
  bool allStop = ledcLog().size() == 4;
  for (const LedcWrite &write : ledcLog()) allStop = allStop && write.duty == stopDuty;
  check(allStop, "disarmed: all four channels receive the stop pulse");

  ledcLog().clear();
  mixer.write(high, true);
#if NANOKIT_ESC_ANALOG_PWM_CONFIRMED
  check(ledcLog().size() == 4 && ledcLog()[0].duty > stopDuty, "ESC confirmed and armed: the mixed pulses are written");
#else
  allStop = ledcLog().size() == 4;
  for (const LedcWrite &write : ledcLog()) allStop = allStop && write.duty == stopDuty;
  check(allStop, "ESC lock: even an armed request writes only the stop pulse while the ESC is unconfirmed");
#endif
}

// ---- Safety state machine --------------------------------------------------------------------------------------
nanokit::SafetyInputs readyInputs() {
  nanokit::SafetyInputs inputs;
  inputs.networkClientConnected = true;
  inputs.commandFresh = true;
  inputs.imuHealthy = true;
  inputs.imuCalibrated = true;
  inputs.attitudeValid = true;
  inputs.escProtocolConfirmed = true;
  return inputs;
}

void testSafety() {
  using nanokit::SafetyState;
  {
    nanokit::SafetyManager safety;
    nanokit::SafetyInputs inputs = readyInputs();
    inputs.imuHealthy = false;
    inputs.armRequested = true;
    check(safety.update(inputs) == SafetyState::Fault, "no healthy IMU: fault, arming impossible");
    inputs = readyInputs();
    inputs.imuCalibrated = false;
    check(safety.update(inputs) == SafetyState::CalibrationRequired, "IMU not calibrated: calibration required");
    inputs = readyInputs();
    inputs.escProtocolConfirmed = false;
    inputs.armRequested = true;
    check(safety.update(inputs) == SafetyState::Fault, "ESC protocol unconfirmed: fault, arming impossible");
  }
  {
    nanokit::SafetyManager safety;
    nanokit::SafetyInputs inputs = readyInputs();
    inputs.armRequested = true;                      // ARM is already held when the gates become valid.
    check(safety.update(inputs) == SafetyState::Disarmed, "ARM held from the start is not accepted");
    inputs.armRequested = false;
    check(safety.update(inputs) == SafetyState::Disarmed, "releasing ARM at zero throttle clears the inhibit");
    inputs.armRequested = true;
    inputs.throttle = 120;
    check(safety.update(inputs) == SafetyState::Disarmed, "arm with throttle above zero is rejected");
    inputs.throttle = 0;
    check(safety.update(inputs) == SafetyState::Disarmed, "after a rejected arm, ARM must be released once more");
    inputs.armRequested = false;
    safety.update(inputs);
    inputs.armRequested = true;
    check(safety.update(inputs) == SafetyState::Armed, "release, then ARM at zero throttle with every gate valid: armed");

    inputs.commandFresh = false;                     // The last command is older than the 600 ms limit.
    check(safety.update(inputs) == SafetyState::Failsafe, "armed and command stale: failsafe");
    inputs.commandFresh = true;
    check(safety.update(inputs) != SafetyState::Armed, "a returning link does not re-arm by itself");
    inputs.armRequested = false;
    safety.update(inputs);
    inputs.armRequested = true;
    check(safety.update(inputs) == SafetyState::Armed, "the pilot can arm again only after releasing ARM");

    inputs.networkClientConnected = false;
    check(safety.update(inputs) == SafetyState::Failsafe, "armed and client disconnected: failsafe");
    inputs = readyInputs();
    inputs.emergencyStop = true;
    inputs.armRequested = true;
    check(safety.update(inputs) == SafetyState::Failsafe, "emergency stop: failsafe whatever else is true");
    check(std::strstr(safety.status(), "Emergency stop") != nullptr, "the status text names the emergency stop");
    inputs.emergencyStop = false;
    check(safety.update(inputs) != SafetyState::Armed, "after an emergency stop ARM must be released before a new attempt");
  }
}

}  // namespace

int main() {
  testPid();
  testMixer();
  testSafety();
  if (failures == 0) {
    std::printf("NanoKit Drone 4X flight logic: all checks passed (PID, Quad-X mixer and ESC lock, safety state machine).\n");
    return 0;
  }
  std::printf("%d check(s) failed.\n", failures);
  return 1;
}
