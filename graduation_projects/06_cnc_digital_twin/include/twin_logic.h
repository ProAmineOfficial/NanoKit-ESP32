// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure digital-twin logic: G-code validation against the machine envelope, the job as a list of
// straight segments, and a trapezoid motion model that gives the planned position at any time.
// No pin access, so the same code runs on the board and in test/test_twin_logic.cpp.
#pragma once

#include <ctype.h>
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

namespace twin {

struct Point {
  float x;
  float y;
  float z;
};

struct Envelope {
  Point minimum;          // Lowest allowed coordinate of each axis in millimetres.
  Point maximum;          // Highest allowed coordinate of each axis.
  float maximumFeed;      // mm/min
  float rapidFeed;        // mm/min used for G0
  float acceleration;     // mm/s^2 of the motion model
};

enum class Error : uint8_t { None = 0, Unsupported = 1, BadNumber = 2, OutOfEnvelope = 3, FeedOutOfRange = 4, TooManySegments = 5 };

inline const char* errorText(Error error) {
  switch (error) {
    case Error::None: return "ok";
    case Error::Unsupported: return "unsupported word";
    case Error::BadNumber: return "bad number";
    case Error::OutOfEnvelope: return "target outside the machine envelope";
    case Error::FeedOutOfRange: return "feed outside the allowed range";
    default: return "job has too many segments";
  }
}

struct Segment {
  Point target;
  float feed;             // mm/min along the path
  bool rapid;
  uint16_t line;          // Line number in the job text, for messages.
};

constexpr size_t MAXIMUM_SEGMENTS = 200;

struct Job {
  Segment segments[MAXIMUM_SEGMENTS];
  size_t count = 0;
  bool ended = false;     // M2 or M30 seen: later lines are ignored.
};

// What stays valid from one line to the next while a job is checked.
struct Modal {
  bool absolute = true;
  bool rapid = true;
  float feed = 600.0f;
  Point position{0.0f, 0.0f, 0.0f};
};

inline bool inside(const Point& p, const Envelope& e) {
  return p.x >= e.minimum.x && p.x <= e.maximum.x && p.y >= e.minimum.y && p.y <= e.maximum.y &&
         p.z >= e.minimum.z && p.z <= e.maximum.z;
}

// Check one line and append a segment when it is a move. Supported: G0 G1 G21 G90 G91, M2 M30, X Y Z F,
// ';' and '( )' comments. Arcs, tool, spindle and coolant words are refused on purpose.
inline Error addLine(const char* text, uint16_t lineNumber, Modal& modal, const Envelope& envelope, Job& job) {
  if (job.ended) return Error::None;
  bool has[3] = {false, false, false};
  float value[3] = {0.0f, 0.0f, 0.0f};
  bool end = false;
  const char* p = text;
  while (*p != '\0') {
    if (*p == ';') break;
    if (*p == '(') {
      while (*p != '\0' && *p != ')') ++p;
      if (*p == ')') ++p;
      continue;
    }
    if (isspace(static_cast<unsigned char>(*p))) { ++p; continue; }
    const char letter = static_cast<char>(toupper(static_cast<unsigned char>(*p)));
    ++p;
    char* stop = nullptr;
    const float number = strtof(p, &stop);
    if (stop == p || !isfinite(number)) return Error::BadNumber;
    p = stop;
    const int code = static_cast<int>(lroundf(number));
    switch (letter) {
      case 'G':
        if (code == 0) modal.rapid = true;
        else if (code == 1) modal.rapid = false;
        else if (code == 21) { /* millimetres */ }
        else if (code == 90) modal.absolute = true;
        else if (code == 91) modal.absolute = false;
        else return Error::Unsupported;
        break;
      case 'M':
        if (code == 2 || code == 30) end = true;
        else return Error::Unsupported;
        break;
      case 'X': has[0] = true; value[0] = number; break;
      case 'Y': has[1] = true; value[1] = number; break;
      case 'Z': has[2] = true; value[2] = number; break;
      case 'F':
        if (!(number > 0.0f) || number > envelope.maximumFeed) return Error::FeedOutOfRange;
        modal.feed = number;
        break;
      default: return Error::Unsupported;
    }
  }
  if (has[0] || has[1] || has[2]) {
    Point target = modal.position;
    if (has[0]) target.x = modal.absolute ? value[0] : modal.position.x + value[0];
    if (has[1]) target.y = modal.absolute ? value[1] : modal.position.y + value[1];
    if (has[2]) target.z = modal.absolute ? value[2] : modal.position.z + value[2];
    if (!inside(target, envelope)) return Error::OutOfEnvelope;
    if (job.count >= MAXIMUM_SEGMENTS) return Error::TooManySegments;
    job.segments[job.count++] = {target, modal.rapid ? envelope.rapidFeed : modal.feed, modal.rapid, lineNumber};
    modal.position = target;
  }
  if (end) job.ended = true;
  return Error::None;
}

inline float distance(const Point& a, const Point& b) {
  const float dx = b.x - a.x;
  const float dy = b.y - a.y;
  const float dz = b.z - a.z;
  return sqrtf(dx * dx + dy * dy + dz * dz);
}

// ---- Trapezoid motion model of one segment: accelerate, cruise, decelerate, starting and ending at rest ----
struct Profile {
  float length;        // mm
  float peak;          // mm/s actually reached
  float accelTime;     // s
  float cruiseTime;    // s
  float total;         // s
};

inline Profile makeProfile(float lengthMm, float feedMmPerMin, float acceleration) {
  Profile profile{lengthMm, 0.0f, 0.0f, 0.0f, 0.0f};
  if (lengthMm <= 0.0f || feedMmPerMin <= 0.0f || acceleration <= 0.0f) return profile;
  float peak = feedMmPerMin / 60.0f;
  const float rampDistance = peak * peak / acceleration;          // Distance of the up-ramp plus the down-ramp.
  if (rampDistance > lengthMm) peak = sqrtf(acceleration * lengthMm);   // Too short to reach the feed: triangle.
  profile.peak = peak;
  profile.accelTime = peak / acceleration;
  profile.cruiseTime = (lengthMm - peak * peak / acceleration) / peak;
  if (profile.cruiseTime < 0.0f) profile.cruiseTime = 0.0f;
  profile.total = 2.0f * profile.accelTime + profile.cruiseTime;
  return profile;
}

// Distance travelled along the segment after `seconds`.
inline float travelled(const Profile& profile, float seconds, float acceleration) {
  if (seconds <= 0.0f) return 0.0f;
  if (seconds >= profile.total) return profile.length;
  if (seconds < profile.accelTime) return 0.5f * acceleration * seconds * seconds;
  const float rampDistance = 0.5f * acceleration * profile.accelTime * profile.accelTime;
  if (seconds < profile.accelTime + profile.cruiseTime) return rampDistance + profile.peak * (seconds - profile.accelTime);
  const float remaining = profile.total - seconds;
  return profile.length - 0.5f * acceleration * remaining * remaining;
}

inline Point interpolate(const Point& from, const Point& to, float fraction) {
  return {from.x + (to.x - from.x) * fraction, from.y + (to.y - from.y) * fraction, from.z + (to.z - from.z) * fraction};
}

// Planned running time of the whole job in seconds, from `start`.
inline float jobSeconds(const Job& job, const Point& start, float acceleration) {
  float seconds = 0.0f;
  Point from = start;
  for (size_t i = 0; i < job.count; ++i) {
    seconds += makeProfile(distance(from, job.segments[i].target), job.segments[i].feed, acceleration).total;
    from = job.segments[i].target;
  }
  return seconds;
}

// ---- Simulator: where the planned tool point is right now ----
struct Simulator {
  size_t index = 0;          // Segment being travelled.
  float segmentSeconds = 0;  // Time spent in it.
  Point from{0.0f, 0.0f, 0.0f};
  Point position{0.0f, 0.0f, 0.0f};
  Profile profile{0.0f, 0.0f, 0.0f, 0.0f, 0.0f};
  bool finished = true;
};

inline void start(Simulator& sim, const Job& job, const Point& origin, float acceleration) {
  sim = Simulator{};
  sim.from = origin;
  sim.position = origin;
  sim.finished = job.count == 0;
  if (!sim.finished) sim.profile = makeProfile(distance(origin, job.segments[0].target), job.segments[0].feed, acceleration);
}

// Advance the planned motion by `seconds`; segments shorter than the step are passed through in one call.
inline void advance(Simulator& sim, const Job& job, float seconds, float acceleration) {
  while (!sim.finished && seconds > 0.0f) {
    const float left = sim.profile.total - sim.segmentSeconds;
    if (seconds < left) {
      sim.segmentSeconds += seconds;
      seconds = 0.0f;
    } else {
      seconds -= left;
      sim.from = job.segments[sim.index].target;
      sim.position = sim.from;
      ++sim.index;
      sim.segmentSeconds = 0.0f;
      if (sim.index >= job.count) { sim.finished = true; return; }
      sim.profile = makeProfile(distance(sim.from, job.segments[sim.index].target), job.segments[sim.index].feed, acceleration);
      continue;
    }
    const float fraction = sim.profile.length > 0.0f ? travelled(sim.profile, sim.segmentSeconds, acceleration) / sim.profile.length : 1.0f;
    sim.position = interpolate(sim.from, job.segments[sim.index].target, fraction);
  }
}

}  // namespace twin
