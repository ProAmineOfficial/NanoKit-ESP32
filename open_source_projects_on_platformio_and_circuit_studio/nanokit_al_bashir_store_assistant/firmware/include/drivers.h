// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - small drivers for the parts on the I2C bus and the two timing sensors.
//
// Written for this project so that the firmware needs no library from the registry. None of them was run on the
// parts yet: they follow the registers and timings of the parts' datasheets and wait for the bench.
// Every read has a time limit, and every failure is reported as "no valid sample", never as a number.
#pragma once

#include <Arduino.h>
#include <Wire.h>

#include "al_bashir_pins.h"
#if AL_BASHIR_BENCH_AUDIO
#include <ESP_I2S.h>
#include <LittleFS.h>
#endif

#include "climate_logic.h"
#include "motion_classifier.h"
#include "robot_logic.h"

namespace bashir {

// ------------------------------------------------------------------------------------------------- I2C helpers
inline bool i2cWrite(uint8_t address, uint8_t reg, uint8_t value) {
  Wire.beginTransmission(address);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}
inline bool i2cRead(uint8_t address, uint8_t reg, uint8_t *into, uint8_t count) {
  Wire.beginTransmission(address);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(address, count) != count) return false;
  for (uint8_t i = 0; i < count; ++i) into[i] = static_cast<uint8_t>(Wire.read());
  return true;
}

// ------------------------------------------------------------------------------------------- MPU-6050 (base)
class Imu {
 public:
  // Starts the sensor only when it says who it is. Returns false, with a reason, when it is absent or unknown.
  bool begin(uint8_t address) {
    address_ = address;
    uint8_t who = 0;
    if (!i2cRead(address_, 0x75, &who, 1)) { reason_ = "no answer on the I2C bus"; return ready_ = false; }
    if (who != 0x68) { reason_ = "the part does not identify as an MPU-6050"; identity_ = who; return ready_ = false; }
    identity_ = who;
    const bool ok = i2cWrite(address_, 0x6B, 0x01)      // wake, clock from the X gyro
                 && i2cWrite(address_, 0x1A, 0x03)      // low-pass filter, about 44 Hz
                 && i2cWrite(address_, 0x19, 9)         // 1 kHz / (1 + 9) = 100 samples per second
                 && i2cWrite(address_, 0x1B, 0x08)      // gyro range +-500 degrees per second
                 && i2cWrite(address_, 0x1C, 0x08);     // accelerometer range +-4 g
    reason_ = ok ? "" : "configuration was not accepted";
    return ready_ = ok;
  }
  bool ready() const { return ready_; }
  const char *reason() const { return reason_; }
  uint8_t identity() const { return identity_; }
  // One sample in g and degrees per second. A failed read gives valid = false; after ten in a row the bus is restarted.
  ImuSample read(uint32_t nowMs) {
    ImuSample sample = {nowMs, false, 0, 0, 0, 0, 0, 0};
    if (!ready_) return sample;
    uint8_t raw[14];
    if (!i2cRead(address_, 0x3B, raw, 14)) {
      if (++errors_ >= 10) { errors_ = 0; Wire.end(); Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN, 400000U); ++busRestarts_; }
      return sample;
    }
    errors_ = 0;
    const auto word = [&raw](uint8_t at) { return static_cast<int16_t>((raw[at] << 8) | raw[at + 1]); };
    sample.ax = word(0) / 8192.0f; sample.ay = word(2) / 8192.0f; sample.az = word(4) / 8192.0f;
    sample.gx = word(8) / 65.5f; sample.gy = word(10) / 65.5f; sample.gz = word(12) / 65.5f;
    sample.valid = !(word(0) == 32767 || word(0) == -32768 || word(2) == 32767 || word(2) == -32768 || word(4) == 32767 || word(4) == -32768);   // a saturated axis is not a measurement
    return sample;
  }
  uint32_t busRestarts() const { return busRestarts_; }

 private:
  uint8_t address_ = 0x68, identity_ = 0, errors_ = 0;
  bool ready_ = false;
  const char *reason_ = "not started";
  uint32_t busRestarts_ = 0;
};

// ----------------------------------------------------------------------------- SSD1306-class 128 x 64 face (head)
// Draws the eyes. The picture is sent one page (128 bytes) per call of service(), so the loop never waits for it.
class Face {
 public:
  bool begin(uint8_t address) {
    address_ = address;
    static const uint8_t init[] = {0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14, 0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x12, 0x81, 0x7F, 0xD9, 0xF1, 0xDB, 0x40, 0xA4, 0xA6, 0xAF};
    Wire.beginTransmission(address_);
    Wire.write(0x00);
    for (const uint8_t command : init) Wire.write(command);
    ready_ = Wire.endTransmission() == 0;
    return ready_;
  }
  bool ready() const { return ready_; }

  // Original eye shapes for each expression. `look` moves the pupils: -1 left, +1 right; `blink` closes the eyes.
  void draw(Expression expression, float look, bool blink, uint32_t nowMs) {
    for (uint16_t i = 0; i < sizeof(pixels_); ++i) pixels_[i] = 0;
    const int16_t shift = static_cast<int16_t>(look * 8.0f);
    int16_t height = 30, width = 30, top = 16;
    switch (expression) {
      case Expression::Sleepy: height = 8; top = 34; break;
      case Expression::Curious: height = 34; top = 12; break;
      case Expression::Attentive: height = 32; top = 14; break;
      case Expression::Concerned: height = 22; top = 22; break;
      case Expression::Hot: height = 18; top = 26; break;
      case Expression::Talking: height = 26 + static_cast<int16_t>((nowMs / 150) % 2) * 4; break;
      case Expression::Thinking: height = 24; top = 12; break;
      default: break;
    }
    if (blink) { height = 4; top = 30; }
    if (expression == Expression::MicMuted) {                 // privacy: both eyes closed and a bar across the screen
      box(18, 30, 36, 4); box(74, 30, 36, 4); box(8, 54, 112, 5);
    } else if (expression == Expression::Fault) {              // two crosses
      for (int16_t i = 0; i < 24; ++i) { dot(22 + i, 20 + i); dot(45 - i, 20 + i); dot(82 + i, 20 + i); dot(105 - i, 20 + i); dot(23 + i, 20 + i); dot(83 + i, 20 + i); }
    } else if (expression == Expression::Dizzy) {              // two rings that turn
      const float phase = (nowMs % 800) / 800.0f * 6.2832f;
      for (int16_t i = 0; i < 40; ++i) { const float a = i * 0.157f; dot(34 + static_cast<int16_t>(13 * cosf(a)), 32 + static_cast<int16_t>(13 * sinf(a))); dot(94 + static_cast<int16_t>(13 * cosf(a)), 32 + static_cast<int16_t>(13 * sinf(a))); }
      box(31 + static_cast<int16_t>(8 * cosf(phase)), 29 + static_cast<int16_t>(8 * sinf(phase)), 6, 6);
      box(91 + static_cast<int16_t>(8 * cosf(phase)), 29 + static_cast<int16_t>(8 * sinf(phase)), 6, 6);
    } else {
      box(19 + shift, top, width, height); box(79 + shift, top, width, height);
      if (expression == Expression::Concerned || expression == Expression::PlayfulFrown) for (int16_t i = 0; i < 30; ++i) { dot(19 + shift + i, top - 6 + i / 5); dot(108 + shift - i, top - 6 + i / 5); }   // slanted brows
      if (expression == Expression::Happy && !blink) { clearBox(19 + shift, top + height - 8, width, 8); clearBox(79 + shift, top + height - 8, width, 8); }                                                // smiling lower lid
      if (expression == Expression::Hot) for (int16_t i = 0; i < 3; ++i) box(8 + i * 52, 54 + (i % 2) * 2, 10, 3);                                                                                          // drops of sweat
    }
    page_ = 0;                                                 // the new picture is sent from the first page
    dirty_ = true;
  }
  // Sends one of the eight pages. Returns false when the display stopped answering.
  bool service() {
    if (!ready_ || !dirty_) return ready_;
    Wire.beginTransmission(address_);
    Wire.write(0x00); Wire.write(0xB0 | page_); Wire.write(0x00); Wire.write(0x10);
    if (Wire.endTransmission() != 0) { ready_ = false; return false; }
    for (uint8_t chunk = 0; chunk < 8; ++chunk) {              // 16 bytes at a time: the Wire buffer is small
      Wire.beginTransmission(address_);
      Wire.write(0x40);
      Wire.write(&pixels_[page_ * 128 + chunk * 16], 16);
      if (Wire.endTransmission() != 0) { ready_ = false; return false; }
    }
    if (++page_ >= 8) { page_ = 0; dirty_ = false; }
    return true;
  }

 private:
  void dot(int16_t x, int16_t y) { if (x >= 0 && x < 128 && y >= 0 && y < 64) pixels_[(y / 8) * 128 + x] |= static_cast<uint8_t>(1 << (y % 8)); }
  void box(int16_t x, int16_t y, int16_t w, int16_t h) { for (int16_t j = 0; j < h; ++j) for (int16_t i = 0; i < w; ++i) dot(x + i, y + j); }
  void clearBox(int16_t x, int16_t y, int16_t w, int16_t h) {
    for (int16_t j = 0; j < h; ++j) for (int16_t i = 0; i < w; ++i) { const int16_t px = x + i, py = y + j; if (px >= 0 && px < 128 && py >= 0 && py < 64) pixels_[(py / 8) * 128 + px] &= static_cast<uint8_t>(~(1 << (py % 8))); }
  }
  uint8_t address_ = 0x3C, page_ = 0;
  bool ready_ = false, dirty_ = false;
  uint8_t pixels_[1024] = {};
};

// ---------------------------------------------------------------------------------------------- DHT22 (base)
// One reading takes about 5 ms and may be asked for at most every 2 s. Every wait has a limit; a wrong checksum
// or a missing edge gives an invalid sample.
inline ClimateSample readDht22(uint8_t pin) {
  ClimateSample sample = {false, 0.0f, 0.0f};
  uint8_t data[5] = {0, 0, 0, 0, 0};
  const auto waitFor = [pin](int level, uint32_t limitUs) -> int32_t {
    const uint32_t start = micros();
    while (digitalRead(pin) != level) if (micros() - start > limitUs) return -1;
    return static_cast<int32_t>(micros() - start);
  };
  pinMode(pin, OUTPUT);
  digitalWrite(pin, LOW);
  delayMicroseconds(1100);                                   // start signal: at least 1 ms low
  pinMode(pin, INPUT_PULLUP);
  if (waitFor(LOW, 200) < 0 || waitFor(HIGH, 200) < 0 || waitFor(LOW, 200) < 0) return sample;   // the sensor's answer: low 80 us, high 80 us
  for (uint8_t bit = 0; bit < 40; ++bit) {
    if (waitFor(HIGH, 120) < 0) return sample;
    const int32_t high = waitFor(LOW, 150);                   // a long high is a 1, a short one a 0
    if (high < 0) return sample;
    data[bit / 8] = static_cast<uint8_t>((data[bit / 8] << 1) | (high > 45 ? 1 : 0));
  }
  if (static_cast<uint8_t>(data[0] + data[1] + data[2] + data[3]) != data[4]) return sample;
  sample.humidity = ((data[0] << 8) | data[1]) / 10.0f;
  const int16_t raw = static_cast<int16_t>(((data[2] & 0x7F) << 8) | data[3]);
  sample.tempC = (data[2] & 0x80 ? -raw : raw) / 10.0f;
  sample.valid = true;
  return sample;
}

#if AL_BASHIR_BENCH_AUDIO
// --------------------------------------------------------------- I2S microphone and amplifier (base), bench build
// Half-duplex on one I2S port: a clip is played OR the microphone level is read, never both. A clip is an approved
// recording that the owner put on the board as /clips/<phrase>.wav (16 kHz, mono, 16 bit); a file in any other
// format is refused. The microphone is read only for a level number that proves it works. No audio is stored and
// none leaves the board in this firmware.
class Audio {
 public:
  bool begin() {
    port_.setPins(AUDIO_BCLK_PIN, AUDIO_WS_PIN, AUDIO_OUT_PIN, AUDIO_IN_PIN);
    ready_ = port_.begin(I2S_MODE_STD, 16000, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO);
    return ready_;
  }
  bool ready() const { return ready_; }
  bool playing() const { return playing_; }
  // Starts a clip when there is one. false: no clip, or not in the one accepted format (then the face and the page speak).
  bool play(const char *phrase) {
    if (!ready_) return false;
    if (playing_) { clip_.close(); playing_ = false; }
    const String path = String("/clips/") + phrase + ".wav";
    if (!LittleFS.exists(path)) return false;
    clip_ = LittleFS.open(path, "r");
    uint8_t header[44];
    const bool ok = clip_ && clip_.read(header, sizeof(header)) == sizeof(header) && memcmp(header, "RIFF", 4) == 0 && memcmp(header + 8, "WAVEfmt ", 8) == 0
      && header[20] == 1 && header[22] == 1 && (header[24] | (header[25] << 8)) == 16000 && header[34] == 16;
    if (!ok) { clip_.close(); return false; }
    playing_ = true;
    return true;
  }
  void stop() { if (playing_) { clip_.close(); playing_ = false; } }
  // Sends the next 16 ms of the clip. Returns true once, when the clip has ended.
  bool service() {
    if (!playing_) return false;
    uint8_t block[512];
    const size_t count = clip_.read(block, sizeof(block));
    if (count == 0) { clip_.close(); playing_ = false; return true; }
    port_.write(block, count);
    return false;
  }
  // A relative loudness of the last 10 ms from the microphone, for the bench check only. Never while a clip plays.
  uint16_t microphoneLevel() {
    if (!ready_ || playing_) return 0;
    int16_t samples[160];
    const size_t count = port_.readBytes(reinterpret_cast<char *>(samples), sizeof(samples)) / sizeof(int16_t);
    if (count == 0) return 0;
    uint32_t sum = 0;
    for (size_t i = 0; i < count; ++i) sum += static_cast<uint32_t>(abs(samples[i]));
    return static_cast<uint16_t>(sum / count);
  }

 private:
  I2SClass port_;
  File clip_;
  bool ready_ = false, playing_ = false;
};
#endif

}  // namespace bashir
