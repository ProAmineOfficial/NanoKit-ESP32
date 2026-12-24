---
name: nanokit-project-authoring
description: Author or update NanoKit ESP32 examples, applications, open-source projects and university or institute graduation projects using PlatformIO, Circuit Studio, Genius validation and the embedded web-control standard.
---

# NanoKit ESP32 Project Authoring

© 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir

Read the repository-root `PROJECT_SPECIFICATION.md`, relevant area `PROJECT_STANDARD.md`, and `registry/nanokit-esp32.yaml` before editing.

## Scope and workflow

1. Choose the correct area while preserving existing paths and public titles.
2. Use PlatformIO Arduino ESP32 firmware and a Genius `nanokit.yaml` manifest with evidence-based hardware statuses. Do not invent pins or measurements.
3. Follow the embedded web rule only when the ESP32 serves a web interface. The firmware root contains `web_control/` beside `src/`, `include/`, `lib/`, `test/` and `platformio.ini`. Include index.html, app.js, styles.css, manifest.json, README.md and assets/. Set `[platformio] data_dir = web_control` on separate lines and the verified filesystem in the environment. Mount it, serve files with correct MIME, preserve existing API/WebSocket protocol, report errors, and maintain safety interlocks. Do not duplicate or migrate existing UI without explicit request.
4. Use `pio run` and, when supported, `pio run -t buildfs`. Explain `upload` versus `uploadfs` when separate. Keep Circuit Studio firmware bundles and generated circuit views consistent with the hardware manifest.
5. Keep graduation projects under one common catalog for universities and institutes, with editable academic templates and actual student contribution, tests and results.
6. Run `python tools/genius/generate.py` and `python tools/update_repository_index.py` as applicable. Check tests, diff and CI. State unverified or blocked work honestly.
7. On methodology changes, synchronize this skill, AGENTS.md, master specification, area standards, and generators. Do not claim external skill updates or unattended work.

Public titles: Examples on PlatformIO & Circuit Studio; Applications on PlatformIO & Circuit Studio; Open Source Projects on PlatformIO & Circuit Studio; Graduation Projects for Universities and Institutes (PlatformIO & Circuit Studio integration).
