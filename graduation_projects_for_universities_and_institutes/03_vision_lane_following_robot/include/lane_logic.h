// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure lane logic shared by both boards: the camera node finds the lane and builds a frame,
// the motor controller checks the frame and steers. No pin or camera access here, so the same
// code runs in test/test_lane_logic.cpp on a computer.
#pragma once

#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace lane {

// ---------------------------------------------------------------- image side (camera node)

struct RowResult {
  bool valid;      // both lane lines found in this row
  int16_t centre;  // column of the lane centre
};

// One image row of a dark road with two bright lane lines. Starting at the middle column the
// row is searched to the left and to the right for the first pixel brighter than the threshold.
// The threshold sits half way between the darkest and the brightest pixel of the row; a row
// with too little contrast is rejected instead of guessed.
inline RowResult scanRow(const uint8_t* row, int16_t width, uint8_t minimumContrast) {
  uint8_t darkest = 255;
  uint8_t brightest = 0;
  for (int16_t x = 0; x < width; ++x) {
    if (row[x] < darkest) darkest = row[x];
    if (row[x] > brightest) brightest = row[x];
  }
  if (brightest - darkest < minimumContrast) return {false, 0};
  const uint8_t threshold = static_cast<uint8_t>((darkest + brightest) / 2);
  const int16_t middle = width / 2;
  if (row[middle] > threshold) return {false, 0};   // The middle of the lane must be road, not a line.
  int16_t left = -1;
  int16_t right = -1;
  for (int16_t x = middle; x >= 0; --x) {
    if (row[x] > threshold) { left = x; break; }
  }
  for (int16_t x = middle; x < width; ++x) {
    if (row[x] > threshold) { right = x; break; }
  }
  if (left < 0 || right < 0) return {false, 0};
  return {true, static_cast<int16_t>((left + right) / 2)};
}

struct LaneEstimate {
  int16_t offset;      // -1000 (lane centre at the left image edge) .. +1000 (right edge), 0 = centred
  uint8_t confidence;  // percent of scanned rows in which both lines were found
};

// Scans `rowCount` evenly spaced rows between firstRow and lastRow of a grayscale image.
inline LaneEstimate estimateLane(const uint8_t* image, int16_t width, int16_t firstRow, int16_t lastRow,
                                 uint8_t rowCount, uint8_t minimumContrast) {
  int32_t sum = 0;
  uint8_t found = 0;
  for (uint8_t i = 0; i < rowCount; ++i) {
    const int16_t y = static_cast<int16_t>(firstRow + (lastRow - firstRow) * i / (rowCount > 1 ? rowCount - 1 : 1));
    const RowResult result = scanRow(image + static_cast<size_t>(y) * width, width, minimumContrast);
    if (result.valid) {
      sum += result.centre;
      ++found;
    }
  }
  if (found == 0) return {0, 0};
  const int32_t centre = sum / found;
  const int32_t half = width / 2;
  return {static_cast<int16_t>((centre - half) * 1000 / half), static_cast<uint8_t>(found * 100 / rowCount)};
}

// ---------------------------------------------------------------- link (both boards)
// Frame: $L,<sequence>,<offset>,<confidence>*<two hex digits>\n
// The checksum is the XOR of every character between '$' and '*'.

struct Frame {
  uint16_t sequence;
  int16_t offset;
  uint8_t confidence;
};

inline uint8_t checksum(const char* text, size_t length) {
  uint8_t value = 0;
  for (size_t i = 0; i < length; ++i) value ^= static_cast<uint8_t>(text[i]);
  return value;
}

inline int formatFrame(char* out, size_t size, const Frame& frame) {
  char body[32];
  const int length = snprintf(body, sizeof(body), "L,%u,%d,%u", static_cast<unsigned>(frame.sequence),
                              static_cast<int>(frame.offset), static_cast<unsigned>(frame.confidence));
  return snprintf(out, size, "$%s*%02X\n", body, static_cast<unsigned>(checksum(body, static_cast<size_t>(length))));
}

// Accepts only a complete frame with a correct checksum and values inside their ranges.
inline bool parseFrame(const char* line, Frame& frame) {
  if (line[0] != '$' || line[1] != 'L' || line[2] != ',') return false;
  const char* star = strchr(line, '*');
  if (star == nullptr || strlen(star) < 3) return false;
  const uint8_t expected = static_cast<uint8_t>(strtoul(star + 1, nullptr, 16));
  if (checksum(line + 1, static_cast<size_t>(star - line - 1)) != expected) return false;
  unsigned sequence = 0;
  int offset = 0;
  unsigned confidence = 0;
  if (sscanf(line, "$L,%u,%d,%u", &sequence, &offset, &confidence) != 3) return false;
  if (sequence > 65535U || offset < -1000 || offset > 1000 || confidence > 100U) return false;
  frame = {static_cast<uint16_t>(sequence), static_cast<int16_t>(offset), static_cast<uint8_t>(confidence)};
  return true;
}

// ---------------------------------------------------------------- control side (motor controller)

struct Speeds {
  int16_t left;
  int16_t right;
};

inline int16_t clampSpeed(float value, int16_t maximumSpeed) {
  if (value < 0.0f) return 0;
  if (value > maximumSpeed) return maximumSpeed;
  return static_cast<int16_t>(value);
}

// PD steering on the lane offset. A lane centre to the right (positive offset) speeds up the left wheel.
inline Speeds steer(int16_t offset, int16_t previousOffset, float kp, float kd, int16_t baseSpeed, int16_t maximumSpeed) {
  const float correction = kp * offset + kd * (offset - previousOffset);
  return {clampSpeed(baseSpeed + correction, maximumSpeed), clampSpeed(baseSpeed - correction, maximumSpeed)};
}

// The robot may move only while frames are fresh and confident.
struct LaneWatch {
  uint32_t lastFrameMs = 0;
  uint8_t weakFrames = 0;
  bool everSeen = false;

  void accept(const Frame& frame, uint32_t nowMs, uint8_t minimumConfidence) {
    lastFrameMs = nowMs;
    everSeen = true;
    if (frame.confidence < minimumConfidence) {
      if (weakFrames < 255) ++weakFrames;
    } else {
      weakFrames = 0;
    }
  }

  bool trusted(uint32_t nowMs, uint32_t staleAfterMs, uint8_t maximumWeakFrames) const {
    return everSeen && (nowMs - lastFrameMs) <= staleAfterMs && weakFrames < maximumWeakFrames;
  }
};

}  // namespace lane
