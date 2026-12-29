// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar
// SPDX-License-Identifier: AGPL-3.0-only
//
// Optional. Without this file the board creates its own Wi-Fi network (see AP_SSID in src/main.cpp).
// To join your home router instead:
//   1. copy this file to include/secrets.h   (that name is ignored by Git, so it is never uploaded),
//   2. write your network name and password below,
//   3. build and upload again.
// If the router cannot be reached within 15 seconds, the board falls back to its own network.
#pragma once

#define HOME_WIFI_SSID "your-network-name"
#define HOME_WIFI_PASSWORD "your-network-password"
