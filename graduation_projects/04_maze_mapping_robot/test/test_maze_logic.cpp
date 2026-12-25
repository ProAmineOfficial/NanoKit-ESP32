// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/maze_logic.h: a simulated robot explores a known maze with the same
// functions the firmware uses. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_maze_logic.cpp -o test_maze_logic && ./test_maze_logic
#include <cstdio>
#include <cstdlib>

#include "maze_logic.h"

using namespace maze;

static int failures = 0;

#define CHECK(condition)                                                      \
  do {                                                                        \
    if (!(condition)) {                                                       \
      std::printf("FAIL line %d: %s\n", __LINE__, #condition);                \
      ++failures;                                                             \
    }                                                                         \
  } while (0)

// Walk from (startX,startY) to (goalX,goalY) reading walls from `truth`; returns the number of cells entered, or -1.
static int run(const Map& truth, Map& learned, int8_t startX, int8_t startY, int8_t goalX, int8_t goalY) {
  int8_t x = startX;
  int8_t y = startY;
  Heading heading = North;
  uint8_t distance[SIZE][SIZE];
  for (int steps = 0; steps < 200; ++steps) {
    observe(learned, x, y, heading, wallAt(truth, x, y, heading), wallAt(truth, x, y, turned(heading, -1)),
            wallAt(truth, x, y, turned(heading, 1)));
    if (x == goalX && y == goalY) return steps;
    flood(learned, goalX, goalY, distance);
    const Step step = nextStep(learned, distance, x, y, heading);
    if (!step.possible) return -1;
    if (wallAt(truth, x, y, step.heading)) return -2;      // The planner must never drive through a real wall.
    heading = step.heading;
    x = static_cast<int8_t>(x + DX[heading]);
    y = static_cast<int8_t>(y + DY[heading]);
  }
  return -3;
}

int main() {
  // Headings and turns.
  CHECK(turned(North, 1) == East && turned(North, -1) == West && turned(West, 1) == North && turned(East, 2) == West);
  CHECK(quarterTurns(North, East) == 1 && quarterTurns(North, West) == -1 && quarterTurns(North, South) == 2);
  CHECK(quarterTurns(West, North) == 1 && quarterTurns(East, East) == 0);

  // A wall is stored on both of its sides, and the border is closed after reset.
  Map map;
  reset(map);
  CHECK(wallAt(map, 0, 0, South) && wallAt(map, 0, 0, West) && wallAt(map, SIZE - 1, SIZE - 1, North));
  setWall(map, 2, 2, East, true);
  CHECK(wallAt(map, 2, 2, East) && wallAt(map, 3, 2, West));
  setWall(map, 2, 2, East, false);
  CHECK(!wallAt(map, 2, 2, East) && !wallAt(map, 3, 2, West));

  // In an empty maze the flood-fill distance is the Manhattan distance.
  uint8_t distance[SIZE][SIZE];
  flood(map, SIZE - 1, SIZE - 1, distance);
  CHECK(distance[0][0] == 2 * (SIZE - 1) && distance[SIZE - 1][SIZE - 1] == 0 && distance[SIZE - 1][0] == SIZE - 1);

  // A maze with a long wall and a dead end: exploring reaches the goal, and the second run is not longer.
  Map truth;
  reset(truth);
  for (int8_t x = 0; x < SIZE - 1; ++x) setWall(truth, x, 1, North, true);   // Row 1 is closed above, except at the right end.
  setWall(truth, 2, 0, East, true);                                          // A wall that makes a dead end in the bottom row.
  for (int8_t x = 1; x < SIZE; ++x) setWall(truth, x, 3, North, true);       // Row 3 is closed above, except at the left end.
  Map learned;
  reset(learned);
  const int first = run(truth, learned, 0, 0, SIZE - 1, SIZE - 1);
  CHECK(first > 0);
  const int back = run(truth, learned, SIZE - 1, SIZE - 1, 0, 0);
  CHECK(back > 0);
  const int second = run(truth, learned, 0, 0, SIZE - 1, SIZE - 1);
  CHECK(second > 0 && second <= first);
  flood(truth, SIZE - 1, SIZE - 1, distance);
  CHECK(second >= distance[0][0]);                // No run can beat the true shortest route.
  std::printf("first run %d cells, return %d, second run %d, true shortest %d\n", first, back, second, distance[0][0]);

  // A goal closed on all sides is reported as unreachable instead of driven at.
  Map closed;
  reset(closed);
  setWall(closed, SIZE - 1, SIZE - 1, South, true);
  setWall(closed, SIZE - 1, SIZE - 1, West, true);
  Map learnedClosed;
  reset(learnedClosed);
  CHECK(run(closed, learnedClosed, 0, 0, SIZE - 1, SIZE - 1) == -1);

  if (failures == 0) std::printf("test_maze_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
