// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Smart Low-Voltage Energy Monitoring - reference firmware for NanoKit Integrated ESP32.
// For low-voltage DC circuits only (26 V or less). Never connect it to mains voltage.
// Status: compiles; the calculations are tested on a computer; NOT yet tested on hardware.
#include <Arduino.h>
#include <Wire.h>

#include "energy_logic.h"
#include "web_files.h"

namespace {

using namespace energy;

constexpr uint8_t I2C_SDA_PIN = 21;        // NanoKit Pin 23, GPIO21. I2C0 data to the INA219.
constexpr uint8_t I2C_SCL_PIN = 22;        // NanoKit Pin 18, GPIO22. I2C0 clock to the INA219.
constexpr uint8_t LOAD_SWITCH_PIN = 26;    // NanoKit Pin 37, GPIO26. HIGH connects the load through the MOSFET.
constexpr uint8_t STATUS_LED_PIN = 2;      // NanoKit Pin 17, GPIO2. Onboard LED is on while the load is connected.

constexpr uint8_t INA219_ADDRESS = 0x40;
constexpr uint8_t REG_CONFIG = 0x00;
constexpr uint8_t REG_SHUNT = 0x01;
constexpr uint8_t REG_BUS = 0x02;
constexpr uint16_t INA219_CONFIG = 0x3E67;  // 32 V range, +-320 mV shunt range, 16 samples averaged, continuous.
constexpr float SHUNT_OHMS = 0.1f;          // Shunt of the common breakout; measure yours for better accuracy.
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t SAMPLE_PERIOD_MS = 100;  // Longer than the 17 ms the sensor needs for one averaged pair.
constexpr uint32_t REPORT_PERIOD_MS = 2000;
constexpr uint8_t SAMPLES_TO_TRIP = 3;      // 0.3 s above the limit opens the switch.
constexpr char AP_NAME[] = "NanoKit-Energy";      // Network the board creates.
constexpr char AP_PASSWORD[] = "nanokit-lab";     // WPA2 needs 8 characters or more. Change it before real use.

WebServer server(80);
Integrator integrator;
Trip trip;
Sample latest{0.0f, 0.0f, false};
float limitAmps = 1.0f;
float peakWatts = 0.0f;
bool loadWanted = false;
bool filesReady = false;
uint32_t lastSampleMs = 0;
uint32_t lastReportMs = 0;

bool writeRegister(uint8_t reg, uint16_t value) {
  Wire.beginTransmission(INA219_ADDRESS);
  Wire.write(reg);
  Wire.write(static_cast<uint8_t>(value >> 8));
  Wire.write(static_cast<uint8_t>(value & 0xFF));
  return Wire.endTransmission() == 0;
}

bool readRegister(uint8_t reg, uint16_t& value) {
  Wire.beginTransmission(INA219_ADDRESS);
  Wire.write(reg);
  if (Wire.endTransmission() != 0) return false;
  if (Wire.requestFrom(INA219_ADDRESS, static_cast<uint8_t>(2)) != 2) return false;
  const uint8_t high = static_cast<uint8_t>(Wire.read());
  value = static_cast<uint16_t>((high << 8) | static_cast<uint8_t>(Wire.read()));
  return true;
}

Sample readSample() {
  uint16_t bus = 0;
  uint16_t shunt = 0;
  if (!readRegister(REG_BUS, bus) || !readRegister(REG_SHUNT, shunt)) return {0.0f, 0.0f, false};
  if (busOverflow(bus)) return {busVolts(bus), 0.0f, false};       // The sensor itself says the result is out of range.
  return {busVolts(bus), currentAmps(shuntMilliVolts(static_cast<int16_t>(shunt)), SHUNT_OHMS), true};
}

void applyLoad() {
  const bool on = loadWanted && !trip.tripped;                       // A tripped switch stays open until it is reset.
  digitalWrite(LOAD_SWITCH_PIN, on ? HIGH : LOW);
  digitalWrite(STATUS_LED_PIN, on ? HIGH : LOW);
}

void sendState() {
  String json = "{";
  json += "\"valid\":" + String(latest.valid ? "true" : "false");
  json += ",\"volts\":" + String(latest.volts, 3) + ",\"amps\":" + String(latest.amps, 4);
  json += ",\"watts\":" + String(latest.valid ? powerWatts(latest) : 0.0f, 3);
  json += ",\"peakWatts\":" + String(peakWatts, 3);
  json += ",\"wh\":" + String(integrator.trapezoidWh, 5) + ",\"whRectangle\":" + String(integrator.rectangleWh, 5);
  json += ",\"samples\":" + String(integrator.samples) + ",\"dropped\":" + String(integrator.dropped);
  json += ",\"load\":" + String(loadWanted && !trip.tripped ? "true" : "false");
  json += ",\"tripped\":" + String(trip.tripped ? "true" : "false");
  json += ",\"limit\":" + String(limitAmps, 2) + ",\"uptime\":" + String(millis() / 1000) + "}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", json);
}

void refuse(const char* reason) { server.send(400, "application/json", String("{\"error\":\"") + reason + "\"}"); }

void routes() {
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/load", HTTP_POST, []() {
    if (server.arg("on") == "1" && trip.tripped) { refuse("overcurrent trip is active: reset it first"); return; }
    loadWanted = server.arg("on") == "1";
    applyLoad();
    sendState();
  });
  server.on("/api/limit", HTTP_POST, []() {
    const float wanted = server.arg("amps").toFloat();
    if (!limitValid(wanted)) { refuse("limit must be between 0.05 and 3.0 A"); return; }
    limitAmps = wanted;
    sendState();
  });
  server.on("/api/reset", HTTP_POST, []() {
    if (server.arg("what") == "trip") {
      trip = Trip{};
      loadWanted = false;                    // Resetting the trip never reconnects the load by itself.
    } else if (server.arg("what") == "energy") {
      integrator = Integrator{};
      peakWatts = 0.0f;
    } else { refuse("what must be trip or energy"); return; }
    applyLoad();
    sendState();
  });
  server.onNotFound([]() {
    if (server.method() == HTTP_GET) web::sendFile(server, filesReady);
    else server.send(404, "text/plain", "Not found");
  });
}

}  // namespace

void setup() {
  pinMode(LOAD_SWITCH_PIN, OUTPUT);          // pinMode first, then write: core 3.x ignores a write before pinMode.
  digitalWrite(LOAD_SWITCH_PIN, LOW);        // The load is disconnected before anything else happens.
  pinMode(STATUS_LED_PIN, OUTPUT);
  digitalWrite(STATUS_LED_PIN, LOW);

  Serial.begin(SERIAL_BAUD);
  Serial.println("\nNanoKit Smart Low-Voltage Energy Monitoring");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  Wire.setClock(400000);
  if (!writeRegister(REG_CONFIG, INA219_CONFIG)) Serial.println("[FAULT] INA219 does not answer at 0x40");
  filesReady = web::mountFiles();
  web::startAccessPoint(AP_NAME, AP_PASSWORD);
  routes();
  server.begin();
}

void loop() {
  server.handleClient();
  const uint32_t now = millis();
  if (now - lastSampleMs >= SAMPLE_PERIOD_MS) {    // Sampling and the trip do not depend on any browser.
    lastSampleMs = now;
    latest = readSample();
    integrate(integrator, latest, now);
    watch(trip, latest, limitAmps, SAMPLES_TO_TRIP);
    if (latest.valid && powerWatts(latest) > peakWatts) peakWatts = powerWatts(latest);
    applyLoad();
  }
  if (now - lastReportMs >= REPORT_PERIOD_MS) {
    lastReportMs = now;
    Serial.printf("[DATA] %s %.3f V %.4f A %.3f W  energy=%.5f Wh  load=%d trip=%d dropped=%lu\n",
                  latest.valid ? "ok" : "INVALID", latest.volts, latest.amps, latest.valid ? powerWatts(latest) : 0.0f,
                  integrator.trapezoidWh, loadWanted && !trip.tripped ? 1 : 0, trip.tripped ? 1 : 0,
                  static_cast<unsigned long>(integrator.dropped));
  }
}
