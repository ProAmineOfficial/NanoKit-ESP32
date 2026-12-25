// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure sorting logic: colour classification against learned references, the queue that moves
// the gate when an object arrives there, and the jam watch. No pin or bus access, so the same
// code runs on the machine and in test/test_sorter_logic.cpp on a computer.
#pragma once

#include <math.h>
#include <stddef.h>
#include <stdint.h>

namespace sorter {

constexpr uint8_t CLASS_COUNT = 3;          // Three learned colours; everything else goes to the reject bin.
constexpr uint8_t REJECT = 0;               // Class number of "not recognised".

// Share of red, green and blue in the total light, which removes most of the brightness.
struct Colour {
  float r;
  float g;
  float b;
  bool valid;
};

inline Colour chromaticity(uint16_t red, uint16_t green, uint16_t blue, uint16_t clear, uint16_t minimumClear) {
  const uint32_t sum = static_cast<uint32_t>(red) + green + blue;
  if (clear < minimumClear || sum == 0) return {0.0f, 0.0f, 0.0f, false};     // Too dark to judge.
  return {static_cast<float>(red) / sum, static_cast<float>(green) / sum, static_cast<float>(blue) / sum, true};
}

struct Reference {
  float r = 0.0f;
  float g = 0.0f;
  float b = 0.0f;
  bool learned = false;
};

inline float distance(const Colour& colour, const Reference& reference) {
  const float dr = colour.r - reference.r;
  const float dg = colour.g - reference.g;
  const float db = colour.b - reference.b;
  return sqrtf(dr * dr + dg * dg + db * db);
}

// Nearest learned reference wins, but only when it is close enough AND clearly closer than the
// second one. Otherwise the object is rejected instead of being sorted on a guess.
inline uint8_t classify(const Colour& colour, const Reference references[CLASS_COUNT], float maximumDistance,
                        float minimumMargin) {
  if (!colour.valid) return REJECT;
  float best = 1e9f;
  float second = 1e9f;
  uint8_t bestClass = REJECT;
  for (uint8_t i = 0; i < CLASS_COUNT; ++i) {
    if (!references[i].learned) continue;
    const float d = distance(colour, references[i]);
    if (d < best) { second = best; best = d; bestClass = static_cast<uint8_t>(i + 1); }
    else if (d < second) { second = d; }
  }
  if (bestClass == REJECT || best > maximumDistance) return REJECT;
  if (second - best < minimumMargin) return REJECT;
  return bestClass;
}

// ---- Gate queue: an object classified at the sensor reaches the gate one travel time later ----
constexpr uint8_t QUEUE_SIZE = 6;

struct GateQueue {
  uint32_t dueMs[QUEUE_SIZE];
  uint8_t classOf[QUEUE_SIZE];
  uint8_t head = 0;
  uint8_t count = 0;
};

inline bool push(GateQueue& queue, uint8_t classNumber, uint32_t dueMs) {
  if (queue.count >= QUEUE_SIZE) return false;                 // More objects on the belt than the queue can track.
  const uint8_t slot = static_cast<uint8_t>((queue.head + queue.count) % QUEUE_SIZE);
  queue.dueMs[slot] = dueMs;
  queue.classOf[slot] = classNumber;
  ++queue.count;
  return true;
}

// Returns true and the class when the oldest object is due at the gate.
inline bool pop(GateQueue& queue, uint32_t nowMs, uint8_t& classNumber) {
  if (queue.count == 0) return false;
  if (static_cast<int32_t>(nowMs - queue.dueMs[queue.head]) < 0) return false;
  classNumber = queue.classOf[queue.head];
  queue.head = static_cast<uint8_t>((queue.head + 1) % QUEUE_SIZE);
  --queue.count;
  return true;
}

inline void clear(GateQueue& queue) { queue.head = 0; queue.count = 0; }

// Time for an object to travel from the sensor to the gate, minus the time the gate needs to move.
inline uint32_t travelMs(float distanceMm, float beltMmPerS, uint32_t gateMoveMs) {
  if (beltMmPerS <= 0.0f) return 0;
  const float ms = distanceMm / beltMmPerS * 1000.0f - gateMoveMs;
  return ms > 0.0f ? static_cast<uint32_t>(ms) : 0;
}

// ---- Presence watch: edges, spacing and jam ----
struct PresenceWatch {
  bool present = false;
  uint32_t sinceMs = 0;        // When the current object arrived.
  uint32_t lastArrivalMs = 0;
  bool hadArrival = false;
};

enum class Event : uint8_t { None, Arrived, ArrivedTooClose, Jam };

inline Event watch(PresenceWatch& w, bool presentNow, uint32_t nowMs, uint32_t minimumGapMs, uint32_t jamMs) {
  if (presentNow && !w.present) {                               // Leading edge: a new object.
    const bool tooClose = w.hadArrival && nowMs - w.lastArrivalMs < minimumGapMs;
    w.present = true;
    w.sinceMs = nowMs;
    w.lastArrivalMs = nowMs;
    w.hadArrival = true;
    return tooClose ? Event::ArrivedTooClose : Event::Arrived;
  }
  if (!presentNow) { w.present = false; return Event::None; }
  return nowMs - w.sinceMs >= jamMs ? Event::Jam : Event::None;  // Beam blocked for too long.
}

}  // namespace sorter
