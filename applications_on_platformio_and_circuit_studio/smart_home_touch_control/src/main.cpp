// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar
// SPDX-License-Identifier: AGPL-3.0-only
//
// Smart Home Touch and Web Control for NanoKit Integrated ESP32.
// Four relay channels (oven, lamp, TV, air conditioner) are switched in two ways that always agree:
//   1. by touching one of four metal pads (coins) wired to ESP32 touch pins, and
//   2. from a web page that the board itself serves to a phone, tablet or computer.
// Extends the 220 V four-load touch control project built by Abdel Azim Anwar on NanoKit Integrated ESP32.
#include <Arduino.h>
#include <ESPmDNS.h>
#include <LittleFS.h>
#include <WebServer.h>
#include <WiFi.h>

#if __has_include("secrets.h")
#include "secrets.h" // Optional, never committed: HOME_WIFI_SSID and HOME_WIFI_PASSWORD join your own router.
#endif

namespace {
// ---- Relay outputs: four neighbouring pads at the top of the right header, one ribbon to IN1-IN4 -------------
constexpr uint8_t RELAY_OVEN_PIN = 16; // NanoKit Pin 40, GPIO16. Free output with no role at boot, so the relay cannot click during reset.
constexpr uint8_t RELAY_LAMP_PIN = 17; // NanoKit Pin 39, GPIO17. Next pad down: keeps the four relay wires side by side.
constexpr uint8_t RELAY_TV_PIN = 18;   // NanoKit Pin 38, GPIO18. Plain output; SPI is not used in this project.
constexpr uint8_t RELAY_AC_PIN = 26;   // NanoKit Pin 37, GPIO26. Plain output; the DAC on this pin is not used.

// ---- Touch pads: the four touch-capable pins that have no boot or LED duty -------------------------------------
constexpr uint8_t TOUCH_OVEN_PIN = 32; // NanoKit Pin 7, GPIO32 (touch channel T9). Coin 1.
constexpr uint8_t TOUCH_LAMP_PIN = 4;  // NanoKit Pin 10, GPIO4 (touch channel T0). Coin 2.
constexpr uint8_t TOUCH_TV_PIN = 27;   // NanoKit Pin 19, GPIO27 (touch channel T7). Coin 3.
constexpr uint8_t TOUCH_AC_PIN = 33;   // NanoKit Pin 20, GPIO33 (touch channel T8). Coin 4.

constexpr uint8_t STATUS_LED_PIN = 2;  // NanoKit Pin 17, GPIO2. Onboard LED: heartbeat that shows the firmware is alive.

// ---- Relay module behaviour ------------------------------------------------------------------------------------
// Set every trigger jumper of the relay module to "H" (high-level trigger). A relay then needs a HIGH from the
// board to switch on, and stays off while the ESP32 resets or is being programmed, when its pins drive nothing.
constexpr uint8_t RELAY_ON_LEVEL = HIGH;
constexpr uint8_t RELAY_OFF_LEVEL = LOW;

// ---- Touch tuning ------------------------------------------------------------------------------------------------
constexpr uint32_t TOUCH_SAMPLE_MS = 20;          // Read the pads 50 times per second: fast for a finger, light for the CPU.
constexpr uint8_t TOUCH_CONFIRM_SAMPLES = 3;      // A touch must hold for 3 samples (60 ms) before it counts: rejects spikes.
constexpr uint8_t TOUCH_PRESS_PERCENT = 60;       // Touched when the reading falls below 60 % of the resting value.
constexpr uint8_t TOUCH_RELEASE_PERCENT = 80;     // Released when it climbs back above 80 %: the gap stops flicker.
constexpr uint16_t TOUCH_MIN_DROP = 6;            // Also require a drop of at least 6 counts, for pads with a low resting value.
constexpr uint16_t TOUCH_MIN_BASELINE = 12;       // A resting value below this means the pad is shorted or far too large.
constexpr uint32_t TOUCH_LOCKOUT_MS = 250;        // Ignore the pads briefly after a relay moves: its coil disturbs the readings.
constexpr uint32_t TOUCH_HOLD_ALL_OFF_MS = 3000;  // Holding any pad for 3 s switches every load off.
constexpr uint8_t CALIBRATION_SAMPLES = 32;       // Readings averaged at start-up to learn each pad's resting value.

// ---- Safety ------------------------------------------------------------------------------------------------------
constexpr uint32_t OVEN_AUTO_OFF_MS = 60UL * 60UL * 1000UL; // A heating load switches itself off after 60 minutes.

// ---- Network -----------------------------------------------------------------------------------------------------
constexpr char AP_SSID[] = "NanoKit-SmartHome";  // Network that the board creates when it has no router to join.
constexpr char AP_PASSWORD[] = "nanokit-home";   // WPA2 needs 8 characters or more. Change it before real use.
constexpr char MDNS_NAME[] = "nanokit-home";     // On a router the page is also reachable as http://nanokit-home.local
constexpr uint32_t STATION_TIMEOUT_MS = 15000;   // How long to wait for the router before falling back to the access point.
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr char FIRMWARE_VERSION[] = "1.0.0";

enum class Source : uint8_t { None, Touch, Web, SafetyTimer };

struct Device {
  const char *id;         // Name used by the web API, for example "oven".
  const char *label;      // Name printed on the Serial Monitor.
  uint8_t relayPin;
  uint8_t touchPin;
  uint32_t autoOffMs;     // 0 = stays on until someone switches it off.
  bool on;
  uint32_t onSinceMs;
  Source lastSource;
  // Touch pad state
  uint16_t baseline;      // Resting reading, learnt at start-up and followed slowly afterwards.
  uint16_t lastReading;
  bool padUsable;         // False when calibration found the pad shorted or missing.
  bool touched;
  uint8_t streak;         // Consecutive samples that disagree with the current touched/released state.
  uint32_t touchStartMs;
  bool holdHandled;
};

Device devices[] = {
    {"oven", "Oven", RELAY_OVEN_PIN, TOUCH_OVEN_PIN, OVEN_AUTO_OFF_MS, false, 0, Source::None, 0, 0, false, false, 0, 0, false},
    {"lamp", "Lamp", RELAY_LAMP_PIN, TOUCH_LAMP_PIN, 0, false, 0, Source::None, 0, 0, false, false, 0, 0, false},
    {"tv", "TV", RELAY_TV_PIN, TOUCH_TV_PIN, 0, false, 0, Source::None, 0, 0, false, false, 0, 0, false},
    {"ac", "Air conditioner", RELAY_AC_PIN, TOUCH_AC_PIN, 0, false, 0, Source::None, 0, 0, false, false, 0, 0, false},
};
constexpr size_t DEVICE_COUNT = sizeof(devices) / sizeof(devices[0]);

WebServer server(80);
bool filesystemReady = false;
bool stationMode = false;
uint32_t lastTouchSampleMs = 0;
uint32_t touchLockoutUntilMs = 0;
uint32_t lastBaselineUpdateMs = 0;
uint32_t lastHeartbeatMs = 0;

const char *sourceName(Source source) {
  switch (source) {
    case Source::Touch: return "touch";
    case Source::Web: return "web";
    case Source::SafetyTimer: return "timer";
    default: return "none";
  }
}

// ---- Relays ------------------------------------------------------------------------------------------------------
void setDevice(Device &device, bool on, Source source) {
  if (device.on == on) {
    return;                                              // Nothing to do; keep the "since" time and the last source.
  }
  device.on = on;
  device.onSinceMs = millis();
  device.lastSource = source;
  digitalWrite(device.relayPin, on ? RELAY_ON_LEVEL : RELAY_OFF_LEVEL);
  touchLockoutUntilMs = millis() + TOUCH_LOCKOUT_MS;     // The relay coil and contacts make electrical noise: pause the pads.
  Serial.print("[RELAY] ");
  Serial.print(device.label);
  Serial.print(on ? " ON" : " OFF");
  Serial.print(" (");
  Serial.print(sourceName(source));
  Serial.println(")");
}

void allOff(Source source) {
  for (Device &device : devices) {
    setDevice(device, false, source);
  }
}

void updateSafetyTimers() {
  const uint32_t nowMs = millis();
  for (Device &device : devices) {
    if (device.on && device.autoOffMs > 0 && (nowMs - device.onSinceMs) >= device.autoOffMs) {
      Serial.print("[SAFETY] ");
      Serial.print(device.label);
      Serial.println(" reached its maximum on-time.");
      setDevice(device, false, Source::SafetyTimer);
    }
  }
}

// ---- Touch pads --------------------------------------------------------------------------------------------------
void calibrateTouchPads() {
  for (Device &device : devices) {
    uint32_t sum = 0;
    for (uint8_t i = 0; i < CALIBRATION_SAMPLES; ++i) {
      sum += touchRead(device.touchPin);                 // On ESP32 the value is high at rest and falls when a finger comes near.
      delay(5);
    }
    device.baseline = static_cast<uint16_t>(sum / CALIBRATION_SAMPLES);
    device.lastReading = device.baseline;
    device.padUsable = device.baseline >= TOUCH_MIN_BASELINE;
    Serial.print("[TOUCH] ");
    Serial.print(device.label);
    Serial.print(" pad on GPIO");
    Serial.print(device.touchPin);
    Serial.print(": resting value ");
    Serial.print(device.baseline);
    Serial.println(device.padUsable ? "" : " -> too low, pad disabled (check the wire, keep fingers away at power-up)");
  }
}

void updateTouchPads() {
  const uint32_t nowMs = millis();
  if (nowMs - lastTouchSampleMs < TOUCH_SAMPLE_MS) {
    return;
  }
  lastTouchSampleMs = nowMs;
  const bool lockedOut = static_cast<int32_t>(touchLockoutUntilMs - nowMs) > 0;
  const bool followDrift = (nowMs - lastBaselineUpdateMs) >= 500;
  if (followDrift) {
    lastBaselineUpdateMs = nowMs;
  }

  for (Device &device : devices) {
    if (!device.padUsable) {
      continue;
    }
    const uint16_t reading = touchRead(device.touchPin);
    device.lastReading = reading;
    if (lockedOut) {
      device.streak = 0;                                 // Readings taken while a relay settles are not trusted.
      continue;
    }
    const uint16_t pressLevel = static_cast<uint16_t>((static_cast<uint32_t>(device.baseline) * TOUCH_PRESS_PERCENT) / 100);
    const uint16_t releaseLevel = static_cast<uint16_t>((static_cast<uint32_t>(device.baseline) * TOUCH_RELEASE_PERCENT) / 100);
    const bool looksTouched = reading < pressLevel && (device.baseline - reading) >= TOUCH_MIN_DROP;
    const bool looksReleased = reading > releaseLevel;

    if (!device.touched) {
      if (looksTouched) {
        if (++device.streak >= TOUCH_CONFIRM_SAMPLES) {  // The finger stayed for 60 ms: this is a real touch.
          device.touched = true;
          device.streak = 0;
          device.touchStartMs = nowMs;
          device.holdHandled = false;
          setDevice(device, !device.on, Source::Touch);  // Act on the touch itself, once; holding does not repeat it.
        }
      } else {
        device.streak = 0;
        if (followDrift && looksReleased) {              // Temperature and humidity move the resting value slowly: follow it.
          device.baseline = static_cast<uint16_t>((static_cast<uint32_t>(device.baseline) * 15 + reading) / 16);
        }
      }
    } else {
      if (looksReleased) {
        if (++device.streak >= TOUCH_CONFIRM_SAMPLES) {
          device.touched = false;
          device.streak = 0;
        }
      } else {
        device.streak = 0;
        if (!device.holdHandled && (nowMs - device.touchStartMs) >= TOUCH_HOLD_ALL_OFF_MS) {
          device.holdHandled = true;                     // One long hold = one "everything off".
          Serial.println("[TOUCH] Long hold: all loads off.");
          allOff(Source::Touch);
        }
      }
    }
  }
}

// ---- Web API -----------------------------------------------------------------------------------------------------
String stateJson() {
  const uint32_t nowMs = millis();
  String json;
  json.reserve(900);
  json += "{\"version\":\"";
  json += FIRMWARE_VERSION;
  json += "\",\"uptime\":";
  json += nowMs / 1000;
  json += ",\"network\":{\"mode\":\"";
  json += stationMode ? "station" : "access-point";
  json += "\",\"ip\":\"";
  json += (stationMode ? WiFi.localIP() : WiFi.softAPIP()).toString();
  json += "\"},\"devices\":[";
  for (size_t i = 0; i < DEVICE_COUNT; ++i) {
    const Device &device = devices[i];
    const uint32_t onForMs = device.on ? (nowMs - device.onSinceMs) : 0;
    const uint32_t remainingMs = (device.on && device.autoOffMs > onForMs) ? (device.autoOffMs - onForMs) : 0;
    if (i > 0) {
      json += ',';
    }
    json += "{\"id\":\"";
    json += device.id;
    json += "\",\"on\":";
    json += device.on ? "true" : "false";
    json += ",\"source\":\"";
    json += sourceName(device.lastSource);
    json += "\",\"onSeconds\":";
    json += onForMs / 1000;
    json += ",\"autoOffMinutes\":";
    json += device.autoOffMs / 60000;
    json += ",\"remainingSeconds\":";
    json += remainingMs / 1000;
    json += ",\"pad\":\"";
    json += !device.padUsable ? "disabled" : (device.touched ? "touched" : "ready");
    json += "\",\"padValue\":";
    json += device.lastReading;
    json += ",\"padRest\":";
    json += device.baseline;
    json += '}';
  }
  json += "]}";
  return json;
}

void sendState() {
  server.sendHeader("Cache-Control", "no-store");        // The page must always show the present state, never a cached one.
  server.send(200, "application/json", stateJson());
}

Device *findDevice(const String &id) {
  for (Device &device : devices) {
    if (id == device.id) {
      return &device;
    }
  }
  return nullptr;
}

void handleDevice() {                                    // POST /api/device   id=<oven|lamp|tv|ac>   state=<on|off|toggle>
  Device *device = findDevice(server.arg("id"));
  const String state = server.arg("state");
  if (device == nullptr || !(state == "on" || state == "off" || state == "toggle")) {
    server.send(400, "application/json", "{\"error\":\"use id=oven|lamp|tv|ac and state=on|off|toggle\"}");
    return;
  }
  setDevice(*device, state == "toggle" ? !device->on : (state == "on"), Source::Web);
  sendState();
}

void handleAllOff() {                                    // POST /api/all-off
  allOff(Source::Web);
  sendState();
}

const char *contentType(const String &path) {
  if (path.endsWith(".html")) return "text/html; charset=utf-8";
  if (path.endsWith(".css")) return "text/css; charset=utf-8";
  if (path.endsWith(".js")) return "application/javascript; charset=utf-8";
  if (path.endsWith(".svg")) return "image/svg+xml";
  if (path.endsWith("manifest.json")) return "application/manifest+json";   // The web application manifest has its own type.
  if (path.endsWith(".json")) return "application/json";
  if (path.endsWith(".png")) return "image/png";
  if (path.endsWith(".ico")) return "image/x-icon";
  return "text/plain; charset=utf-8";
}

void handleFile() {                                      // Everything that is not /api/... is a file from web_control/.
  String path = server.uri();
  if (path.endsWith("/")) {
    path += "index.html";
  }
  if (path.indexOf("..") >= 0) {                         // Never let a request climb out of the web folder.
    server.send(400, "text/plain", "Bad path");
    return;
  }
  if (filesystemReady && LittleFS.exists(path)) {
    File file = LittleFS.open(path, "r");
    server.streamFile(file, contentType(path));          // Stream from flash instead of loading the file into RAM.
    file.close();
    return;
  }
  if (path == "/index.html") {                           // The firmware was uploaded but the web files were not.
    server.send(503, "text/plain; charset=utf-8",
                "NanoKit Smart Home: the web interface files are not on the board.\n"
                "The firmware is running and the touch pads work.\n"
                "Run \"pio run --target uploadfs\" in the project folder, then reload this page.\n"
                "The API answers at /api/state.\n");
    return;
  }
  server.send(404, "text/plain", "Not found");
}

// ---- Network -----------------------------------------------------------------------------------------------------
void startNetwork() {
#if defined(HOME_WIFI_SSID) && defined(HOME_WIFI_PASSWORD)
  WiFi.mode(WIFI_STA);
  WiFi.begin(HOME_WIFI_SSID, HOME_WIFI_PASSWORD);
  Serial.print("[NET] Joining ");
  Serial.print(HOME_WIFI_SSID);
  const uint32_t startMs = millis();
  while (WiFi.status() != WL_CONNECTED && (millis() - startMs) < STATION_TIMEOUT_MS) {
    digitalWrite(STATUS_LED_PIN, !digitalRead(STATUS_LED_PIN)); // Fast blink while connecting.
    delay(150);
    Serial.print('.');
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    stationMode = true;
    Serial.print("[NET] Connected. Open http://");
    Serial.print(WiFi.localIP());
    if (MDNS.begin(MDNS_NAME)) {
      MDNS.addService("http", "tcp", 80);
      Serial.print("  or  http://");
      Serial.print(MDNS_NAME);
      Serial.print(".local");
    }
    Serial.println();
    return;
  }
  Serial.println("[NET] Router not reachable. Starting the access point instead.");
  WiFi.disconnect(true);
#endif
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASSWORD);
  Serial.print("[NET] Access point \"");
  Serial.print(AP_SSID);
  Serial.print("\" is up. Join it, then open http://");
  Serial.println(WiFi.softAPIP());
}

void updateHeartbeat() {
  const uint32_t nowMs = millis();
  if (nowMs - lastHeartbeatMs >= 1000) {                 // One short flash per second: alive and serving.
    lastHeartbeatMs = nowMs;
    digitalWrite(STATUS_LED_PIN, HIGH);
  } else if (nowMs - lastHeartbeatMs >= 60) {
    digitalWrite(STATUS_LED_PIN, LOW);
  }
}
} // namespace

void setup() {
  // Relays first: define every output as OFF before anything else can take time.
  for (Device &device : devices) {
    pinMode(device.relayPin, OUTPUT);                    // A fresh output starts LOW, which is OFF for a high-level trigger.
    digitalWrite(device.relayPin, RELAY_OFF_LEVEL);      // Written a few microseconds later: far too short for a relay to react.
  }
  pinMode(STATUS_LED_PIN, OUTPUT);

  Serial.begin(SERIAL_BAUD);
  Serial.println();
  Serial.println("NanoKit Smart Home Touch and Web Control");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar");
  Serial.println("Relays: Pin 40 / GPIO16 oven, Pin 39 / GPIO17 lamp, Pin 38 / GPIO18 TV, Pin 37 / GPIO26 air conditioner.");
  Serial.println("Touch:  Pin 7 / GPIO32 oven, Pin 10 / GPIO4 lamp, Pin 19 / GPIO27 TV, Pin 20 / GPIO33 air conditioner.");

  calibrateTouchPads();                                  // Keep hands away from the coins during the first second.

  filesystemReady = LittleFS.begin(false);               // Mount the web files. Never format here: a failed mount is reported below.
  if (!filesystemReady) {
    Serial.println("[WEB] LittleFS could not be mounted: run \"pio run --target uploadfs\" to write the web files.");
  } else {
    Serial.println(LittleFS.exists("/index.html") ? "[WEB] Page files found on LittleFS."
                                                  : "[WEB] Page files missing: run \"pio run --target uploadfs\".");
  }

  startNetwork();
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/device", HTTP_POST, handleDevice);
  server.on("/api/all-off", HTTP_POST, handleAllOff);
  server.onNotFound(handleFile);
  server.begin();
  Serial.println("[WEB] Server ready on port 80. All loads start OFF.");
}

void loop() {
  server.handleClient();                                 // Answer the browser.
  updateTouchPads();                                     // Read the coins.
  updateSafetyTimers();                                  // Enforce the maximum on-time of heating loads.
  updateHeartbeat();
}
