// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Computer test of include/lane_logic.h. Run from the project folder:
//   g++ -std=c++17 -Wall -Wextra -Iinclude test/test_lane_logic.cpp -o test_lane_logic && ./test_lane_logic
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

#include "lane_logic.h"

using namespace lane;

static int failures = 0;

#define CHECK(condition)                                                      \
  do {                                                                        \
    if (!(condition)) {                                                       \
      std::printf("FAIL line %d: %s\n", __LINE__, #condition);                \
      ++failures;                                                             \
    }                                                                         \
  } while (0)

// A synthetic 160 x 120 picture: dark road (40) with two bright lines (220), three pixels wide.
static std::vector<uint8_t> picture(int leftLine, int rightLine) {
  std::vector<uint8_t> image(160 * 120, 40);
  for (int y = 0; y < 120; ++y) {
    for (int w = 0; w < 3; ++w) {
      if (leftLine >= 0) image[y * 160 + leftLine + w] = 220;
      if (rightLine >= 0) image[y * 160 + rightLine + w] = 220;
    }
  }
  return image;
}

int main() {
  // Lane centred: lines at 40 and 118 give inner edges 42 and 118, centre 80.
  auto image = picture(40, 118);
  RowResult row = scanRow(image.data() + 90 * 160, 160, 40);
  CHECK(row.valid && row.centre == 80);
  LaneEstimate estimate = estimateLane(image.data(), 160, 70, 110, 8, 40);
  CHECK(estimate.offset == 0 && estimate.confidence == 100);

  // Lane shifted to the right by 20 pixels: offset = 20 / 80 * 1000 = 250.
  image = picture(60, 138);
  estimate = estimateLane(image.data(), 160, 70, 110, 8, 40);
  CHECK(estimate.offset == 250 && estimate.confidence == 100);

  // One line missing, an empty road, and a line under the middle column are all rejected, not guessed.
  image = picture(40, -1);
  CHECK(estimateLane(image.data(), 160, 70, 110, 8, 40).confidence == 0);
  image = picture(-1, -1);
  CHECK(estimateLane(image.data(), 160, 70, 110, 8, 40).confidence == 0);
  image = picture(79, 140);
  CHECK(!scanRow(image.data(), 160, 40).valid);

  // Frames survive a round trip and are rejected when damaged or out of range.
  char text[40];
  formatFrame(text, sizeof(text), {1234, -250, 87});
  text[std::strlen(text) - 1] = '\0';            // The receiver strips the line feed.
  Frame frame{};
  CHECK(parseFrame(text, frame));
  CHECK(frame.sequence == 1234 && frame.offset == -250 && frame.confidence == 87);
  text[5] = text[5] == '9' ? '8' : '9';          // Flip one digit: the checksum no longer matches.
  CHECK(!parseFrame(text, frame));
  CHECK(!parseFrame("$L,1,2000,90*00", frame));
  CHECK(!parseFrame("garbage", frame));
  CHECK(!parseFrame("$L,1,0,90", frame));

  // Steering: centred goes straight; lane to the right speeds up the left wheel; outputs are clamped.
  Speeds speeds = steer(0, 0, 0.09f, 0.2f, 110, 220);
  CHECK(speeds.left == 110 && speeds.right == 110);
  speeds = steer(500, 500, 0.09f, 0.2f, 110, 220);
  CHECK(speeds.left == 155 && speeds.right == 65);
  speeds = steer(1000, -1000, 0.09f, 0.2f, 110, 220);
  CHECK(speeds.left == 220 && speeds.right == 0);

  // The watch refuses before the first frame, after a stale link and after too many weak frames.
  LaneWatch watch;
  CHECK(!watch.trusted(100, 250, 5));
  watch.accept({1, 0, 90}, 1000, 50);
  CHECK(watch.trusted(1100, 250, 5));
  CHECK(!watch.trusted(1300, 250, 5));
  for (int i = 0; i < 5; ++i) watch.accept({2, 0, 20}, 2000, 50);
  CHECK(!watch.trusted(2010, 250, 5));
  watch.accept({3, 0, 90}, 2100, 50);
  CHECK(watch.trusted(2110, 250, 5));

  if (failures == 0) std::printf("test_lane_logic: all checks passed\n");
  return failures == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
