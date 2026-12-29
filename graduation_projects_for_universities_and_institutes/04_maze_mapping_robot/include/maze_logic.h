// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pure maze logic: the wall map, the flood-fill distances and the choice of the next step.
// No pin access, so the same code runs on the robot and in test/test_maze_logic.cpp.
#pragma once

#include <stdint.h>
#include <string.h>

namespace maze {

constexpr int8_t SIZE = 6;                  // The maze is SIZE x SIZE cells. Cell (0,0) is the start corner.
constexpr uint8_t UNREACHABLE = 255;

enum Heading : uint8_t { North = 0, East = 1, South = 2, West = 3 };

constexpr int8_t DX[4] = {0, 1, 0, -1};     // Step in x for each heading.
constexpr int8_t DY[4] = {1, 0, -1, 0};     // Step in y for each heading.

struct Map {
  uint8_t walls[SIZE][SIZE];                // Bit h set: a wall was seen on side h of the cell.
  uint8_t known[SIZE][SIZE];                // Bit h set: side h of the cell was observed.
  bool visited[SIZE][SIZE];
};

inline bool inside(int8_t x, int8_t y) { return x >= 0 && y >= 0 && x < SIZE && y < SIZE; }

inline Heading turned(Heading heading, int8_t quarterTurnsRight) {
  return static_cast<Heading>((heading + 4 + (quarterTurnsRight % 4)) % 4);
}

// Record one side of a cell, and the same wall seen from the neighbouring cell.
inline void setWall(Map& map, int8_t x, int8_t y, Heading side, bool present) {
  if (!inside(x, y)) return;
  const uint8_t bit = static_cast<uint8_t>(1U << side);
  map.known[x][y] |= bit;
  if (present) map.walls[x][y] |= bit; else map.walls[x][y] &= static_cast<uint8_t>(~bit);
  const int8_t nx = static_cast<int8_t>(x + DX[side]);
  const int8_t ny = static_cast<int8_t>(y + DY[side]);
  if (inside(nx, ny)) {
    const uint8_t opposite = static_cast<uint8_t>(1U << turned(side, 2));
    map.known[nx][ny] |= opposite;
    if (present) map.walls[nx][ny] |= opposite; else map.walls[nx][ny] &= static_cast<uint8_t>(~opposite);
  }
}

// Empty map with the outer border closed. Unknown inner sides count as open until seen.
inline void reset(Map& map) {
  memset(&map, 0, sizeof(map));
  for (int8_t i = 0; i < SIZE; ++i) {
    setWall(map, i, 0, South, true);
    setWall(map, i, SIZE - 1, North, true);
    setWall(map, 0, i, West, true);
    setWall(map, SIZE - 1, i, East, true);
  }
}

inline bool wallAt(const Map& map, int8_t x, int8_t y, Heading side) {
  return (map.walls[x][y] & (1U << side)) != 0;
}

// What the three sensors saw from cell (x,y) while facing `heading`.
inline void observe(Map& map, int8_t x, int8_t y, Heading heading, bool front, bool left, bool right) {
  map.visited[x][y] = true;
  setWall(map, x, y, heading, front);
  setWall(map, x, y, turned(heading, -1), left);
  setWall(map, x, y, turned(heading, 1), right);
}

// Flood fill: number of steps from every cell to the goal through sides without a known wall.
inline void flood(const Map& map, int8_t goalX, int8_t goalY, uint8_t distance[SIZE][SIZE]) {
  memset(distance, UNREACHABLE, static_cast<size_t>(SIZE) * SIZE);
  int8_t queueX[SIZE * SIZE];
  int8_t queueY[SIZE * SIZE];
  uint8_t head = 0;
  uint8_t tail = 0;
  distance[goalX][goalY] = 0;
  queueX[tail] = goalX;
  queueY[tail++] = goalY;
  while (head < tail) {
    const int8_t x = queueX[head];
    const int8_t y = queueY[head++];
    for (uint8_t side = 0; side < 4; ++side) {
      const int8_t nx = static_cast<int8_t>(x + DX[side]);
      const int8_t ny = static_cast<int8_t>(y + DY[side]);
      if (!inside(nx, ny) || wallAt(map, x, y, static_cast<Heading>(side))) continue;
      if (distance[nx][ny] != UNREACHABLE) continue;
      distance[nx][ny] = static_cast<uint8_t>(distance[x][y] + 1);
      queueX[tail] = nx;
      queueY[tail++] = ny;
    }
  }
}

struct Step {
  bool possible;      // false: the goal cannot be reached with what is known
  Heading heading;    // direction of the neighbouring cell to enter next
};

// Enter the open neighbour that is one step closer to the goal; keep the current heading when it is one of them.
inline Step nextStep(const Map& map, const uint8_t distance[SIZE][SIZE], int8_t x, int8_t y, Heading current) {
  const uint8_t here = distance[x][y];
  if (here == UNREACHABLE || here == 0) return {false, current};
  const Heading order[4] = {current, turned(current, 1), turned(current, -1), turned(current, 2)};
  for (const Heading side : order) {
    const int8_t nx = static_cast<int8_t>(x + DX[side]);
    const int8_t ny = static_cast<int8_t>(y + DY[side]);
    if (!inside(nx, ny) || wallAt(map, x, y, side)) continue;
    if (distance[nx][ny] == here - 1) return {true, side};
  }
  return {false, current};
}

// Quarter turns to the right (1), to the left (-1), about (2) or none (0) to face `target`.
inline int8_t quarterTurns(Heading current, Heading target) {
  const int8_t difference = static_cast<int8_t>((target + 4 - current) % 4);
  return difference == 3 ? -1 : difference;
}

}  // namespace maze
