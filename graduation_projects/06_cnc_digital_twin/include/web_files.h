// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Web side of the firmware: the board's own Wi-Fi network and the files of web_control/,
// which PlatformIO packs into a LittleFS image (pio run --target uploadfs).
// Status: compiles; NOT yet tested on a board.
#pragma once

#include <Arduino.h>
#include <LittleFS.h>
#include <WebServer.h>
#include <WiFi.h>

namespace web {

// MIME type from the file extension, so the browser treats every file correctly.
inline const char* contentType(const String& path) {
  if (path.endsWith(".html")) return "text/html; charset=utf-8";
  if (path.endsWith(".css")) return "text/css; charset=utf-8";
  if (path.endsWith(".js")) return "application/javascript; charset=utf-8";
  if (path.endsWith("manifest.json")) return "application/manifest+json";
  if (path.endsWith(".json")) return "application/json";
  if (path.endsWith(".svg")) return "image/svg+xml";
  if (path.endsWith(".png")) return "image/png";
  if (path.endsWith(".ico")) return "image/x-icon";
  return "text/plain; charset=utf-8";
}

// Mount the filesystem. It is never formatted here: a failed mount is reported, not repaired silently.
inline bool mountFiles() {
  if (LittleFS.begin(false)) {
    if (LittleFS.exists("/index.html")) return true;
    Serial.println("[WEB] filesystem mounted but /index.html is missing: run 'pio run --target uploadfs'");
    return false;
  }
  Serial.println("[WEB] filesystem not mounted: run 'pio run --target uploadfs' once");
  return false;
}

// Answer any GET that is not an API route with the matching file of web_control/.
inline void sendFile(WebServer& server, bool filesReady) {
  String path = server.uri();
  if (path == "/") path = "/index.html";
  if (!filesReady) {
    server.send(503, "text/plain; charset=utf-8",
                "The web interface files are not on the board. Run: pio run --target uploadfs");
    return;
  }
  if (path.indexOf("..") >= 0 || !LittleFS.exists(path)) {
    server.send(404, "text/plain; charset=utf-8", "Not found: " + path);
    return;
  }
  File file = LittleFS.open(path, "r");
  server.sendHeader("Cache-Control", "no-cache");
  server.streamFile(file, contentType(path));   // Streamed from flash, not loaded into RAM.
  file.close();
}

// The board creates its own network, so the project works without a router or the internet.
inline void startAccessPoint(const char* name, const char* password) {
  WiFi.mode(WIFI_AP);
  if (!WiFi.softAP(name, password)) {
    Serial.println("[WEB] access point could not start");
    return;
  }
  Serial.printf("[WEB] network '%s', open http://%s/\n", name, WiFi.softAPIP().toString().c_str());
}

}  // namespace web
