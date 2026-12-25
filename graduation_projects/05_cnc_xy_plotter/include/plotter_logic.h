// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure plotter logic: the G-code line parser, the travel limits, the straight-line step
// planner and the speed ramp. No pin access, so the same code runs on the machine and in
// test/test_plotter_logic.cpp on a computer.
#pragma once

#include <ctype.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>

namespace plotter {

struct Machine {
  float stepsPerMm;       // The same for both axes in the reference machine.
  float maximumX;         // Usable travel in millimetres, measured from the home corner.
  float maximumY;
  float maximumFeed;      // mm/min
};

enum class Error : uint8_t { None = 0, Unsupported = 1, BadNumber = 2, OutOfRange = 3, NotHomed = 4, TooLong = 5 };

enum class Kind : uint8_t { Nothing, Move, Home, PenUp, PenDown, MotorsOn, MotorsOff, Report };

struct Command {
  Kind kind = Kind::Nothing;
  bool hasX = false;
  bool hasY = false;
  float x = 0.0f;
  float y = 0.0f;
  bool rapid = false;
};

// What stays valid from one line to the next.
struct Modal {
  bool absolute = true;     // G90 / G91
  bool rapid = true;        // last motion word: G0 (true) or G1 (false)
  float feed = 600.0f;      // mm/min, set by F
};

inline const char* errorText(Error error) {
  switch (error) {
    case Error::None: return "ok";
    case Error::Unsupported: return "unsupported word";
    case Error::BadNumber: return "bad number";
    case Error::OutOfRange: return "target outside the travel limits";
    case Error::NotHomed: return "home first with G28";
    default: return "line too long";
  }
}

// Parse one line. Supported: G0 G1 G21 G28 G90 G91, M3 M5 M17 M18 M114, X Y F, ';' and '( )' comments.
// Anything else is refused, because a plotter that guesses is a plotter that crashes.
inline Error parseLine(const char* line, Modal& modal, const Machine& machine, Command& command) {
  command = Command{};
  bool motionWord = false;
  const char* p = line;
  while (*p != '\0') {
    if (*p == ';') break;                                   // Comment to the end of the line.
    if (*p == '(') {                                        // Comment in brackets.
      while (*p != '\0' && *p != ')') ++p;
      if (*p == ')') ++p;
      continue;
    }
    if (isspace(static_cast<unsigned char>(*p))) { ++p; continue; }
    const char letter = static_cast<char>(toupper(static_cast<unsigned char>(*p)));
    ++p;
    char* end = nullptr;
    const float value = strtof(p, &end);
    if (end == p) return Error::BadNumber;                  // A letter without a number.
    p = end;
    switch (letter) {
      case 'G': {
        const int code = static_cast<int>(lroundf(value));
        if (code == 0) { modal.rapid = true; motionWord = true; }
        else if (code == 1) { modal.rapid = false; motionWord = true; }
        else if (code == 21) { /* millimetres: the only unit this machine knows */ }
        else if (code == 28) command.kind = Kind::Home;
        else if (code == 90) modal.absolute = true;
        else if (code == 91) modal.absolute = false;
        else return Error::Unsupported;
        break;
      }
      case 'M': {
        const int code = static_cast<int>(lroundf(value));
        if (code == 3) command.kind = Kind::PenDown;
        else if (code == 5) command.kind = Kind::PenUp;
        else if (code == 17) command.kind = Kind::MotorsOn;
        else if (code == 18) command.kind = Kind::MotorsOff;
        else if (code == 114) command.kind = Kind::Report;
        else return Error::Unsupported;
        break;
      }
      case 'X': command.hasX = true; command.x = value; break;
      case 'Y': command.hasY = true; command.y = value; break;
      case 'F':
        if (!(value > 0.0f) || value > machine.maximumFeed) return Error::OutOfRange;
        modal.feed = value;
        break;
      default: return Error::Unsupported;
    }
  }
  if (command.kind == Kind::Nothing && (command.hasX || command.hasY || motionWord)) {
    if (command.hasX || command.hasY) command.kind = Kind::Move;   // "G1" alone only changes the mode.
  }
  command.rapid = modal.rapid;
  return Error::None;
}

// Turn a move into an absolute target and refuse anything outside the table.
inline Error resolveTarget(const Command& command, const Modal& modal, const Machine& machine, float currentX,
                           float currentY, float& targetX, float& targetY) {
  targetX = command.hasX ? (modal.absolute ? command.x : currentX + command.x) : currentX;
  targetY = command.hasY ? (modal.absolute ? command.y : currentY + command.y) : currentY;
  if (!isfinite(targetX) || !isfinite(targetY)) return Error::BadNumber;
  if (targetX < 0.0f || targetY < 0.0f || targetX > machine.maximumX || targetY > machine.maximumY) {
    return Error::OutOfRange;
  }
  return Error::None;
}

inline int32_t mmToSteps(float mm, float stepsPerMm) { return static_cast<int32_t>(lroundf(mm * stepsPerMm)); }

// Bresenham line in step space: every call to stepLine() advances the longer axis by one step
// and tells whether the shorter axis steps too, so both axes arrive together.
struct LinePlan {
  int32_t stepsX;       // absolute step counts of the segment
  int32_t stepsY;
  int8_t signX;
  int8_t signY;
  int32_t total;        // steps of the longer axis
  int32_t done;
  int32_t error;
};

inline LinePlan planLine(int32_t fromX, int32_t fromY, int32_t toX, int32_t toY) {
  LinePlan plan{};
  plan.stepsX = labs(toX - fromX);
  plan.stepsY = labs(toY - fromY);
  plan.signX = toX >= fromX ? 1 : -1;
  plan.signY = toY >= fromY ? 1 : -1;
  plan.total = plan.stepsX > plan.stepsY ? plan.stepsX : plan.stepsY;
  plan.done = 0;
  plan.error = plan.total / 2;
  return plan;
}

inline bool stepLine(LinePlan& plan, bool& stepX, bool& stepY) {
  if (plan.done >= plan.total) return false;
  const bool xIsLong = plan.stepsX >= plan.stepsY;
  const int32_t shortSteps = xIsLong ? plan.stepsY : plan.stepsX;
  plan.error -= shortSteps;
  const bool shortStep = plan.error < 0;
  if (shortStep) plan.error += plan.total;
  stepX = xIsLong ? true : shortStep;
  stepY = xIsLong ? shortStep : true;
  ++plan.done;
  return true;
}

// Step rate of the longer axis for a feed along the real path, in steps per second.
inline float cruiseRate(const LinePlan& plan, float feedMmPerMin, float stepsPerMm) {
  const float length = sqrtf(static_cast<float>(plan.stepsX) * plan.stepsX + static_cast<float>(plan.stepsY) * plan.stepsY);
  if (length <= 0.0f) return 0.0f;
  return feedMmPerMin / 60.0f * stepsPerMm * plan.total / length;
}

// Trapezoid ramp: accelerate from `startRate`, cruise, decelerate symmetrically. Returns the pause before step `index`.
inline uint32_t stepIntervalUs(int32_t index, int32_t total, float cruise, float startRate, float acceleration) {
  const int32_t fromEnd = total - 1 - index;
  const int32_t rampIndex = index < fromEnd ? index : fromEnd;
  float rate = sqrtf(startRate * startRate + 2.0f * acceleration * rampIndex);
  if (rate > cruise) rate = cruise;
  if (rate < 1.0f) rate = 1.0f;
  return static_cast<uint32_t>(1000000.0f / rate);
}

}  // namespace plotter
