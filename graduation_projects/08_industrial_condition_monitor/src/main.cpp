// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Industrial Motor Condition Monitoring - reference firmware for NanoKit Integrated ESP32.
// Advisory only: it reports, it never switches the motor.
// Status: compiles; the signal processing is tested on a computer; NOT yet tested on hardware.
#include <Arduino.h>
#include <Preferences.h>
#include <Wire.h>

#include "vibration_logic.h"
#include "web_files.h"

namespace {

using namespace vibration;

constexpr uint8_t I2C_SDA_PIN = 21;          // NanoKit Pin 23, GPIO21. I2C0 data to the MPU6050.
constexpr uint8_t I2C_SCL_PIN = 22;          // NanoKit Pin 18, GPIO22. I2C0 clock to the MPU6050.
constexpr uint8_t THERMISTOR_PIN = 34;       // NanoKit Pin 2, GPIO34. ADC1 input of the NTC divider.
constexpr uint8_t ADVISORY_LED_PIN = 26;     // NanoKit Pin 37, GPIO26. LED that shows Watch and Alarm.

constexpr uint8_t MPU_ADDRESS = 0x68;
constexpr float COUNTS_PER_G = 8192.0f;      // Accelerometer range +-4 g.
constexpr float SAMPLE_RATE_HZ = 1000.0f;
constexpr uint32_t SAMPLE_PERIOD_US = 1000;
constexpr uint32_t ANALYSIS_PERIOD_MS = 1000; // One 256 ms window every second.
constexpr size_t SPECTRUM_BINS = 64;         // Bins sent to the page: 0 to 246 Hz in steps of 3.9 Hz.
constexpr uint8_t BASELINE_WINDOWS = 8;      // Windows averaged when a baseline is learned.
constexpr float WATCH_RATIO = 1.5f;          // RMS relative to the baseline.
constexpr float ALARM_RATIO = 2.5f;
constexpr uint8_t SUSTAIN_WINDOWS = 3;
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr char AP_NAME[] = "NanoKit-Condition";   // Network the board creates.
constexpr char AP_PASSWORD[] = "nanokit-lab";     // WPA2 needs 8 characters or more. Change it before real use.

WebServer server(80);
Preferences store;
Monitor monitor;
float axis[3][WINDOW];                       // One window of X, Y and Z in g.
float real[WINDOW];
float imaginary[WINDOW];
float amplitude[WINDOW / 2];
float axisRms[3] = {0.0f, 0.0f, 0.0f};
float totalRms = 0.0f;
float crest = 0.0f;
float dominantHz = 0.0f;
float temperatureC = NAN;
uint8_t strongestAxis = 2;
bool sensorOk = false;
bool filesReady = false;
uint8_t baselineLeft = 0;                    // Windows still to collect for a new baseline.
float baselineSum = 0.0f;
uint32_t lastAnalysisMs = 0;

bool writeByte(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(MPU_ADDRESS);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

bool startSensor() {
  return writeByte(0x6B, 0x00)        // PWR_MGMT_1: leave sleep mode.
      && writeByte(0x1A, 0x01)        // CONFIG: digital low-pass filter, about 184 Hz.
      && writeByte(0x1C, 0x08);       // ACCEL_CONFIG: +-4 g.
}

// Read one sample of the three accelerometer axes in g.
bool readAcceleration(float& x, float& y, float& z) {
  Wire.beginTransmission(MPU_ADDRESS);
  Wire.write(0x3B);                   // ACCEL_XOUT_H, followed by five more bytes.
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MPU_ADDRESS, static_cast<uint8_t>(6)) != 6) return false;
  int16_t raw[3];
  for (int16_t& value : raw) {
    const uint8_t high = static_cast<uint8_t>(Wire.read());
    value = static_cast<int16_t>((high << 8) | static_cast<uint8_t>(Wire.read()));
  }
  x = raw[0] / COUNTS_PER_G;
  y = raw[1] / COUNTS_PER_G;
  z = raw[2] / COUNTS_PER_G;
  return true;
}

// Collect one window at a fixed rate. Takes 256 ms; the web server waits meanwhile.
bool captureWindow() {
  uint32_t nextUs = micros();
  for (size_t i = 0; i < WINDOW; ++i) {
    while (static_cast<int32_t>(micros() - nextUs) < 0) { /* wait for the sample time */ }
    nextUs += SAMPLE_PERIOD_US;
    if (!readAcceleration(axis[0][i], axis[1][i], axis[2][i])) return false;
  }
  return true;
}

void analyse() {
  sensorOk = captureWindow();
  uint32_t sum = 0;
  for (uint8_t i = 0; i < 16; ++i) sum += analogRead(THERMISTOR_PIN);
  temperatureC = thermistorCelsius(static_cast<uint16_t>(sum / 16), 4095, 10000.0f, 10000.0f, 3950.0f);
  if (!sensorOk) { monitor.level = Level::Unknown; return; }

  float squares = 0.0f;
  strongestAxis = 0;
  for (uint8_t a = 0; a < 3; ++a) {
    removeMean(axis[a], WINDOW);             // Removes gravity and offset; what remains is vibration.
    axisRms[a] = rms(axis[a], WINDOW);
    squares += axisRms[a] * axisRms[a];
    if (axisRms[a] > axisRms[strongestAxis]) strongestAxis = a;
  }
  totalRms = sqrtf(squares);
  crest = crestFactor(peak(axis[strongestAxis], WINDOW), axisRms[strongestAxis]);
  for (size_t i = 0; i < WINDOW; ++i) real[i] = axis[strongestAxis][i];
  dominantHz = binFrequency(spectrum(real, imaginary, WINDOW, amplitude), SAMPLE_RATE_HZ, WINDOW);

  if (baselineLeft > 0) {                    // Learning: average the next windows, report nothing meanwhile.
    baselineSum += totalRms;
    if (--baselineLeft == 0) {
      monitor = Monitor{};
      monitor.baselineRms = baselineSum / BASELINE_WINDOWS;
      store.putFloat("baseline", monitor.baselineRms);
      Serial.printf("[BASELINE] %.4f g RMS stored\n", monitor.baselineRms);
    }
  } else {
    evaluate(monitor, totalRms, WATCH_RATIO, ALARM_RATIO, SUSTAIN_WINDOWS);
  }
  Serial.printf("[DATA] rms=%.4f g crest=%.2f peak=%.1f Hz temp=%.1f C level=%u\n", totalRms, crest, dominantHz,
                temperatureC, static_cast<unsigned>(monitor.level));
}

void sendState() {
  String json = "{";
  json += "\"sensor\":" + String(sensorOk ? "true" : "false");
  json += ",\"rms\":" + String(totalRms, 4) + ",\"x\":" + String(axisRms[0], 4) + ",\"y\":" + String(axisRms[1], 4);
  json += ",\"z\":" + String(axisRms[2], 4) + ",\"crest\":" + String(crest, 2);
  json += ",\"dominant\":" + String(dominantHz, 1) + ",\"axis\":" + String(strongestAxis);
  json += ",\"temperature\":" + (isnan(temperatureC) ? String("null") : String(temperatureC, 1));
  json += ",\"baseline\":" + String(monitor.baselineRms, 4) + ",\"learning\":" + String(baselineLeft);
  json += ",\"level\":" + String(static_cast<unsigned>(monitor.level));
  json += ",\"binHz\":" + String(SAMPLE_RATE_HZ / WINDOW, 3) + ",\"spectrum\":[";
  for (size_t bin = 0; bin < SPECTRUM_BINS; ++bin) {
    if (bin > 0) json += ",";
    json += String(sensorOk ? amplitude[bin] : 0.0f, 4);
  }
  json += "]}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", json);
}

void routes() {
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/baseline", HTTP_POST, []() {
    if (!sensorOk) { server.send(400, "application/json", "{\"error\":\"the sensor does not answer\"}"); return; }
    baselineSum = 0.0f;
    baselineLeft = BASELINE_WINDOWS;         // The next eight windows become the new baseline.
    sendState();
  });
  server.onNotFound([]() {
    if (server.method() == HTTP_GET) web::sendFile(server, filesReady);
    else server.send(404, "text/plain", "Not found");
  });
}

void updateLed() {
  bool on = false;
  if (monitor.level == Level::Alarm) on = true;
  else if (monitor.level == Level::Watch) on = (millis() % 1000) < 500;
  digitalWrite(ADVISORY_LED_PIN, on ? HIGH : LOW);
}

}  // namespace

void setup() {
  pinMode(ADVISORY_LED_PIN, OUTPUT);
  digitalWrite(ADVISORY_LED_PIN, LOW);
  analogReadResolution(12);

  Serial.begin(SERIAL_BAUD);
  Serial.println("\nNanoKit Industrial Motor Condition Monitoring");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN);
  Wire.setClock(400000);                     // One six-byte read must fit well inside one millisecond.
  if (!startSensor()) Serial.println("[FAULT] MPU6050 does not answer at 0x68");
  store.begin("condition", false);
  monitor.baselineRms = store.getFloat("baseline", 0.0f);
  filesReady = web::mountFiles();
  web::startAccessPoint(AP_NAME, AP_PASSWORD);
  routes();
  server.begin();
}

void loop() {
  server.handleClient();
  updateLed();
  const uint32_t now = millis();
  if (now - lastAnalysisMs >= ANALYSIS_PERIOD_MS) {
    lastAnalysisMs = now;
    analyse();
  }
}
