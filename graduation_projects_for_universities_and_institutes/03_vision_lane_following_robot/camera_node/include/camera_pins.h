// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Pin map of the AI-Thinker ESP32-CAM board with its OV2640 camera. These are pins of the camera
// board, NOT NanoKit header pins. Check them against the board you actually have.
#pragma once

namespace camera_pins {

constexpr int PWDN = 32;
constexpr int RESET = -1;     // Not wired on this board.
constexpr int XCLK = 0;
constexpr int SIOD = 26;
constexpr int SIOC = 27;
constexpr int Y9 = 35;
constexpr int Y8 = 34;
constexpr int Y7 = 39;
constexpr int Y6 = 36;
constexpr int Y5 = 21;
constexpr int Y4 = 19;
constexpr int Y3 = 18;
constexpr int Y2 = 5;
constexpr int VSYNC = 25;
constexpr int HREF = 23;
constexpr int PCLK = 22;
constexpr int LINK_TX = 14;   // Free while the microSD slot is unused; wired to Pin 40 / GPIO16 of the NanoKit.

}  // namespace camera_pins
