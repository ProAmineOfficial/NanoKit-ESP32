// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir (البشير) - store assistant robot on one NanoKit Integrated ESP32.
//
// A fixed base and one moving head. The head carries the face display, the status LED and the ultrasonic sensor
// on one servo bracket; the base carries the board, the IMU, the climate sensor, the microphone and the speaker.
//
// This file only connects parts to decisions. The decisions are in include/ as logic without pin access, tested
// on a computer (test/test_logic.cpp): robot_logic.h (states), presence_logic.h (range), motion_limiter.h (head),
// motion_classifier.h (IMU), climate_logic.h (DHT22).
//
// STATUS: bench-development. This firmware was written from the datasheets and the board registry and was not run
// on the robot. Motion and sound are switched off at build time (AL_BASHIR_BENCH_MOTION, AL_BASHIR_BENCH_AUDIO)
// until the supply was checked with the real servo and amplifier: see docs/Power.md and docs/Bring_Up.md.

#include <Arduino.h>
#include <LittleFS.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <Wire.h>
#include <mbedtls/sha256.h>

#include "al_bashir_pins.h"
#include "climate_logic.h"
#include "drivers.h"
#include "motion_classifier.h"
#include "motion_limiter.h"
#include "presence_logic.h"
#include "robot_logic.h"

#if __has_include("secrets.h")
#include "secrets.h"   // Optional, never committed: SHOP_WIFI_SSID and SHOP_WIFI_PASSWORD join the shop's own router.
#endif

using namespace bashir;

namespace {

constexpr uint32_t SERIAL_BAUD = 115200;
constexpr uint32_t SERVO_PWM_HZ = 50;
constexpr uint8_t SERVO_PWM_BITS = 16;
constexpr uint32_t LED_PWM_HZ = 5000;
constexpr uint8_t LED_PWM_BITS = 8;
constexpr uint32_t RANGE_PERIOD_MS = 80;          // one burst every 80 ms: echoes of the previous one have died away
constexpr uint32_t RANGE_TIMEOUT_US = 25000;      // no echo within 25 ms: unknown
constexpr uint32_t HEAD_SETTLE_MS = 250;          // readings wait this long after the head stopped
constexpr uint32_t IMU_PERIOD_MS = 10;            // 100 samples per second
constexpr uint32_t CLIMATE_PERIOD_MS = 2500;      // the DHT22 allows one reading every 2 s
constexpr uint32_t LOGIC_PERIOD_MS = 20;
constexpr uint32_t REPORT_PERIOD_MS = 2000;
constexpr uint32_t DEBOUNCE_MS = 40;
constexpr uint32_t OWNER_SESSION_MS = 15UL * 60UL * 1000UL;
constexpr uint32_t CUE_FRESH_MS = 10000;          // the gateway counts as present while its cues are this recent
constexpr uint8_t LOGIN_TRIES = 5;
constexpr uint32_t LOGIN_LOCK_MS = 60000;

Robot robot;
PanLimiter pan;
RangeFilter rangeFilter;
SceneModel scene;
PresenceTracker presence;
MotionClassifier motion;
ClimateMonitor climate;
Imu imu;
Face face;
WebServer server(80);
Preferences store;
#if AL_BASHIR_BENCH_AUDIO
Audio audio;
uint16_t microphoneLevel = 0;
#endif

// Where the head looks. In a build without motion the head never turns, whatever angle the limiter has calculated,
// so every reading belongs to the centre.
uint8_t lookingSector();

// ---- what the interrupt of the ECHO pin records -------------------------------------------------------------
volatile uint32_t echoRiseUs = 0;
volatile uint32_t echoWidthUs = 0;
volatile bool echoDone = false;
void IRAM_ATTR onEchoChange() {
  const uint32_t nowUs = micros();
  if (digitalRead(RANGE_ECHO_PIN) == HIGH) echoRiseUs = nowUs;
  else if (echoRiseUs != 0) { echoWidthUs = nowUs - echoRiseUs; echoRiseUs = 0; echoDone = true; }
}

// ---- state shared between the tasks of loop() ------------------------------------------------------------------
struct Debounced { uint8_t pin; bool level = true; bool raw = true; uint32_t changedMs = 0; };
Debounced talkButton{TALK_BUTTON_PIN}, muteSwitch{MIC_MUTE_PIN};
RobotInputs inputs;
RangeReading lastRange = {false, 0.0f};
PresenceState presenceState = {false, false, false, 1, false};
uint32_t rangeAtMs = 0, burstAtMs = 0, lastBurstMs = 0, headStoppedMs = 0;
bool burstPending = false, filesystemReady = false, stationMode = false;
bool motionDisabled = false;          // the owner's manual motion switch (in addition to the build switch)
bool quietMode = false, setupDone = false, afterHours = false, staffCalled = false;
uint32_t staffCalledMs = 0, cueAtMs = 0;
bool cueThinking = false, cueReply = false, cueDone = false;
uint8_t calibrateSceneStep = 0;       // 0 idle, 1..3 looking at a sector to learn the empty scene
uint32_t calibrateSceneMs = 0;
String apPassword, deviceToken, ownerToken;
uint32_t ownerTokenMs = 0, loginLockMs = 0;
uint8_t loginFailures = 0;
uint32_t lastImuMs = 0, lastClimateMs = 0, lastLogicMs = 0, lastReportMs = 0, lastFaceMs = 0, lastServoMs = 0;

uint8_t lookingSector() {
#if AL_BASHIR_BENCH_MOTION
  return sectorOfAngle(pan.commanded());
#else
  return 1;
#endif
}
const char *sceneKey(uint8_t sector) { return sector == 0 ? "scene0" : sector == 2 ? "scene2" : "scene1"; }

// ------------------------------------------------------------------------------------------------- small helpers
String hexOf(const uint8_t *bytes, size_t count) {
  static const char digits[] = "0123456789abcdef";
  String out;
  for (size_t i = 0; i < count; ++i) { out += digits[bytes[i] >> 4]; out += digits[bytes[i] & 15]; }
  return out;
}
String randomHex(size_t bytes) {
  uint8_t buffer[32];
  if (bytes > sizeof(buffer)) bytes = sizeof(buffer);
  esp_fill_random(buffer, bytes);
  return hexOf(buffer, bytes);
}
String hashOf(const String &salt, const String &secret) {
  const String text = salt + ":" + secret;
  uint8_t digest[32];
  mbedtls_sha256(reinterpret_cast<const unsigned char *>(text.c_str()), text.length(), digest, 0);
  return hexOf(digest, sizeof(digest));
}
// Comparison that takes the same time wherever the first difference is.
bool sameText(const String &a, const String &b) {
  if (a.length() != b.length() || a.length() == 0) return false;
  uint8_t difference = 0;
  for (size_t i = 0; i < a.length(); ++i) difference |= static_cast<uint8_t>(a[i] ^ b[i]);
  return difference == 0;
}

bool readDebounced(Debounced &input, uint32_t nowMs) {
  const bool raw = digitalRead(input.pin) == HIGH;
  if (raw != input.raw) { input.raw = raw; input.changedMs = nowMs; }
  if (raw != input.level && nowMs - input.changedMs >= DEBOUNCE_MS) { input.level = raw; return true; }
  return false;
}

// ------------------------------------------------------------------------------------------------ owner access
// The pairing code and the Wi-Fi password of the robot's own access point are made on the first start and printed
// once on the USB Serial console: whoever sets the robot up has it in their hands. Only a hash of the code is kept.
void makeOwnerSecrets(bool announce) {
  char code[9];
  snprintf(code, sizeof(code), "%08lu", static_cast<unsigned long>(esp_random() % 100000000UL));
  const String salt = randomHex(8);
  apPassword = randomHex(5);
  deviceToken = randomHex(16);
  store.putString("salt", salt);
  store.putString("code", hashOf(salt, String(code)));
  store.putString("ap", apPassword);
  store.putString("device", deviceToken);
  store.putBool("setup", false);
  setupDone = false;
  if (announce) {
    Serial.println("[OWNER] First setup. Write these down now: they are shown only here, on the USB cable.");
    Serial.print("[OWNER] Pairing code: "); Serial.println(code);
    Serial.print("[OWNER] Wi-Fi password of the robot: "); Serial.println(apPassword);
    Serial.print("[OWNER] Token for the shop computer (gateway): "); Serial.println(deviceToken);
  }
}
bool ownerSessionValid(uint32_t nowMs) {
  if (ownerToken.length() == 0 || nowMs - ownerTokenMs > OWNER_SESSION_MS) { ownerToken = ""; return false; }
  return sameText(server.header("X-Owner-Token"), ownerToken);
}

// --------------------------------------------------------------------------------------------------- the head
void writeServo(float commandedDeg) {
#if AL_BASHIR_BENCH_MOTION
  const uint32_t duty = (static_cast<uint32_t>(PanLimiter::pulseUs(commandedDeg)) * ((1UL << SERVO_PWM_BITS) - 1UL)) / 20000UL;
  ledcWrite(PAN_SERVO_PIN, duty);
#else
  (void)commandedDeg;                                   // restricted bring-up mode: the angle is calculated and reported, no pulse is sent
#endif
}

// The status LED. Every state also has its own rhythm, so that colour is never the only sign.
void writeLight(Light light, uint32_t nowMs) {
  uint8_t r = 0, g = 0, b = 0;
  const bool slow = (nowMs / 600) % 2 == 0, fast = (nowMs / 150) % 2 == 0;
  const uint8_t breath = static_cast<uint8_t>(20 + 60 * (0.5f + 0.5f * sinf(nowMs / 700.0f)));
  switch (light) {
    case Light::Off: break;
    case Light::Idle: g = breath / 2; b = breath; break;                    // slow breathing teal
    case Light::Welcome: g = 150; break;                                    // steady green
    case Light::Listening: b = fast ? 200 : 40; break;                      // quick blue blink: the microphone is on
    case Light::Thinking: r = slow ? 120 : 30; g = slow ? 80 : 20; break;   // slow amber
    case Light::Speaking: r = 90; g = 90; b = 90; break;                    // steady white
    case Light::MicMuted: r = 160; break;                                   // steady red: the microphone is off
    case Light::Warm: r = 150; g = slow ? 70 : 0; break;
    case Light::Attention: r = fast ? 150 : 0; g = fast ? 90 : 0; break;    // quick amber blink
    case Light::Fault: r = fast ? 150 : 0; b = fast ? 150 : 0; break;       // quick magenta blink
  }
  if (quietMode) { r /= 4; g /= 4; b /= 4; }
  ledcWrite(LED_RED_PIN, r);
  ledcWrite(LED_GREEN_PIN, g);
  ledcWrite(LED_BLUE_PIN, b);
}

// ----------------------------------------------------------------------------------------------------- sensing
void serviceRange(uint32_t nowMs) {
#if AL_BASHIR_ENABLE_RANGE
  if (burstPending) {
    bool done = false; uint32_t width = 0;
    noInterrupts(); done = echoDone; width = echoWidthUs; echoDone = false; interrupts();
    if (done || micros() - burstAtMs > RANGE_TIMEOUT_US) {
      burstPending = false;
      // A reading taken while the head moves, or right after, belongs to no sector: it is dropped.
      if (!pan.moving() && nowMs - headStoppedMs >= HEAD_SETTLE_MS) {
        lastRange = rangeFilter.push(rangeFromEcho(done ? width : 0));
        rangeAtMs = nowMs;
        const uint8_t sector = lookingSector();
        if (calibrateSceneStep != 0 && nowMs - calibrateSceneMs > 1500) {
          scene.learnEmpty(sector, lastRange);
          store.putFloat(sceneKey(sector), scene.baseline(sector));     // kept: the robot stays where the owner put it
          Serial.print("[SCENE] empty scene of sector "); Serial.print(sector); Serial.print(": ");
          if (lastRange.known) { Serial.print(lastRange.cm, 0); Serial.println(" cm"); } else Serial.println("nothing within range");
          calibrateSceneStep = (motionDisabled || !AL_BASHIR_BENCH_MOTION || calibrateSceneStep >= 3) ? 0 : calibrateSceneStep + 1;
          calibrateSceneMs = nowMs;
          rangeFilter.clear();
        }
        presenceState = presence.update(nowMs, sector, lastRange, scene);
        if (presenceState.arrived) inputs.presenceArrived = true;
        if (presenceState.departed) inputs.presenceDeparted = true;
      }
    }
    return;
  }
  if (lastBurstMs != 0 && nowMs - lastBurstMs < RANGE_PERIOD_MS) return;
  lastBurstMs = nowMs ? nowMs : 1;
  noInterrupts(); echoDone = false; echoRiseUs = 0; interrupts();
  digitalWrite(RANGE_TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(RANGE_TRIG_PIN, LOW);
  burstAtMs = micros();
  if (burstAtMs == 0) burstAtMs = 1;
  burstPending = true;
#else
  (void)nowMs;
#endif
}

// ------------------------------------------------------------------------------------------------------ report
// One line every 2 s, and one line per event. Circuit Studio's Live Trace reads these lines; they carry no name,
// no audio and no store data.
void report(uint32_t nowMs) {
  const RobotOutputs &out = robot.outputs();
  Serial.print("[STATE] "); Serial.print(stateName(out.state));
  Serial.print(" | face "); Serial.print(expressionName(out.expression));
  Serial.print(" | light "); Serial.print(lightName(out.light));
  Serial.print(" | pan commanded "); Serial.print(pan.commanded(), 1); Serial.print(AL_BASHIR_BENCH_MOTION && !motionDisabled ? " deg" : " deg (motion off)");
  Serial.print(" | range ");
  if (lastRange.known) { Serial.print(lastRange.cm, 0); Serial.print(" cm"); } else Serial.print("unknown");
  Serial.print(" | mic "); Serial.println(inputs.micMuted ? "muted" : out.wantCapture ? "listening" : "idle");
  const MotionState &m = motion.state();
  Serial.print("[IMU] "); Serial.print(motionName(m.cls));
  Serial.print(" | tilt "); Serial.print(m.tiltDeg, 1); Serial.print(" deg | rate "); Serial.print(m.rateDps, 1);
  Serial.print(" dps | vibration "); Serial.print(m.vibrationRmsG, 3); Serial.println(" g rms");
  const ClimateSample sample = climate.lastValid();
  Serial.print("[CLIMATE] ");
  switch (climate.status()) {
    case ClimateStatus::Unknown: Serial.println("no reading yet"); break;
    case ClimateStatus::SensorFault: Serial.println("sensor fault: no valid reading"); break;
    default:
      Serial.print(sample.tempC, 1); Serial.print(" C | "); Serial.print(sample.humidity, 0); Serial.print(" % | ");
      Serial.print(climate.status() == ClimateStatus::Warm ? "warm" : "ok"); Serial.print(" | age "); Serial.print(climate.ageMs(nowMs) / 1000); Serial.println(" s");
  }
}

// ----------------------------------------------------------------------------------------------------- the web
const char *contentType(const String &path) {
  if (path.endsWith(".html")) return "text/html; charset=utf-8";
  if (path.endsWith(".css")) return "text/css; charset=utf-8";
  if (path.endsWith(".js")) return "application/javascript; charset=utf-8";
  if (path.endsWith(".json")) return "application/json; charset=utf-8";
  if (path.endsWith(".png")) return "image/png";
  if (path.endsWith(".svg")) return "image/svg+xml";
  if (path.endsWith(".csv")) return "text/csv; charset=utf-8";
  return "application/octet-stream";
}
void sendJson(int code, const String &body) {
  server.sendHeader("Cache-Control", "no-store");
  server.send(code, "application/json; charset=utf-8", body);
}
void handleFile() {
  String path = server.uri();
  if (path.endsWith("/")) path += "index.html";
  if (path.indexOf("..") >= 0) { server.send(400, "text/plain", "bad path"); return; }
  if (filesystemReady && LittleFS.exists(path)) {
    File file = LittleFS.open(path, "r");
    server.streamFile(file, contentType(path));          // streamed from flash, not loaded into RAM
    file.close();
    return;
  }
  server.send(404, "text/plain; charset=utf-8", filesystemReady ? "Not found." : "The web files are not on the board yet: run \"pio run -t uploadfs\".");
}

// Everything the public page may know. Each value says where it comes from: nothing here is a guess.
void sendState() {
  const uint32_t nowMs = millis();
  const RobotOutputs &out = robot.outputs();
  const MotionState &m = motion.state();
  const ClimateSample sample = climate.lastValid();
  String json;
  json.reserve(900);
  json += "{\"source\":\"device\",\"uptimeMs\":"; json += nowMs;
  json += ",\"state\":\""; json += stateName(out.state);
  json += "\",\"face\":\""; json += expressionName(out.expression);
  json += "\",\"light\":\""; json += lightName(out.light);
  json += "\",\"greetings\":"; json += out.greetings;
  json += ",\"pan\":{\"commandedDeg\":"; json += String(pan.commanded(), 1);
  json += ",\"feedback\":false,\"driven\":"; json += (AL_BASHIR_BENCH_MOTION && !motionDisabled) ? "true" : "false";
  json += ",\"inhibited\":"; json += pan.inhibited() ? "true" : "false";
  json += "},\"range\":{\"known\":"; json += lastRange.known ? "true" : "false";
  json += ",\"cm\":"; json += lastRange.known ? String(lastRange.cm, 0) : String("null");
  json += ",\"sector\":"; json += lookingSector();
  json += ",\"ageMs\":"; json += rangeAtMs ? nowMs - rangeAtMs : 0;
  json += ",\"present\":"; json += presenceState.present ? "true" : "false";
  json += ",\"sceneCalibrated\":"; json += scene.calibrated(1) ? "true" : "false";
  json += "},\"climate\":{\"status\":\"";
  json += climate.status() == ClimateStatus::Ok ? "ok" : climate.status() == ClimateStatus::Warm ? "warm" : climate.status() == ClimateStatus::SensorFault ? "sensor-fault" : "unknown";
  json += "\",\"tempC\":"; json += climate.hasReading() ? String(sample.tempC, 1) : String("null");
  json += ",\"humidity\":"; json += climate.hasReading() ? String(sample.humidity, 0) : String("null");
  json += ",\"ageMs\":"; json += climate.ageMs(nowMs);
  json += "},\"imu\":{\"class\":\""; json += motionName(m.cls);
  json += "\",\"calibrated\":"; json += m.calibrated ? "true" : "false";
  json += ",\"rollDeg\":"; json += String(m.rollDeg, 1);
  json += ",\"pitchDeg\":"; json += String(m.pitchDeg, 1);
  json += ",\"tiltDeg\":"; json += String(m.tiltDeg, 1);
  json += ",\"rateDps\":"; json += String(m.rateDps, 1);
  json += ",\"vibrationRmsG\":"; json += String(m.vibrationRmsG, 3);
  json += ",\"vibrationPeakG\":"; json += String(m.vibrationPeakG, 3);
  json += ",\"ageMs\":"; json += m.sampleAgeMs;
  json += ",\"selfInduced\":"; json += m.selfInduced ? "true" : "false";
  json += ",\"needsOwnerAck\":"; json += m.needsOwnerAck ? "true" : "false";
  json += "},\"privacy\":{\"micMuted\":"; json += inputs.micMuted ? "true" : "false";
  json += ",\"capturing\":"; json += out.wantCapture ? "true" : "false";
  json += ",\"audioBuilt\":"; json += AL_BASHIR_BENCH_AUDIO ? "true" : "false";
#if AL_BASHIR_BENCH_AUDIO
  json += ",\"microphoneLevel\":"; json += microphoneLevel;
#endif
  json += "},\"network\":{\"mode\":\""; json += stationMode ? "shop-wifi" : "own-access-point";
  json += "\",\"gateway\":"; json += (cueAtMs != 0 && nowMs - cueAtMs < CUE_FRESH_MS) ? "true" : "false";
  json += "},\"store\":{\"setupDone\":"; json += setupDone ? "true" : "false";
  json += ",\"afterHours\":"; json += afterHours ? "true" : "false";
  json += ",\"quiet\":"; json += quietMode ? "true" : "false";
  json += ",\"staffCalled\":"; json += staffCalled ? "true" : "false";
  json += "}}";
  sendJson(200, json);
}

void handleHelp() {                                       // the public help button: asks for a member of staff
  staffCalled = true;
  staffCalledMs = millis();
  Serial.println("[EVENT] staff call from the web page");
  sendJson(200, "{\"ok\":true}");
}

void handleLogin() {
  const uint32_t nowMs = millis();
  if (loginFailures >= LOGIN_TRIES && nowMs - loginLockMs < LOGIN_LOCK_MS) { sendJson(429, "{\"error\":\"locked\",\"retryAfterS\":60}"); return; }
  if (loginFailures >= LOGIN_TRIES) loginFailures = 0;
  const String given = hashOf(store.getString("salt", ""), server.arg("code"));
  if (!sameText(given, store.getString("code", ""))) {
    if (++loginFailures >= LOGIN_TRIES) loginLockMs = nowMs;
    Serial.println("[OWNER] a login with a wrong pairing code was refused");
    sendJson(403, "{\"error\":\"refused\"}");
    return;
  }
  loginFailures = 0;
  ownerToken = randomHex(16);
  ownerTokenMs = nowMs;
  sendJson(200, String("{\"token\":\"") + ownerToken + "\",\"validForS\":900}");
}

// Owner actions. A request can choose among these named actions only; none of them takes a pin or a raw angle.
void handleOwner() {
  const uint32_t nowMs = millis();
  if (!ownerSessionValid(nowMs)) { sendJson(401, "{\"error\":\"owner-login-required\"}"); return; }
  ownerTokenMs = nowMs;
  const String action = server.arg("do");
  bool ok = true;
  if (action == "calibrate-imu") motion.beginCalibration();
  else if (action == "calibrate-scene") {
    scene.clear(); presence.reset(); rangeFilter.clear();
    for (uint8_t i = 0; i < kSectors; ++i) store.remove(sceneKey(i));
    calibrateSceneStep = AL_BASHIR_BENCH_MOTION ? 1 : 2;            // without motion only the centre can be learned
    calibrateSceneMs = nowMs;
  }
  else if (action == "center") pan.request(0.0f);
  else if (action == "motion-off") motionDisabled = true;
  else if (action == "motion-on") motionDisabled = false;
  else if (action == "ack-tilt") motion.ownerAcknowledge();
  else if (action == "quiet-on") quietMode = true;
  else if (action == "quiet-off") quietMode = false;
  else if (action == "after-hours-on") afterHours = true;
  else if (action == "after-hours-off") afterHours = false;
  else if (action == "setup-done") { setupDone = true; store.putBool("setup", true); }
  else if (action == "warm-threshold") ok = climate.setWarmThreshold(server.arg("celsius").toFloat());
  else if (action == "logout") ownerToken = "";
  else ok = false;
  Serial.print("[OWNER] action "); Serial.print(ok ? action : String("refused")); Serial.println();
  sendJson(ok ? 200 : 400, ok ? "{\"ok\":true}" : "{\"error\":\"unknown-or-out-of-bounds\"}");
}

// Cues from the shop computer: "I am thinking", "a reply is ready", "the reply ended". They select among what the
// robot already knows how to show. No text, no angle and no pin comes in here.
void handleCue() {
  if (!sameText(server.header("X-Device-Token"), deviceToken)) { sendJson(401, "{\"error\":\"device-token-required\"}"); return; }
  const uint32_t nowMs = millis();
  cueAtMs = nowMs ? nowMs : 1;
  const String cue = server.arg("cue");
  if (cue == "thinking") cueThinking = true;
  else if (cue == "reply") cueReply = true;
  else if (cue == "done") cueDone = true;
  else if (cue != "alive") { sendJson(400, "{\"error\":\"unknown-cue\"}"); return; }
  sendJson(200, "{\"ok\":true}");
}

void startNetwork() {
#if defined(SHOP_WIFI_SSID) && defined(SHOP_WIFI_PASSWORD)
  WiFi.mode(WIFI_STA);
  WiFi.begin(SHOP_WIFI_SSID, SHOP_WIFI_PASSWORD);
  const uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 8000) delay(100);
  stationMode = WiFi.status() == WL_CONNECTED;
#endif
  if (!stationMode) {
    uint8_t mac[6];
    WiFi.macAddress(mac);
    const String name = String("Al-Bashir-") + hexOf(mac + 4, 2);
    WiFi.mode(WIFI_AP);
    WiFi.softAP(name.c_str(), apPassword.c_str());
    Serial.print("[NET] Own access point \""); Serial.print(name); Serial.print("\" at http://"); Serial.println(WiFi.softAPIP());
  } else {
    Serial.print("[NET] Joined the shop network at http://"); Serial.println(WiFi.localIP());
  }
}

}  // namespace

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(200);
  Serial.println();
  Serial.println("[BOOT] Al-Bashir store assistant - NanoKit Integrated ESP32 - bench-development firmware");

  pinMode(HEARTBEAT_LED_PIN, OUTPUT);
  pinMode(TALK_BUTTON_PIN, INPUT);                        // input-only Pins: the pull-ups are external resistors
  pinMode(MIC_MUTE_PIN, INPUT);
  pinMode(RANGE_TRIG_PIN, OUTPUT);
  digitalWrite(RANGE_TRIG_PIN, LOW);
  pinMode(RANGE_ECHO_PIN, INPUT);
  pinMode(CLIMATE_DATA_PIN, INPUT_PULLUP);
  ledcAttach(LED_RED_PIN, LED_PWM_HZ, LED_PWM_BITS);
  ledcAttach(LED_GREEN_PIN, LED_PWM_HZ, LED_PWM_BITS);
  ledcAttach(LED_BLUE_PIN, LED_PWM_HZ, LED_PWM_BITS);
#if AL_BASHIR_BENCH_MOTION
  ledcAttach(PAN_SERVO_PIN, SERVO_PWM_HZ, SERVO_PWM_BITS);
  writeServo(0.0f);                                       // centred; the head never sweeps to find its ends
  Serial.println("[HEAD] servo output on, centred, limits -45..45 deg until calibrated");
#else
  pinMode(PAN_SERVO_PIN, INPUT);                          // no pulse at all in the restricted bring-up mode
  Serial.println("[HEAD] restricted bring-up mode: motion is switched off at build time; the angle is calculated only");
#endif
#if AL_BASHIR_ENABLE_RANGE
  attachInterrupt(digitalPinToInterrupt(RANGE_ECHO_PIN), onEchoChange, CHANGE);
#endif

  // The radio is switched on before any secret is made: the chip's random generator takes its entropy from it.
  WiFi.mode(WIFI_STA);
  store.begin("al-bashir", false);
  // Recovery, by hand only: mute switch on and talk button held while power is applied makes new owner secrets.
  const bool recovery = digitalRead(MIC_MUTE_PIN) == LOW && digitalRead(TALK_BUTTON_PIN) == LOW;
  if (recovery) { delay(3000); }
  if (store.getString("code", "").length() == 0 || (recovery && digitalRead(TALK_BUTTON_PIN) == LOW)) makeOwnerSecrets(true);
  else { apPassword = store.getString("ap", ""); deviceToken = store.getString("device", ""); setupDone = store.getBool("setup", false); }

  uint8_t restored = 0;
  for (uint8_t i = 0; i < kSectors; ++i) if (store.isKey(sceneKey(i))) { scene.learnEmpty(i, {true, store.getFloat(sceneKey(i), kRangeMaxCm)}); ++restored; }
  Serial.print("[SCENE] empty scene known for "); Serial.print(restored); Serial.println(" of 3 directions (learned by the owner; learn it again after the robot was moved)");

  Wire.begin(I2C_SDA_PIN, I2C_SCL_PIN, 400000U);
  Wire.setTimeOut(20);                                    // a stuck bus costs 20 ms, not the whole loop
#if AL_BASHIR_ENABLE_DISPLAY
  Serial.println(face.begin(OLED_I2C_ADDRESS) ? "[FACE] display answered at 0x3C" : "[FACE] no display at 0x3C: the robot goes on without its eyes");
#endif
#if AL_BASHIR_ENABLE_IMU
  if (imu.begin(IMU_I2C_ADDRESS)) {
    motion.beginCalibration();                              // refused by the classifier when the base moves or leans: then the owner repeats it
    Serial.println("[IMU] MPU-6050 identified at 0x68; learning the upright position now: keep the robot still for two seconds");
  }
  else { Serial.print("[IMU] unavailable: "); Serial.println(imu.reason()); }
#endif

  filesystemReady = LittleFS.begin(false);                // never format here: a failed mount is reported
  Serial.println(filesystemReady ? "[WEB] LittleFS mounted." : "[WEB] LittleFS could not be mounted: run \"pio run -t uploadfs\".");
#if AL_BASHIR_BENCH_AUDIO
  Serial.println(audio.begin() ? "[AUDIO] I2S started: approved clips in /clips are played, the microphone level is read" : "[AUDIO] I2S did not start: the robot goes on without sound");
#else
  Serial.println("[AUDIO] switched off at build time: the face, the LED and the web page speak for the robot");
#endif
  startNetwork();
  const char *headers[] = {"X-Owner-Token", "X-Device-Token"};
  server.collectHeaders(headers, 2);
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/help", HTTP_POST, handleHelp);
  server.on("/api/owner/login", HTTP_POST, handleLogin);
  server.on("/api/owner/action", HTTP_POST, handleOwner);
  server.on("/api/cue", HTTP_POST, handleCue);
  server.onNotFound(handleFile);
  server.begin();
  headStoppedMs = millis();
}

void loop() {
  const uint32_t nowMs = millis();
  server.handleClient();

  // ---- buttons ------------------------------------------------------------------------------------------------
  if (readDebounced(talkButton, nowMs) && !talkButton.level) inputs.talkPressed = true;    // LOW = pressed
  readDebounced(muteSwitch, nowMs);
  inputs.talkHeld = !talkButton.level;
  inputs.micMuted = !muteSwitch.level;                                                     // LOW = muted

  // ---- sensors --------------------------------------------------------------------------------------------------
  serviceRange(nowMs);
#if AL_BASHIR_ENABLE_IMU
  if (nowMs - lastImuMs >= IMU_PERIOD_MS) {
    lastImuMs = nowMs;
#if AL_BASHIR_BENCH_AUDIO
    const bool sounding = audio.playing();                // the speaker shakes the base too
#else
    const bool sounding = false;
#endif
    motion.setSelfMotion(pan.moving() || nowMs - headStoppedMs < HEAD_SETTLE_MS || sounding, nowMs);
    const MotionState &m = motion.update(imu.read(nowMs));
    if (m.eventNew) {
      Serial.print("[EVENT] base motion: "); Serial.print(motionName(m.event));
      Serial.print(m.selfInduced ? " (while the robot itself moved or spoke)" : ""); Serial.print(" | tilt "); Serial.print(m.tiltDeg, 1); Serial.println(" deg");
    }
  }
#endif
#if AL_BASHIR_ENABLE_CLIMATE
  if (nowMs - lastClimateMs >= CLIMATE_PERIOD_MS) {
    lastClimateMs = nowMs;
    const ClimateStatus before = climate.status();
    const ClimateStatus now = climate.update(nowMs, readDht22(CLIMATE_DATA_PIN));
    if (now != before && now == ClimateStatus::Warm) Serial.println("[EVENT] ambient temperature stayed above the warm threshold (ambient air only; this is not fire detection)");
    if (now != before && now == ClimateStatus::SensorFault) Serial.println("[EVENT] climate sensor fault: no valid reading");
  }
#endif

  // ---- decisions --------------------------------------------------------------------------------------------------
  if (nowMs - lastLogicMs >= LOGIC_PERIOD_MS) {
    const uint32_t dtMs = nowMs - lastLogicMs;
    lastLogicMs = nowMs;
    const MotionState &m = motion.state();
    inputs.nowMs = nowMs;
    inputs.setupDone = setupDone;
    inputs.afterHours = afterHours;
    inputs.present = presenceState.present;
    inputs.presenceSector = presenceState.sector;
    inputs.gatewayOnline = cueAtMs != 0 && nowMs - cueAtMs < CUE_FRESH_MS;
    inputs.questionArrived = cueThinking;
    inputs.replyReady = cueReply;
    inputs.playbackDone = cueDone;
    inputs.panInhibited = m.panInhibit || motionDisabled;
    inputs.tilted = m.cls == MotionClass::Tilt || m.cls == MotionClass::SevereTilt || m.needsOwnerAck;
    inputs.dizzy = m.cls == MotionClass::Rotation;
    inputs.severeTilt = m.cls == MotionClass::SevereTilt || m.needsOwnerAck;
    inputs.warm = climate.status() == ClimateStatus::Warm;
    const uint32_t greetingsBefore = robot.outputs().greetings;
    const RobotOutputs &out = robot.step(inputs);
    inputs.talkPressed = inputs.presenceArrived = inputs.presenceDeparted = false;
    cueThinking = cueReply = cueDone = false;
    if (out.greetings != greetingsBefore) { Serial.print("[EVENT] greeting "); Serial.print(out.greetings); Serial.print(" | sector "); Serial.println(presenceState.sector); }
    if (out.phraseNew) {
      Serial.print("[SAY] "); Serial.println(phraseName(out.phrase));
#if AL_BASHIR_BENCH_AUDIO
      if (!quietMode && !audio.play(phraseName(out.phrase))) Serial.println("[AUDIO] no approved clip for this phrase: shown, not spoken");
#endif
    }
#if AL_BASHIR_BENCH_AUDIO
    if (out.wantCapture) microphoneLevel = audio.microphoneLevel();      // only after the talk button, never while muted
#endif
    if (staffCalled && nowMs - staffCalledMs > 20000) staffCalled = false;

    // The head: the state machine asks, the limiter decides. A tilted base or the motion switch holds it still.
    const bool wasMoving = pan.moving();
    pan.inhibit(inputs.panInhibited);
    if (calibrateSceneStep != 0) pan.request(angleOfSector(static_cast<uint8_t>(calibrateSceneStep - 1)));
    else pan.request(out.panTargetDeg);
    writeServo(pan.update(dtMs));
    if (wasMoving && !pan.moving()) headStoppedMs = nowMs;
    writeLight(staffCalled ? Light::Attention : out.light, nowMs);
  }

  // ---- the face: a new picture ten times per second, sent one page per pass -----------------------------------------
#if AL_BASHIR_ENABLE_DISPLAY
  if (nowMs - lastFaceMs >= 100) {
    lastFaceMs = nowMs;
    const bool blink = (nowMs % 4200) < 140;
    face.draw(robot.outputs().expression, pan.target() > pan.commanded() + 1 ? -1.0f : pan.target() < pan.commanded() - 1 ? 1.0f : 0.0f, blink, nowMs);
  }
  face.service();
#endif

#if AL_BASHIR_BENCH_AUDIO
  if (inputs.micMuted || quietMode) audio.stop();
  if (audio.service()) cueDone = true;                                   // the clip ended: the state machine may go on
#endif
  if (nowMs - lastReportMs >= REPORT_PERIOD_MS) { lastReportMs = nowMs; report(nowMs); }
  digitalWrite(HEARTBEAT_LED_PIN, (nowMs % 1000) < 40 ? HIGH : LOW);
}
