// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Camera-Based Autonomous Lane-Following Robot - vision node on an ESP32-CAM board (AI-Thinker pin map).
// It takes small grayscale pictures, finds the lane centre and sends one text frame per picture to the
// NanoKit motor controller. It has no access to the motors.
// Status: compiles; the lane logic is tested on a computer; NOT yet tested with a camera.
#include <Arduino.h>

#include "camera_pins.h"
#include "esp_camera.h"
#include "lane_logic.h"

namespace {

constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t LINK_BAUD = 115200;
constexpr int16_t IMAGE_WIDTH = 160;            // FRAMESIZE_QQVGA is 160 x 120 pixels.
constexpr int16_t IMAGE_HEIGHT = 120;
constexpr int16_t FIRST_ROW = 70;               // Only the lower part of the picture shows the road just ahead.
constexpr int16_t LAST_ROW = 110;
constexpr uint8_t ROW_COUNT = 8;
constexpr uint8_t MINIMUM_CONTRAST = 40;        // Gray levels between road and line; measure it on your track.
constexpr uint32_t REPORT_PERIOD_MS = 1000;

uint16_t sequence = 0;
uint32_t framesThisPeriod = 0;
uint32_t lastReportMs = 0;
bool cameraReady = false;

bool startCamera() {
  camera_config_t config = {};
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = camera_pins::Y2;
  config.pin_d1 = camera_pins::Y3;
  config.pin_d2 = camera_pins::Y4;
  config.pin_d3 = camera_pins::Y5;
  config.pin_d4 = camera_pins::Y6;
  config.pin_d5 = camera_pins::Y7;
  config.pin_d6 = camera_pins::Y8;
  config.pin_d7 = camera_pins::Y9;
  config.pin_xclk = camera_pins::XCLK;
  config.pin_pclk = camera_pins::PCLK;
  config.pin_vsync = camera_pins::VSYNC;
  config.pin_href = camera_pins::HREF;
  config.pin_sccb_sda = camera_pins::SIOD;
  config.pin_sccb_scl = camera_pins::SIOC;
  config.pin_pwdn = camera_pins::PWDN;
  config.pin_reset = camera_pins::RESET;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_GRAYSCALE;    // One byte per pixel: no JPEG decoding needed.
  config.frame_size = FRAMESIZE_QQVGA;
  config.fb_count = 1;
  config.fb_location = CAMERA_FB_IN_DRAM;       // 19 200 bytes fit in normal RAM, so PSRAM is not required.
  config.grab_mode = CAMERA_GRAB_LATEST;        // Always work on the newest picture, never on a queued one.
  const esp_err_t result = esp_camera_init(&config);
  if (result != ESP_OK) {
    Serial.printf("[FAULT] camera init failed: 0x%x\n", static_cast<unsigned>(result));
    return false;
  }
  return true;
}

}  // namespace

void setup() {
  Serial.begin(SERIAL_BAUD);                                        // Debug text over the USB adapter.
  Serial1.begin(LINK_BAUD, SERIAL_8N1, -1, camera_pins::LINK_TX);   // Transmit only, to the motor controller.
  Serial.println("\nNanoKit Camera-Based Lane-Following Robot - vision node");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  cameraReady = startCamera();
}

void loop() {
  if (!cameraReady) {               // Without a camera the node stays silent, so the controller sees a stale link and stops.
    delay(1000);
    return;
  }
  camera_fb_t* picture = esp_camera_fb_get();
  if (picture == nullptr) {
    Serial.println("[WARN] no picture");
    return;
  }

  lane::LaneEstimate estimate{0, 0};
  if (picture->width == IMAGE_WIDTH && picture->height == IMAGE_HEIGHT) {
    estimate = lane::estimateLane(picture->buf, IMAGE_WIDTH, FIRST_ROW, LAST_ROW, ROW_COUNT, MINIMUM_CONTRAST);
  }
  esp_camera_fb_return(picture);    // Give the buffer back before doing anything slow.

  char text[40];
  lane::formatFrame(text, sizeof(text), {sequence++, estimate.offset, estimate.confidence});
  Serial1.print(text);
  ++framesThisPeriod;

  const uint32_t now = millis();
  if (now - lastReportMs >= REPORT_PERIOD_MS) {
    Serial.printf("[VISION] %lu frames/s offset=%d confidence=%u\n", static_cast<unsigned long>(framesThisPeriod),
                  estimate.offset, estimate.confidence);
    framesThisPeriod = 0;
    lastReportMs = now;
  }
}
