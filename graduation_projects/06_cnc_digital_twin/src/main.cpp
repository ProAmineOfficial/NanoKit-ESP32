// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Three-Axis CNC Digital Twin and Motion Supervisor - reference firmware for NanoKit Integrated ESP32.
// It checks a job and SIMULATES its motion. In this baseline no step pulse is produced: the driver
// ENABLE line is held inactive and the position shown is the planned one, not a measured one.
// Status: compiles; validation and motion model are tested on a computer; NOT yet tested on hardware.
#include <Arduino.h>

#include "twin_logic.h"
#include "web_files.h"

namespace {

using namespace twin;

constexpr uint8_t X_STEP_PIN = 26;          // NanoKit Pin 37, GPIO26. Reserved: STEP of the X driver.
constexpr uint8_t X_DIR_PIN = 25;           // NanoKit Pin 3, GPIO25. Reserved: DIR of the X driver.
constexpr uint8_t Y_STEP_PIN = 27;          // NanoKit Pin 19, GPIO27. Reserved: STEP of the Y driver.
constexpr uint8_t Y_DIR_PIN = 14;           // NanoKit Pin 15, GPIO14. Reserved: DIR of the Y driver.
constexpr uint8_t Z_STEP_PIN = 18;          // NanoKit Pin 38, GPIO18. Reserved: STEP of the Z driver.
constexpr uint8_t Z_DIR_PIN = 19;           // NanoKit Pin 16, GPIO19. Reserved: DIR of the Z driver.
constexpr uint8_t DRIVERS_ENABLE_PIN = 13;  // NanoKit Pin 8, GPIO13. Held HIGH: the drivers stay disabled.
constexpr uint8_t ESTOP_PIN = 32;           // NanoKit Pin 7, GPIO32. Monitoring contact of the emergency stop.
constexpr uint8_t STATUS_LED_PIN = 2;       // NanoKit Pin 17, GPIO2. On while a job is being simulated.

constexpr bool ESTOP_CONTACT_FITTED = false;   // Set true once the monitoring contact is wired; a bare board then cannot run.
constexpr Envelope ENVELOPE = {{0.0f, 0.0f, -20.0f}, {200.0f, 150.0f, 40.0f}, 3000.0f, 2400.0f, 400.0f};
constexpr Point ORIGIN = {0.0f, 0.0f, 0.0f};
constexpr size_t JOB_TEXT_LIMIT = 8192;        // Largest job text accepted from the page.
constexpr size_t LINE_LIMIT = 96;
constexpr uint8_t ERROR_LIMIT = 8;             // Errors reported per job; the count still covers all of them.
constexpr uint32_t SERIAL_BAUD = 115200;
constexpr char AP_NAME[] = "NanoKit-CNC-Twin";    // Network the board creates.
constexpr char AP_PASSWORD[] = "nanokit-lab";     // WPA2 needs 8 characters or more. Change it before real use.

enum class State : uint8_t { Empty = 0, Ready = 1, Running = 2, Hold = 3, Done = 4, EmergencyStop = 5 };

WebServer server(80);
Job job;                        // The accepted job.
Job candidate;                  // The job being checked; it replaces `job` only when it has no error.
Simulator simulator;
State state = State::Empty;
float jobTotalSeconds = 0.0f;
float elapsedSeconds = 0.0f;
bool filesReady = false;
uint32_t lastStepMs = 0;

bool emergencyStopActive() { return ESTOP_CONTACT_FITTED && digitalRead(ESTOP_PIN) == HIGH; }

// Check the whole text line by line. Returns the JSON answer for the page.
String checkJob(const String& text) {
  candidate = Job{};
  Modal modal;
  char line[LINE_LIMIT + 1];
  size_t length = 0;
  bool overflow = false;
  uint16_t lineNumber = 1;
  uint16_t errorCount = 0;
  String errors = "[";
  auto finishLine = [&]() {
    line[length] = '\0';
    const Error error = overflow ? Error::Unsupported : addLine(line, lineNumber, modal, ENVELOPE, candidate);
    if (error != Error::None) {
      if (errorCount < ERROR_LIMIT) {
        if (errorCount > 0) errors += ",";
        errors += "{\"line\":" + String(lineNumber) + ",\"code\":" + String(static_cast<unsigned>(error)) + ",\"text\":\"";
        errors += overflow ? "line too long" : errorText(error);
        errors += "\"}";
      }
      ++errorCount;
    }
    length = 0;
    overflow = false;
    ++lineNumber;
  };
  for (size_t i = 0; i < text.length(); ++i) {
    const char c = text[i];
    if (c == '\n') finishLine();
    else if (c == '\r') continue;
    else if (length < LINE_LIMIT) line[length++] = c;
    else overflow = true;
  }
  if (length > 0 || overflow) finishLine();
  errors += "]";

  const bool accepted = errorCount == 0 && candidate.count > 0;
  if (accepted) {
    job = candidate;
    jobTotalSeconds = jobSeconds(job, ORIGIN, ENVELOPE.acceleration);
    elapsedSeconds = 0.0f;
    start(simulator, job, ORIGIN, ENVELOPE.acceleration);
    state = State::Ready;
  }
  String json = "{\"accepted\":" + String(accepted ? "true" : "false");
  json += ",\"segments\":" + String(candidate.count) + ",\"errorCount\":" + String(errorCount);
  json += ",\"seconds\":" + String(accepted ? jobTotalSeconds : 0.0f, 1) + ",\"errors\":" + errors + "}";
  return json;
}

void sendState() {
  const uint16_t line = (state == State::Running || state == State::Hold) && simulator.index < job.count
                            ? job.segments[simulator.index].line : 0;
  String json = "{\"state\":" + String(static_cast<unsigned>(state));
  json += ",\"x\":" + String(simulator.position.x, 2) + ",\"y\":" + String(simulator.position.y, 2);
  json += ",\"z\":" + String(simulator.position.z, 2);
  json += ",\"segment\":" + String(simulator.index) + ",\"segments\":" + String(job.count) + ",\"line\":" + String(line);
  json += ",\"elapsed\":" + String(elapsedSeconds, 1) + ",\"total\":" + String(jobTotalSeconds, 1);
  json += ",\"simulated\":true,\"outputs\":false";
  json += ",\"estopFitted\":" + String(ESTOP_CONTACT_FITTED ? "true" : "false") + "}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", json);
}

// The accepted toolpath as a list of points, for the drawing on the page.
void sendPath() {
  String json = "{\"envelope\":[" + String(ENVELOPE.minimum.x, 0) + "," + String(ENVELOPE.minimum.y, 0) + "," +
                String(ENVELOPE.minimum.z, 0) + "," + String(ENVELOPE.maximum.x, 0) + "," + String(ENVELOPE.maximum.y, 0) +
                "," + String(ENVELOPE.maximum.z, 0) + "],\"points\":[[0,0,0,1]";
  for (size_t i = 0; i < job.count; ++i) {
    const Segment& s = job.segments[i];
    json += ",[" + String(s.target.x, 2) + "," + String(s.target.y, 2) + "," + String(s.target.z, 2) + "," + String(s.rapid ? 1 : 0) + "]";
  }
  json += "]}";
  server.send(200, "application/json", json);
}

void refuse(const char* reason) { server.send(400, "application/json", String("{\"error\":\"") + reason + "\"}"); }

void routes() {
  server.on("/api/state", HTTP_GET, sendState);
  server.on("/api/path", HTTP_GET, sendPath);
  server.on("/api/job", HTTP_POST, []() {
    if (state == State::Running || state == State::Hold) { refuse("stop the running job first"); return; }
    const String text = server.arg("plain");                 // The raw request body.
    if (text.length() == 0) { refuse("the job is empty"); return; }
    if (text.length() > JOB_TEXT_LIMIT) { refuse("the job text is longer than 8192 characters"); return; }
    server.send(200, "application/json", checkJob(text));
  });
  server.on("/api/run", HTTP_POST, []() {
    if (emergencyStopActive()) { refuse("emergency stop is pressed"); return; }
    if (state != State::Ready && state != State::Done) { refuse("no checked job is ready"); return; }
    start(simulator, job, ORIGIN, ENVELOPE.acceleration);
    elapsedSeconds = 0.0f;
    lastStepMs = millis();
    state = State::Running;
    sendState();
  });
  server.on("/api/hold", HTTP_POST, []() {
    if (state == State::Running) state = State::Hold;
    sendState();
  });
  server.on("/api/resume", HTTP_POST, []() {
    if (emergencyStopActive()) { refuse("emergency stop is pressed"); return; }
    if (state == State::Hold) { state = State::Running; lastStepMs = millis(); }
    sendState();
  });
  server.on("/api/stop", HTTP_POST, []() {
    if (state == State::Running || state == State::Hold || state == State::EmergencyStop) {
      start(simulator, job, ORIGIN, ENVELOPE.acceleration);  // Back to the start of the job.
      elapsedSeconds = 0.0f;
      state = job.count > 0 ? State::Ready : State::Empty;
    }
    sendState();
  });
  server.onNotFound([]() {
    if (server.method() == HTTP_GET) web::sendFile(server, filesReady);
    else server.send(404, "text/plain", "Not found");
  });
}

}  // namespace

void setup() {
  pinMode(DRIVERS_ENABLE_PIN, OUTPUT);       // pinMode first, then write: core 3.x ignores a write before pinMode.
  digitalWrite(DRIVERS_ENABLE_PIN, HIGH);    // Drivers disabled, and nothing in this firmware changes that.
  for (const uint8_t pin : {X_STEP_PIN, X_DIR_PIN, Y_STEP_PIN, Y_DIR_PIN, Z_STEP_PIN, Z_DIR_PIN, STATUS_LED_PIN}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  pinMode(ESTOP_PIN, INPUT_PULLUP);

  Serial.begin(SERIAL_BAUD);
  Serial.println("\nNanoKit Three-Axis CNC Digital Twin and Motion Supervisor");
  Serial.println("(c) 2026 Pro_Amine LLC - Created & Developed by Amine Saoud ibn al-Bashir");
  Serial.println("Simulation only: the stepper outputs are disabled in this baseline.");
  filesReady = web::mountFiles();
  web::startAccessPoint(AP_NAME, AP_PASSWORD);
  routes();
  server.begin();
}

void loop() {
  server.handleClient();
  const uint32_t now = millis();
  if (emergencyStopActive() && (state == State::Running || state == State::Hold)) {
    state = State::EmergencyStop;            // The planned motion freezes where it is.
    Serial.println("[ESTOP] emergency stop pressed: simulation frozen");
  }
  if (state == State::Running && now - lastStepMs >= 20) {       // 50 model steps per second.
    const float seconds = (now - lastStepMs) / 1000.0f;
    lastStepMs = now;
    advance(simulator, job, seconds, ENVELOPE.acceleration);
    elapsedSeconds += seconds;
    if (simulator.finished) {
      state = State::Done;
      Serial.printf("[JOB] finished after %.1f s (planned %.1f s)\n", elapsedSeconds, jobTotalSeconds);
    }
  }
  digitalWrite(STATUS_LED_PIN, state == State::Running ? HIGH : LOW);
}
