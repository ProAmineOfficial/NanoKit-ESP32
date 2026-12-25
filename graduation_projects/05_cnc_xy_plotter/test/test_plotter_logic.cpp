// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/plotter_logic.h. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_plotter_logic.cpp -o test_plotter_logic && ./test_plotter_logic
#include <cmath>
#include <cstdio>
#include <cstdlib>

#include "plotter_logic.h"

using namespace plotter;

static int failures = 0;

#define CHECK(condition)                                                      \
  do {                                                                        \
    if (!(condition)) {                                                       \
      std::printf("FAIL line %d: %s\n", __LINE__, #condition);                \
      ++failures;                                                             \
    }                                                                         \
  } while (0)

int main() {
  const Machine machine = {80.0f, 200.0f, 150.0f, 3000.0f};
  Modal modal;
  Command command;

  // Motion words, coordinates, feed and comments.
  CHECK(parseLine("G1 X10.5 Y-2 F1200 ; draw", modal, machine, command) == Error::None);
  CHECK(command.kind == Kind::Move && command.hasX && command.hasY && !command.rapid);
  CHECK(std::fabs(command.x - 10.5f) < 1e-4f && std::fabs(command.y + 2.0f) < 1e-4f && modal.feed == 1200.0f);
  CHECK(parseLine("x20 (modal move)", modal, machine, command) == Error::None);
  CHECK(command.kind == Kind::Move && !command.rapid && command.hasX && !command.hasY);   // G1 stays active.
  CHECK(parseLine("G0 X0 Y0", modal, machine, command) == Error::None && command.rapid);
  CHECK(parseLine("G1", modal, machine, command) == Error::None && command.kind == Kind::Nothing);
  CHECK(parseLine("   ; only a comment", modal, machine, command) == Error::None && command.kind == Kind::Nothing);

  // Other commands.
  CHECK(parseLine("G28", modal, machine, command) == Error::None && command.kind == Kind::Home);
  CHECK(parseLine("M3", modal, machine, command) == Error::None && command.kind == Kind::PenDown);
  CHECK(parseLine("M5", modal, machine, command) == Error::None && command.kind == Kind::PenUp);
  CHECK(parseLine("M114", modal, machine, command) == Error::None && command.kind == Kind::Report);
  CHECK(parseLine("G91", modal, machine, command) == Error::None && !modal.absolute);
  CHECK(parseLine("G90", modal, machine, command) == Error::None && modal.absolute);

  // Refused lines: unknown words, missing numbers, feeds outside the limits.
  CHECK(parseLine("G2 X1 Y1 I1", modal, machine, command) == Error::Unsupported);
  CHECK(parseLine("M106", modal, machine, command) == Error::Unsupported);
  CHECK(parseLine("Z5", modal, machine, command) == Error::Unsupported);
  CHECK(parseLine("G1 X", modal, machine, command) == Error::BadNumber);
  CHECK(parseLine("G1 X5 F0", modal, machine, command) == Error::OutOfRange);
  CHECK(parseLine("G1 X5 F99999", modal, machine, command) == Error::OutOfRange);

  // Targets: absolute, relative, and the travel limits.
  float tx = 0.0f;
  float ty = 0.0f;
  parseLine("G1 X50 Y40", modal, machine, command);
  CHECK(resolveTarget(command, modal, machine, 10, 10, tx, ty) == Error::None && tx == 50 && ty == 40);
  parseLine("G91", modal, machine, command);
  parseLine("G1 X5", modal, machine, command);
  CHECK(resolveTarget(command, modal, machine, 10, 10, tx, ty) == Error::None && tx == 15 && ty == 10);
  parseLine("G1 X-20", modal, machine, command);
  CHECK(resolveTarget(command, modal, machine, 10, 10, tx, ty) == Error::OutOfRange);
  parseLine("G90", modal, machine, command);
  parseLine("G1 X200.1", modal, machine, command);
  CHECK(resolveTarget(command, modal, machine, 10, 10, tx, ty) == Error::OutOfRange);

  // Bresenham: both axes arrive exactly, in any direction, and the short axis is spread evenly.
  const int32_t targets[][2] = {{800, 300}, {-300, 800}, {500, -500}, {0, 250}, {-640, 0}, {1, 1000}};
  for (const auto& target : targets) {
    LinePlan plan = planLine(0, 0, target[0], target[1]);
    int32_t x = 0;
    int32_t y = 0;
    bool stepX = false;
    bool stepY = false;
    int32_t count = 0;
    double worst = 0.0;
    while (stepLine(plan, stepX, stepY)) {
      if (stepX) x += plan.signX;
      if (stepY) y += plan.signY;
      ++count;
      // Distance of the reached point from the ideal line, in steps.
      const double length = std::sqrt(static_cast<double>(target[0]) * target[0] + static_cast<double>(target[1]) * target[1]);
      const double off = std::fabs(static_cast<double>(target[1]) * x - static_cast<double>(target[0]) * y) / length;
      if (off > worst) worst = off;
    }
    CHECK(x == target[0] && y == target[1]);
    CHECK(count == plan.total);
    CHECK(worst <= 0.71);                       // Never more than about half a step diagonal from the line.
  }

  // Feed along the path: a 45 degree line needs fewer steps per second on each axis than a straight one.
  LinePlan straight = planLine(0, 0, 8000, 0);
  LinePlan diagonal = planLine(0, 0, 8000, 8000);
  CHECK(std::fabs(cruiseRate(straight, 600.0f, 80.0f) - 800.0f) < 0.5f);
  CHECK(std::fabs(cruiseRate(diagonal, 600.0f, 80.0f) - 800.0f / std::sqrt(2.0f)) < 0.5f);

  // Ramp: slow at both ends, never faster than cruise, symmetric.
  CHECK(stepIntervalUs(0, 1000, 800.0f, 200.0f, 4000.0f) == 5000);
  CHECK(stepIntervalUs(999, 1000, 800.0f, 200.0f, 4000.0f) == 5000);
  CHECK(stepIntervalUs(500, 1000, 800.0f, 200.0f, 4000.0f) == 1250);
  CHECK(stepIntervalUs(10, 1000, 800.0f, 200.0f, 4000.0f) == stepIntervalUs(989, 1000, 800.0f, 200.0f, 4000.0f));
  CHECK(mmToSteps(12.5f, 80.0f) == 1000);

  if (failures == 0) std::printf("test_plotter_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
