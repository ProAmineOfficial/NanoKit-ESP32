#!/usr/bin/env python3
# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar
# SPDX-License-Identifier: AGPL-3.0-only
"""Mock board: serves the web page from ../web_control and answers the same API as the firmware.

Use it to work on the page without a NanoKit on the desk:

    python test/mock_board.py            then open http://localhost:8080
    python test/mock_board.py 9000       another port

It follows the contract in docs/Web_API.md: GET /api/state, POST /api/device, POST /api/all-off.
The oven switches itself off after 60 minutes, as in the firmware. A touch on a pad can be imitated
with POST /mock/touch (id=oven|lamp|tv|ac), for example:

    curl -X POST -d "id=lamp" http://localhost:8080/mock/touch

Only the Python standard library is used.
"""
from __future__ import annotations

import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

DATA = Path(__file__).resolve().parents[1] / "web_control"
START = time.monotonic()
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "application/javascript; charset=utf-8"}
DEVICES = [
    {"id": "oven", "on": False, "since": 0.0, "source": "none", "auto_off": 60 * 60},
    {"id": "lamp", "on": False, "since": 0.0, "source": "none", "auto_off": 0},
    {"id": "tv", "on": False, "since": 0.0, "source": "none", "auto_off": 0},
    {"id": "ac", "on": False, "since": 0.0, "source": "none", "auto_off": 0},
]


def set_device(device: dict, on: bool, source: str) -> None:
    if device["on"] != on:
        device.update(on=on, since=time.monotonic(), source=source)


def state() -> dict:
    now = time.monotonic()
    devices = []
    for device in DEVICES:
        on_for = now - device["since"] if device["on"] else 0
        if device["on"] and device["auto_off"] and on_for >= device["auto_off"]:
            set_device(device, False, "timer")
            on_for = 0
        remaining = device["auto_off"] - on_for if device["on"] and device["auto_off"] else 0
        devices.append({"id": device["id"], "on": device["on"], "source": device["source"], "onSeconds": int(on_for),
                        "autoOffMinutes": device["auto_off"] // 60, "remainingSeconds": int(remaining),
                        "pad": "ready", "padValue": 40, "padRest": 42})
    return {"version": "1.0.0-mock", "uptime": int(now - START), "network": {"mode": "access-point", "ip": "127.0.0.1"}, "devices": devices}


class Handler(BaseHTTPRequestHandler):
    def reply(self, code: int, body: bytes, content_type: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def reply_state(self) -> None:
        self.reply(200, json.dumps(state()).encode(), "application/json")

    def do_GET(self) -> None:  # noqa: N802 (name required by http.server)
        path = self.path.split("?", 1)[0]
        if path == "/api/state":
            return self.reply_state()
        if path.endswith("/"):
            path += "index.html"
        target = (DATA / path.lstrip("/")).resolve()
        if DATA in target.parents and target.is_file():
            return self.reply(200, target.read_bytes(), TYPES.get(target.suffix, "text/plain; charset=utf-8"))
        self.reply(404, b"Not found", "text/plain")

    def do_POST(self) -> None:  # noqa: N802
        args = parse_qs(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode())
        device = next((d for d in DEVICES if d["id"] == (args.get("id") or [""])[0]), None)
        wanted = (args.get("state") or [""])[0]
        if self.path == "/api/all-off":
            for item in DEVICES:
                set_device(item, False, "web")
            return self.reply_state()
        if self.path == "/api/device" and device and wanted in ("on", "off", "toggle"):
            set_device(device, (not device["on"]) if wanted == "toggle" else wanted == "on", "web")
            return self.reply_state()
        if self.path == "/mock/touch" and device:
            set_device(device, not device["on"], "touch")
            return self.reply_state()
        self.reply(400, b'{"error":"use id=oven|lamp|tv|ac and state=on|off|toggle"}', "application/json")

    def log_message(self, fmt: str, *args) -> None:
        if "/api/state" not in (args[0] if args else ""):          # the page polls once per second: keep the log readable
            super().log_message(fmt, *args)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    print(f"Mock NanoKit Smart Home on http://localhost:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
