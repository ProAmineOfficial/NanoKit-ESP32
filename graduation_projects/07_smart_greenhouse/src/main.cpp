// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Smart Greenhouse and Irrigation System - reference firmware for NanoKit Integrated ESP32.
// Status: compiles; the control logic is tested on a computer; NOT yet tested on hardware.
#include <Arduino.h>
#include <Preferences.h>
#include <Wire.h>

#include "irrigation_logic.h"
#include "web_files.h"

namespace {

using namespace irrigation;

constexpr uint8_t I2C_SDA_PIN = 21;        // NanoKit Pin 23, GPIO21. I2C0 data to the SHT31.
constexpr uint8_t I2C_SCL_PIN = 22;        // NanoKit Pin 18, GPIO22. I2C0 clock to the SHT31.
constexpr uint8_t SOIL_PIN = 34;           // NanoKit Pin 2, GPIO34. ADC1 input of the soil probe.
constexpr uint8_t TANK_SWITCH_PIN = 32;    // NanoKit Pin 7, GPIO32. Float switch to GND, LOW = water present.
constexpr uint8_t PUMP_PIN = 26;           // NanoKit Pin 37, GPIO26. HIGH switches the pump MOSFET on.
constexpr uint8_t STATUS_LED_PIN = 2;      // NanoKit Pin 17, GPIO2. Onboard LED is on while the pump runs.

constexpr uint8_t SHT31_ADDRESS = 0x44;
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t SAMPLE_PERIOD_MS = 2000;
constexpr uint32_t CONTROL_PERIOD_MS = 250;
constexpr char AP_NAME[] = "NanoKit-Greenhouse";   // Network the board creates.
constexpr char AP_PASSWORD[] = "nanokit-lab";      // WPA2 needs 8 characters or more. Change it before real use.

WebServer server(80);
Preferences store;
Controller controller;
Settings settings = {35.0f, 55.0f, 20000, 120000};   // start %, stop %, longest run, shortest rest
SoilCalibration soilCalibration = {2800, 1300};      // Starting values; calibrate your own probe from the web page.
bool filesReady = false;
bool automatic = true;
bool manualRequest = false;
bool airValid = false;
bool soilValid = false;
bool waterAvailable = false;
float temperatureC = 0.0f;
float humidityPercent = 0.0f;
float moisture = 0.0f;
uint16_t soilRaw = 0;
uint32_t lastSampleMs = 0;
uint32_t lastControlMs = 0;

// One single-shot measurement of the SHT31. Returns false on a bus error or a wrong checksum.
bool readAir() {
  Wire.beginTransmission(SHT31_ADDRESS);
  Wire.write(0x24);                         // Single shot, high repeatability, no clock stretching.
  Wire.write(0x00);
  if (Wire.endTransmission() != 0) return false;
  delay(16);                                // The measurement takes up to 15 ms.
  uint8_t data[6];
  if (Wire.requestFrom(SHT31_ADDRESS, static_cast<uint8_t>(6)) != 6) return false;
  for (uint8_t& value : data) value = static_cast<uint8_t>(Wire.read());
  if (shtCrc(data, 2) != data[2] || shtCrc(data + 3, 2) != data[5]) return false;
  temperatureC = shtTemperatureC(static_cast<uint16_t>((data[0] << 8) | data[1]));
  humidityPercent = shtHumidityPercent(static_cast<uint16_t>((data[3] << 8) | data[4]));
  return true;
}

uint16_t readSoilRaw() {
  uint32_t sum = 0;
  for (uint8_t i = 0; i < 16; ++i) sum += analogRead(SOIL_PIN);   // Average 16 samples against ADC noise.
  return static_cast<uint16_t>(sum / 16);
}

void sample() {
  airValid = readAir();
  soilRaw = readSoilRaw();
  soilValid = soilPlausible(soilRaw, soilCalibration);
  moisture = moisturePercent(soilRaw, soilCalibration);
  Serial.printf("[DATA] air=%s %.1f C %.1f %%  soil=%s raw=%u %.0f %%  water=%d pump=%d block=%u\n",
                airValid ? "ok" : "FAULT", temperatureC, humidityPercent, soilValid ? "ok" : "FAULT", soilRaw, moisture,
                waterAvailable ? 1 : 0, controller.pumpOn ? 1 : 0, static_cast<unsigned>(controller.block));
}

void control() {
  waterAvailable = digitalRead(TANK_SWITCH_PIN) == LOW;
  const bool wasOn = controller.pumpOn;
  update(controller, settings, {moisture, soilValid, waterAvailable, automatic, manualRequest}, millis());
  if (wasOn && !controller.pumpOn) manualRequest = false;        // A manual run is one run, not a standing order.
  if (controller.block != Block::None) manualRequest = false;
  digitalWrite(PUMP_PIN, controller.pumpOn ? HIGH : LOW);
  digitalWrite(STATUS_LED_PIN, controller.pumpOn ? HIGH : LOW);
}

void saveSettings() {
  store.putFloat("start", settings.startBelow);
  store.putFloat("stop", settings.stopAbove);
  store.putULong("run", settings.maximumRunMs);
  store.putULong("rest", settings.minimumRestMs);
  store.putUShort("dry", soilCalibration.rawDry);
  store.putUShort("wet", soilCalibration.rawWet);
}

void loadSettings() {
  const Settings loaded = {store.getFloat("start", settings.startBelow), store.getFloat("stop", settings.stopAbove),
                           store.getULong("run", settings.maximumRunMs), store.getULong("rest", settings.minimumRestMs)};
  if (settingsValid(loaded)) settings = loaded;                  // Stored values are checked like new ones.
  soilCalibration.rawDry = store.getUShort("dry", soilCalibration.rawDry);
  soilCalibration.rawWet = store.getUShort("wet", soilCalibration.rawWet);
}

void sendState() {
  String json = "{";
  json += "\"temperature\":" + String(temperatureC, 1) + ",\"humidity\":" + String(humidityPercent, 1);
  json += ",\"airValid\":" + String(airValid ? "true" : "false");
  json += ",\"moisture\":" + String(moisture, 0) + ",\"soilRaw\":" + String(soilRaw);
  json += ",\"soilValid\":" + String(soilValid ? "true" : "false");
  json += ",\"water\":" + String(waterAvailable ? "true" : "false");
  json += ",\"pump\":" + String(controller.pumpOn ? "true" : "false");
  json += ",\"automatic\":" + String(automatic ? "true" : "false");
  json += ",\"block\":" + String(static_cast<unsigned>(controller.block));
  json += ",\"start\":" + String(settings.startBelow, 0) + ",\"stop\":" + String(settings.stopAbove, 0);
  json += ",\"run\":" + String(settings.maximumRunMs / 1000) + ",\"rest\":" + String(settings.minimumRestMs / 1000);
  json += ",\"dry\":" + String(soilCalibration.rawDry) + ",\"wet\":" + String(soilCalibration.rawWet);
  json += ",\"uptime\":" + String(millis() / 1000) + "}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", json);
}

void refuse(const char* reason) { server.send(400, "application/json", String("{\"error\":\"") + reason + "\"}"); }

void routes() {
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/mode", HTTP_POST, []() {
    automatic = server.arg("mode") != "manual";
    manualRequest = false;                                       // Changing the mode never starts the pump by itself.
    sendState();
  });
  server.on("/api/pump", HTTP_POST, []() {
    if (automatic) { refuse("switch to manual mode first"); return; }
    manualRequest = server.arg("on") == "1";
    sendState();
  });
  server.on("/api/settings", HTTP_POST, []() {
    const Settings wanted = {server.arg("start").toFloat(), server.arg("stop").toFloat(),
                             static_cast<uint32_t>(server.arg("run").toInt()) * 1000UL,
                             static_cast<uint32_t>(server.arg("rest").toInt()) * 1000UL};
    if (!settingsValid(wanted)) { refuse("values out of range: stop must be at least 2 above start, run 1-300 s, rest 5 s or more"); return; }
    settings = wanted;
    saveSettings();
    sendState();
  });
  server.on("/api/calibrate", HTTP_POST, []() {
    const uint16_t raw = readSoilRaw();
    if (server.arg("point") == "dry") soilCalibration.rawDry = raw;
    else if (server.arg("point") == "wet") soilCalibration.rawWet = raw;
    else { refuse("point must be dry or wet"); return; }
    saveSettings();
    sendState();
  });
  server.onNotFound([]() {
    if (server.method() == HTTP_GET) web::sendFile(server, filesReady);
    else server.send(404, "text/plain", "Not found");
  });
}

}  // namespace

void setup() {
  pinMode(PUMP_PIN, OUTPUT);                 // pinMode first, then write: core 3.x ignores a write before pinMode.
  digitalWrite(PUMP_PIN, LOW);               // The pump is off before anything else happens.
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);
  pinMode(TANK_SWITCH_PIN, INPUT_PULLUP);
  analogReadResolution(12);

  Serial.begin(SERIAL_BAUD);
  Serial.println("\nNanoKit Smart Greenhouse and Irrigation System");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  store.begin("greenhouse", false);
  loadSettings();
  filesReady = web::mountFiles();
  web::startAccessPoint(AP_NAME, AP_PASSWORD);
  routes();
  server.begin();
  sample();
}

void loop() {
  server.handleClient();
  const uint32_t now = millis();
  if (now - lastSampleMs >= SAMPLE_PERIOD_MS) {
    lastSampleMs = now;
    sample();
  }
  if (now - lastControlMs >= CONTROL_PERIOD_MS) {    // The control step does not depend on any browser being connected.
    lastControlMs = now;
    control();
  }
}
