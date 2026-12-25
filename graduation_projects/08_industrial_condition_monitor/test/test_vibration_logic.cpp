// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/vibration_logic.h. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_vibration_logic.cpp -o test_vibration_logic && ./test_vibration_logic
#include <cmath>
#include <cstdio>
#include <cstdlib>

#include "vibration_logic.h"

using namespace vibration;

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
  const float sampleRate = 1000.0f;
  static float samples[WINDOW];
  static float real[WINDOW];
  static float imaginary[WINDOW];
  static float amplitude[WINDOW / 2];

  // 1 g of gravity plus a 0.5 g sine at 125 Hz, which is exactly bin 32 of a 256-sample window at 1 kHz.
  for (size_t i = 0; i < WINDOW; ++i) samples[i] = 1.0f + 0.5f * std::sin(2.0f * PI_F * 125.0f * i / sampleRate);
  const float mean = removeMean(samples, WINDOW);
  CHECK(near(mean, 1.0, 1e-4));
  CHECK(near(rms(samples, WINDOW), 0.5 / std::sqrt(2.0), 1e-3));
  CHECK(near(peak(samples, WINDOW), 0.5, 1e-3));
  CHECK(near(crestFactor(peak(samples, WINDOW), rms(samples, WINDOW)), std::sqrt(2.0), 5e-3));
  for (size_t i = 0; i < WINDOW; ++i) real[i] = samples[i];
  size_t strongest = spectrum(real, imaginary, WINDOW, amplitude);
  CHECK(strongest == 32);
  CHECK(near(binFrequency(strongest, sampleRate, WINDOW), 125.0, 1e-3));
  CHECK(near(amplitude[32], 0.5, 0.01));
  CHECK(amplitude[10] < 0.005f && amplitude[100] < 0.005f);       // Nothing far away from the tone.

  // Two tones: the stronger one wins, and a tone between two bins still lands on a neighbouring bin.
  for (size_t i = 0; i < WINDOW; ++i) {
    real[i] = 0.2f * std::sin(2.0f * PI_F * 50.0f * i / sampleRate) + 0.6f * std::sin(2.0f * PI_F * 201.0f * i / sampleRate);
  }
  strongest = spectrum(real, imaginary, WINDOW, amplitude);
  CHECK(strongest == 51 || strongest == 52);                      // 201 Hz / 3.906 Hz per bin = 51.5
  CHECK(amplitude[13] > 0.15f);                                   // The 50 Hz tone is visible near bin 12.8.

  // The FFT of a constant is all in bin 0.
  for (size_t i = 0; i < WINDOW; ++i) { real[i] = 2.0f; imaginary[i] = 0.0f; }
  fft(real, imaginary, WINDOW);
  CHECK(near(real[0], 2.0 * WINDOW, 1e-2) && near(real[1], 0.0, 1e-2) && near(imaginary[7], 0.0, 1e-2));

  // Baseline comparison: nothing without a baseline, levels only after three windows in a row.
  Monitor monitor;
  evaluate(monitor, 0.2f, 1.5f, 2.5f, 3);
  CHECK(monitor.level == Level::Unknown);
  monitor.baselineRms = 0.10f;
  evaluate(monitor, 0.11f, 1.5f, 2.5f, 3);
  CHECK(monitor.level == Level::Normal);
  evaluate(monitor, 0.17f, 1.5f, 2.5f, 3);
  evaluate(monitor, 0.17f, 1.5f, 2.5f, 3);
  CHECK(monitor.level == Level::Normal);                          // Two windows are not enough.
  evaluate(monitor, 0.17f, 1.5f, 2.5f, 3);
  CHECK(monitor.level == Level::Watch);
  for (int i = 0; i < 3; ++i) evaluate(monitor, 0.30f, 1.5f, 2.5f, 3);
  CHECK(monitor.level == Level::Alarm);
  evaluate(monitor, 0.17f, 1.5f, 2.5f, 3);
  CHECK(monitor.level == Level::Watch);                           // Below the alarm ratio but still raised.
  evaluate(monitor, 0.10f, 1.5f, 2.5f, 3);
  CHECK(monitor.level == Level::Normal);

  // Thermistor: mid-scale is the nominal resistance, so 25 degrees; a hot probe reads lower; open and short are NaN.
  CHECK(near(thermistorCelsius(2048, 4095, 10000.0f, 10000.0f, 3950.0f), 25.0, 0.1));
  CHECK(thermistorCelsius(1000, 4095, 10000.0f, 10000.0f, 3950.0f) > 45.0f);
  CHECK(std::isnan(thermistorCelsius(0, 4095, 10000.0f, 10000.0f, 3950.0f)));
  CHECK(std::isnan(thermistorCelsius(4095, 4095, 10000.0f, 10000.0f, 3950.0f)));

  if (failures == 0) std::printf("test_vibration_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
