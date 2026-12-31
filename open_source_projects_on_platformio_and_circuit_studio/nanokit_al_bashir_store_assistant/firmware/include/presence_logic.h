// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - what the ultrasonic sensor on the head may be believed.
//
// Pure logic, no pin access: the firmware feeds it echo times and the angle it commanded, and the host tests feed
// it synthetic traces. Three rules carry everything else:
//   - a missing echo is UNKNOWN, never a distance of zero;
//   - a shelf answers too, so each sector remembers its empty scene and only something clearly nearer counts;
//   - one stable approach is one greeting: presence needs time to become stable and time to be gone.
// The angle is the one the firmware commanded. There is no feedback from the servo, so it is not a measured angle.
#pragma once

#include <math.h>
#include <stdint.h>

namespace bashir {

constexpr float kSoundCmPerUs = 0.0343f;      // at about 20 degrees C; the same constant as the repository's examples
constexpr float kRangeMinCm = 3.0f;           // nearer than this the module's own ring-down answers
constexpr float kRangeMaxCm = 350.0f;         // beyond this an echo is not trusted
constexpr uint8_t kSectors = 3;               // 0 = left, 1 = centre, 2 = right, as seen from the robot

struct RangeReading {
  bool known;      // false: no echo, an implausible echo, or not enough samples yet
  float cm;
};

// Echo time of one burst to a distance. 0 means pulse timeout: unknown.
inline RangeReading rangeFromEcho(uint32_t echoUs) {
  if (echoUs == 0) return {false, 0.0f};
  const float cm = (static_cast<float>(echoUs) * kSoundCmPerUs) / 2.0f;
  if (cm < kRangeMinCm || cm > kRangeMaxCm) return {false, 0.0f};
  return {true, cm};
}

// Median of the last five bursts. Fewer than three known ones among them is unknown.
class RangeFilter {
 public:
  void clear() { count_ = 0; next_ = 0; }
  RangeReading push(RangeReading sample) {
    window_[next_] = sample;
    next_ = static_cast<uint8_t>((next_ + 1) % kWindow);
    if (count_ < kWindow) ++count_;
    float known[kWindow];
    uint8_t n = 0;
    for (uint8_t i = 0; i < count_; ++i) if (window_[i].known) known[n++] = window_[i].cm;
    if (n < 3) return {false, 0.0f};
    for (uint8_t i = 1; i < n; ++i) {                      // insertion sort: five values at most
      const float value = known[i];
      int8_t j = static_cast<int8_t>(i) - 1;
      while (j >= 0 && known[j] > value) { known[j + 1] = known[j]; --j; }
      known[j + 1] = value;
    }
    return {true, known[n / 2]};
  }

 private:
  static constexpr uint8_t kWindow = 5;
  RangeReading window_[kWindow] = {};
  uint8_t count_ = 0;
  uint8_t next_ = 0;
};

// Which sector a commanded pan angle looks at. Angles in degrees, 0 = centre, positive = to the robot's left.
inline uint8_t sectorOfAngle(float commandedDeg) {
  if (commandedDeg > 15.0f) return 0;
  if (commandedDeg < -15.0f) return 2;
  return 1;
}
inline float angleOfSector(uint8_t sector) { return sector == 0 ? 30.0f : sector == 2 ? -30.0f : 0.0f; }

// The empty scene per sector, so that a shelf or a wall is not greeted. Calibrated by the owner with nobody near.
class SceneModel {
 public:
  void clear() { for (uint8_t i = 0; i < kSectors; ++i) { baselineKnown_[i] = false; baselineCm_[i] = 0.0f; } }
  void learnEmpty(uint8_t sector, RangeReading reading) {
    if (sector >= kSectors) return;
    baselineKnown_[sector] = true;                         // "nothing within range" is a valid empty scene too
    baselineCm_[sector] = reading.known ? reading.cm : kRangeMaxCm;
  }
  bool calibrated(uint8_t sector) const { return sector < kSectors && baselineKnown_[sector]; }
  float baseline(uint8_t sector) const { return sector < kSectors ? baselineCm_[sector] : 0.0f; }
  // Something new stands in this sector: known, inside the greeting range, and clearly nearer than the empty scene.
  bool somethingNew(uint8_t sector, RangeReading reading, float greetRangeCm, float marginCm) const {
    if (sector >= kSectors || !reading.known || reading.cm > greetRangeCm) return false;
    if (!baselineKnown_[sector]) return false;             // not calibrated: nobody is greeted on a guess
    return reading.cm < baselineCm_[sector] - marginCm;
  }

 private:
  bool baselineKnown_[kSectors] = {false, false, false};
  float baselineCm_[kSectors] = {0.0f, 0.0f, 0.0f};
};

struct PresenceConfig {
  float greetRangeCm = 120.0f;     // engineering hypothesis, to be set on the real counter
  float marginCm = 20.0f;          // how much nearer than the empty scene counts as someone
  uint32_t stableMs = 700;         // presence must last this long before it is believed
  uint32_t goneMs = 3000;          // and be absent this long before the person counts as gone
};

struct PresenceState {
  bool present;        // a stable presence exists
  bool arrived;        // true for one update: presence just became stable
  bool departed;       // true for one update: the person just counted as gone
  uint8_t sector;      // where it was last seen
  bool rangeKnown;     // whether the latest reading was usable at all
};

// Turns filtered readings into "someone is here" and "they left", with time on both edges.
class PresenceTracker {
 public:
  explicit PresenceTracker(PresenceConfig config = PresenceConfig()) : config_(config) {}
  void reset() { present_ = false; candidateSince_ = 0; candidate_ = false; lastSeenMs_ = 0; sector_ = 1; }
  PresenceState update(uint32_t nowMs, uint8_t sector, RangeReading reading, const SceneModel &scene) {
    PresenceState out = {present_, false, false, sector_, reading.known};
    const bool seen = scene.somethingNew(sector, reading, config_.greetRangeCm, config_.marginCm);
    if (seen) {
      lastSeenMs_ = nowMs;
      sector_ = sector;
      if (!candidate_) { candidate_ = true; candidateSince_ = nowMs; }
      if (!present_ && nowMs - candidateSince_ >= config_.stableMs) { present_ = true; out.arrived = true; }
    } else {
      candidate_ = present_;                               // an unknown reading does not start or keep a candidate
      // Unknown readings neither prove presence nor absence; only time without a sighting ends a presence.
      if (present_ && nowMs - lastSeenMs_ >= config_.goneMs) { present_ = false; candidate_ = false; out.departed = true; }
    }
    out.present = present_;
    out.sector = sector_;
    return out;
  }

 private:
  PresenceConfig config_;
  bool present_ = false;
  bool candidate_ = false;
  uint32_t candidateSince_ = 0;
  uint32_t lastSeenMs_ = 0;
  uint8_t sector_ = 1;
};

}  // namespace bashir
