// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure condition-monitoring logic: window statistics, a radix-2 FFT, the baseline comparison
// and the thermistor conversion. No pin or bus access, so the same code runs on the board and
// in test/test_vibration_logic.cpp on a computer.
#pragma once

#include <math.h>
#include <stddef.h>
#include <stdint.h>

namespace vibration {

constexpr size_t WINDOW = 256;                 // Samples per analysis window; must be a power of two.
constexpr float PI_F = 3.14159265358979f;

// Subtract the mean, which removes gravity and the sensor offset from one axis. Returns the mean.
inline float removeMean(float* samples, size_t count) {
  double sum = 0.0;
  for (size_t i = 0; i < count; ++i) sum += samples[i];
  const float mean = static_cast<float>(sum / count);
  for (size_t i = 0; i < count; ++i) samples[i] -= mean;
  return mean;
}

inline float rms(const float* samples, size_t count) {
  double sum = 0.0;
  for (size_t i = 0; i < count; ++i) sum += static_cast<double>(samples[i]) * samples[i];
  return static_cast<float>(sqrt(sum / count));
}

inline float peak(const float* samples, size_t count) {
  float largest = 0.0f;
  for (size_t i = 0; i < count; ++i) {
    const float magnitude = fabsf(samples[i]);
    if (magnitude > largest) largest = magnitude;
  }
  return largest;
}

// Crest factor = peak / RMS. A sine has 1.41; sharp impacts raise it.
inline float crestFactor(float peakValue, float rmsValue) { return rmsValue > 1e-9f ? peakValue / rmsValue : 0.0f; }

// Hann window: fades both ends of the record to zero so a tone between two bins leaks less.
inline void applyHann(float* samples, size_t count) {
  for (size_t i = 0; i < count; ++i) samples[i] *= 0.5f * (1.0f - cosf(2.0f * PI_F * i / (count - 1)));
}

// In-place radix-2 FFT of `count` complex values (count must be a power of two).
inline void fft(float* real, float* imaginary, size_t count) {
  for (size_t i = 1, j = 0; i < count; ++i) {              // Bit-reversal reordering.
    size_t bit = count >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      const float r = real[i]; real[i] = real[j]; real[j] = r;
      const float m = imaginary[i]; imaginary[i] = imaginary[j]; imaginary[j] = m;
    }
  }
  for (size_t length = 2; length <= count; length <<= 1) {  // Butterflies, doubling the block length each pass.
    const float angle = -2.0f * PI_F / length;
    const float stepReal = cosf(angle);
    const float stepImaginary = sinf(angle);
    for (size_t start = 0; start < count; start += length) {
      float wReal = 1.0f;
      float wImaginary = 0.0f;
      for (size_t k = 0; k < length / 2; ++k) {
        const size_t a = start + k;
        const size_t b = a + length / 2;
        const float tReal = real[b] * wReal - imaginary[b] * wImaginary;
        const float tImaginary = real[b] * wImaginary + imaginary[b] * wReal;
        real[b] = real[a] - tReal;
        imaginary[b] = imaginary[a] - tImaginary;
        real[a] += tReal;
        imaginary[a] += tImaginary;
        const float nextReal = wReal * stepReal - wImaginary * stepImaginary;
        wImaginary = wReal * stepImaginary + wImaginary * stepReal;
        wReal = nextReal;
      }
    }
  }
}

// Amplitude of each frequency bin 1..count/2-1 in the unit of the samples (Hann-corrected). Returns the strongest bin.
inline size_t spectrum(float* real, float* imaginary, size_t count, float* amplitude) {
  applyHann(real, count);
  for (size_t i = 0; i < count; ++i) imaginary[i] = 0.0f;
  fft(real, imaginary, count);
  size_t strongest = 1;
  amplitude[0] = 0.0f;
  for (size_t bin = 1; bin < count / 2; ++bin) {
    amplitude[bin] = 4.0f * sqrtf(real[bin] * real[bin] + imaginary[bin] * imaginary[bin]) / count;  // 2/N, times 2 for the Hann window.
    if (amplitude[bin] > amplitude[strongest]) strongest = bin;
  }
  return strongest;
}

inline float binFrequency(size_t bin, float sampleRateHz, size_t count) { return bin * sampleRateHz / count; }

// ---- Baseline comparison: advisory only ----
enum class Level : uint8_t { Unknown = 0, Normal = 1, Watch = 2, Alarm = 3 };

struct Monitor {
  float baselineRms = 0.0f;      // 0 = no baseline learned yet
  uint8_t watchCount = 0;
  uint8_t alarmCount = 0;
  Level level = Level::Unknown;
};

// A level is reported only after `sustain` windows in a row, so one knock on the bench is not an alarm.
inline void evaluate(Monitor& monitor, float rmsValue, float watchRatio, float alarmRatio, uint8_t sustain) {
  if (monitor.baselineRms <= 0.0f) { monitor.level = Level::Unknown; return; }
  const float ratio = rmsValue / monitor.baselineRms;
  monitor.alarmCount = ratio >= alarmRatio ? static_cast<uint8_t>(monitor.alarmCount < 255 ? monitor.alarmCount + 1 : 255) : 0;
  monitor.watchCount = ratio >= watchRatio ? static_cast<uint8_t>(monitor.watchCount < 255 ? monitor.watchCount + 1 : 255) : 0;
  if (monitor.alarmCount >= sustain) monitor.level = Level::Alarm;
  else if (monitor.watchCount >= sustain) monitor.level = Level::Watch;
  else if (monitor.watchCount == 0) monitor.level = Level::Normal;
}

// ---- NTC thermistor as the lower leg of a divider with `seriesOhms` to the supply (B-parameter equation) ----
inline float thermistorCelsius(uint16_t raw, uint16_t fullScale, float seriesOhms, float nominalOhms, float beta) {
  if (raw == 0 || raw >= fullScale) return NAN;            // Shorted or unplugged probe.
  const float resistance = seriesOhms * raw / (fullScale - raw);
  const float inverseKelvin = 1.0f / 298.15f + logf(resistance / nominalOhms) / beta;
  return 1.0f / inverseKelvin - 273.15f;
}

}  // namespace vibration
