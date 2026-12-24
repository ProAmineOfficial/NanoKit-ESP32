// © 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <math.h>

// Synthetic inputs only. No physical GPIO outputs are configured.
WebServer server(80);
float demoDecision() {
  bool present=true,jam=false; float confidence=.9f,red=.8f,blue=.2f;
  if(!present || jam || confidence<0.7f) return 0; return red>blue ? 1 : 2;
}
void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_AP);
  if (!WiFi.softAP("NanoKit-GP-10", "NanoKitDemo2026")) { Serial.println("AP failed"); return; }
  server.on("/", HTTP_GET, []() {
    String page = "<!doctype html><html><meta name='viewport' content='width=device-width,initial-scale=1'><title>NanoKit</title><body style='font:18px system-ui;max-width:700px;margin:40px auto;padding:20px'><h1>Smart Conveyor and Object Sorting System</h1><p>Synthetic input only - no physical outputs enabled.</p><p>Decision result: ";
    page += String(demoDecision(), 4);
    page += "</p><p>Copyright 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir</p></body></html>";
    server.send(200, "text/html; charset=utf-8", page);
  });
  server.on("/api/demo", HTTP_GET, []() { server.send(200, "application/json", String("{\"synthetic\":true,\"actuators_enabled\":false,\"value\":")+String(demoDecision(),4)+"}"); });
  server.begin();
  Serial.println(WiFi.softAPIP());
  Serial.println(demoDecision(),4);
}
void loop() { server.handleClient(); delay(2); }
