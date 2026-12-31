<div align="center">

# NanoKit-ESP32

**The official PlatformIO & Circuit Studio ecosystem for the NanoKit Integrated ESP32 Dev Board**

<p>
<strong>English</strong> ·
<a href="docs/i18n/README.zh-CN.md">简体中文</a> ·
<a href="docs/i18n/README.zh-TW.md">繁體中文</a> ·
<a href="docs/i18n/README.ja.md">日本語</a> ·
<a href="docs/i18n/README.ko.md">한국어</a> ·
<a href="docs/i18n/README.tr.md">Türkçe</a> ·
<a href="docs/i18n/README.ru.md">Русский</a> ·
<a href="docs/i18n/README.vi.md">Tiếng Việt</a> ·
<a href="docs/i18n/README.th.md">ไทย</a> ·
<a href="docs/i18n/README.de.md">Deutsch</a> ·
<a href="docs/i18n/README.es.md">Español</a> ·
<a href="docs/i18n/README.fr.md">Français</a> ·
<a href="docs/i18n/README.uk.md">Українська</a> ·
<a href="docs/i18n/README.pl.md">Polski</a> ·
<a href="docs/i18n/README.pt-BR.md">Português (Brasil)</a> ·
<a href="docs/i18n/README.ar.md">العربية</a> ·
<a href="docs/i18n/README.fa.md">فارسی</a> ·
<a href="docs/i18n/README.id.md">Bahasa Indonesia</a> ·
<a href="docs/i18n/README.it.md">Italiano</a> ·
<a href="docs/i18n/README.el.md">Ελληνικά</a> ·
<a href="docs/i18n/README.ml.md">മലയാളം</a> ·
<a href="docs/i18n/README.ur-Latn.md">Roman Urdu</a> ·
<a href="docs/i18n/README.ro.md">Română</a>
</p>

<p>
<a href="https://github.com/ProAmineOfficial/NanoKit-ESP32/stargazers"><img src="https://img.shields.io/github/stars/ProAmineOfficial/NanoKit-ESP32?style=social" alt="GitHub stars"></a>
<a href="https://github.com/ProAmineOfficial/NanoKit-ESP32/commits/main"><img src="https://img.shields.io/github/last-commit/ProAmineOfficial/NanoKit-ESP32" alt="Last commit"></a>
<a href="LICENSE"><img src="https://img.shields.io/github/license/ProAmineOfficial/NanoKit-ESP32" alt="License"></a>
<a href="https://github.com/ProAmineOfficial/NanoKit-ESP32/actions/workflows/platformio-build.yml"><img src="https://github.com/ProAmineOfficial/NanoKit-ESP32/actions/workflows/platformio-build.yml/badge.svg" alt="PlatformIO Build"></a>
<a href="https://github.com/ProAmineOfficial/NanoKit-ESP32/actions/workflows/repository-index.yml"><img src="https://github.com/ProAmineOfficial/NanoKit-ESP32/actions/workflows/repository-index.yml/badge.svg" alt="Genius Validation"></a>
</p>

<p>
<a href="https://proamineofficial.github.io/NanoKit-ESP32/"><img src="https://img.shields.io/badge/NanoKit%20site-open-2EA043?style=for-the-badge" alt="NanoKit site"></a>
<a href="https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/"><img src="https://img.shields.io/badge/Circuit%20Studio-open-86D2ED?style=for-the-badge" alt="Circuit Studio"></a>
</p>

<p>
<a href="https://proamine.tech"><img src="https://img.shields.io/badge/Website-proamine.tech-0A84FF" alt="Website proamine.tech"></a>
<a href="https://gitarchitecturediagram.com/ProAmineOfficial/NanoKit-ESP32"><img src="https://img.shields.io/badge/Architecture-Git%20Architecture%20Diagram-7B61FF" alt="Git Architecture Diagram"></a>
<img src="https://img.shields.io/badge/PlatformIO-Arduino%20ESP32-F5822A" alt="PlatformIO Arduino ESP32">
</p>

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

</div>

## <img src="assets/icons/fluent/page-facing-up.png" width="28" alt=""> NanoKit Integrated ESP32 Pinout Datasheet

![ESP32 Pinout (NanoKit Integrated ESP32) Datasheet](assets/images/nanokit-integrated-esp32-pinout-v2020-smd-tht.jpg)

NanoKit Integrated ESP32 Dev Board is an embedded development platform for IoT, AI, robotics, education, and professional prototyping. This repository is organized for PlatformIO & Circuit Studio examples, complete applications, open-source projects, graduation projects for universities and institutes, simulation resources, documentation, articles, tutorials, and reusable templates.

The NanoKit board is part of the wider UMT hardware vision, but this repository's firmware uses standard PlatformIO Arduino C++ and ESP32 GPIO numbers so every project compiles and runs directly in PlatformIO.

## <img src="assets/icons/fluent/bullseye.png" width="28" alt=""> Repository Mission

This is not a demo repository and not a template repository. It is the official long-term NanoKit-ESP32 ecosystem repository for educational and professional embedded systems development: every project teaches the code, the wiring, the algorithm, the NanoKit pin mapping, and the troubleshooting path.

See [PROJECT_SPECIFICATION.md](PROJECT_SPECIFICATION.md) for the master repository rules, growth model, example standards, documentation requirements, and Definition of Done.

## <img src="assets/icons/fluent/rocket.png" width="28" alt=""> Quick Start

1. Install [VS Code](https://code.visualstudio.com/) with the [PlatformIO IDE](https://platformio.org/install/ide?install=vscode) extension, or the PlatformIO Core CLI.
2. Clone the repository and open an example. [`digital_input_output`](examples_on_platformio_and_circuit_studio/digital_input_output/) is the first one to try: a button, an LED, and the onboard LED.
3. Connect NanoKit over USB, then build, upload, and open the Serial Monitor:

```bash
git clone https://github.com/ProAmineOfficial/NanoKit-ESP32.git
cd NanoKit-ESP32/examples_on_platformio_and_circuit_studio/digital_input_output
pio run --target upload
pio device monitor -b 115200
```

Every project README lists the parts, the NanoKit pin table, the wiring order, and the expected Serial Monitor output.

## <img src="assets/icons/fluent/file-folder.png" width="28" alt=""> Repository Layout

| Path | Purpose |
|---|---|
| [Examples on PlatformIO & Circuit Studio](examples_on_platformio_and_circuit_studio/README.md) | Focused PlatformIO examples without a user interface: one board feature, sensor, or module per example. |
| [Applications on PlatformIO & Circuit Studio](applications_on_platformio_and_circuit_studio/README.md) | Complete applications with a user interface, such as web apps served by NanoKit with buttons, sliders, and dashboards. |
| [Open Source Projects on PlatformIO & Circuit Studio](open_source_projects_on_platformio_and_circuit_studio/README.md) | Larger original NanoKit projects such as NanoKit Drone 4X, plus community, contributor, showcase, and hackathon areas. |
| [Graduation Projects for Universities and Institutes](graduation_projects_for_universities_and_institutes/README.md) | Unified engineering project workspaces for universities and institutes, with PlatformIO and Circuit Studio integration. |
| `tutorials/` | Beginner to advanced tutorials, project guides, and video link indexes. |
| `articles/` | Technical articles on embedded systems, IoT, AI, robotics, PlatformIO, NanoKit, and UMT. |
| `docs/` | Getting started, installation, hardware, software, API, troubleshooting, roadmap, architecture, and translations. |
| `registry/` | The NanoKit board as data: every header pin, GPIO, VR address, and electrical rule. |
| `tools/` | Repository automation: the Genius generator and the index generator. |
| `simulator/` | Web simulator, simulation engine, examples, and simulator assets. |
| `templates/` | Reusable templates for examples, applications, thesis work, and documentation. |
| `assets/` | Shared images, icons, logos, banners, and videos. |

## <img src="assets/icons/fluent/gear.png" width="28" alt=""> Hardware Manifests and Generated Documentation

Every example, application, open-source project, and graduation project describes its hardware once, in a `nanokit.yaml` manifest. `python tools/genius/generate.py` validates it against the board registry [`registry/nanokit-esp32.yaml`](registry/nanokit-esp32.yaml) and against the pin constants in the firmware, then regenerates:

- `images/circuit-view.svg`, an animated circuit view that draws every wire from a NanoKit Pin to the component pin on the real board artwork,
- `images/connection-diagram.md` and `images/system-diagram.md` with `Pin <NanoKit pin> / GPIO<n>` labels and Confirmed / Proposed / Blocked styling,
- the NanoKit pin table in each project README and the connection table in each `docs/Wiring.md`,
- `.genius/VALIDATION_REPORT.md` with the rules checked, the findings, and the code evidence.

![NanoKit Circuit View](applications_on_platformio_and_circuit_studio/smart_home_touch_control/images/circuit-view.svg)

A pin on the internal flash, an output on an input-only pin, a 5 V signal without level shifting, or a manifest that disagrees with the code stops the commit and the pull request. The reference project is [`examples_on_platformio_and_circuit_studio/ultrasonic_distance/`](examples_on_platformio_and_circuit_studio/ultrasonic_distance/). Schema and rules: [`tools/genius/README.md`](tools/genius/README.md). Design record: [`docs/software/genius-generator-spec.md`](docs/software/genius-generator-spec.md).

## <img src="assets/icons/fluent/bar-chart.png" width="28" alt=""> Generated Indexes

- [Repository Index](REPOSITORY_INDEX.md) summarizes the main repository areas and counts real projects (folders with a manifest).
- [Repository Tree](REPOSITORY_TREE.md) shows the generated file tree.
- [Project Backlog](docs/roadmap/project-backlog.md) lists every planned example, application, tutorial, and article in five waves; its Status column and the [roadmap summary](docs/roadmap/README.md) are refreshed automatically.
- Every PlatformIO project is compiled by the [PlatformIO Build workflow](.github/workflows/platformio-build.yml) on each push and pull request.

Run `python tools/genius/generate.py` and then `python tools/update_repository_index.py` after adding or changing a project. Enable the local hook once with `git config core.hooksPath .githooks`; the GitHub workflow runs the same two tools on every push to `main` and validates pull requests.

## <img src="assets/icons/fluent/deciduous-tree.png" width="28" alt=""> Interactive Repository Tree

The tree below is generated from the current repository contents. Select its title to expand or collapse it. The local pre-commit hook and the GitHub workflow refresh it automatically when projects or files are added, moved, or removed.

<details>
<summary><img src="assets/icons/fluent/downwards-button.png" width="18" alt=""> <strong>Open current NanoKit-ESP32 tree</strong></summary>

<!-- GENERATED_REPOSITORY_TREE:START -->
```text
NanoKit-ESP32/
|-- .agents/
|   `-- skills/
|       `-- nanokit-project-authoring/
|           `-- SKILL.md
|-- .claude/
|   `-- skills/
|       `-- nanokit-project-authoring/
|           `-- SKILL.md
|-- .githooks/
|   `-- pre-commit
|-- .github/
|   `-- workflows/
|       |-- deploy-documentation.yml
|       |-- platformio-build.yml
|       `-- repository-index.yml
|-- applications_on_platformio_and_circuit_studio/
|   |-- face_rotation_tracking_camera/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   `-- README.md
|   |   |-- esp32/
|   |   |   |-- docs/
|   |   |   |   |-- Implementation_Guide.md
|   |   |   |   `-- Wiring.md
|   |   |   |-- include/
|   |   |   |   `-- README.md
|   |   |   |-- lib/
|   |   |   |   `-- README.md
|   |   |   |-- src/
|   |   |   |   `-- main.cpp
|   |   |   |-- test/
|   |   |   |   `-- README.md
|   |   |   `-- platformio.ini
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- vision/
|   |   |   `-- README.md
|   |   |-- nanokit.yaml
|   |   `-- README.md
|   |-- industrial_monitoring/
|   |   `-- README.md
|   |-- smart_home_controller/
|   |   `-- README.md
|   |-- smart_home_touch_control/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   |-- README.md
|   |   |   `-- web-interface.png
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   |-- Safety.md
|   |   |   |-- Web_API.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   |-- README.md
|   |   |   `-- secrets.example.h
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   |-- mock_board.py
|   |   |   `-- README.md
|   |   |-- web_control/
|   |   |   |-- assets/
|   |   |   |   |-- icon-192.png
|   |   |   |   |-- icon-512.png
|   |   |   |   |-- web-control-app.css
|   |   |   |   `-- web-control-app.js
|   |   |   |-- app.js
|   |   |   |-- index.html
|   |   |   |-- manifest.json
|   |   |   |-- service-worker.js
|   |   |   `-- style.css
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- weather_station/
|   |   `-- README.md
|   |-- PROJECT_STANDARD.md
|   `-- README.md
|-- articles/
|   |-- ai/
|   |   `-- README.md
|   |-- embedded_systems/
|   |   `-- README.md
|   |-- iot/
|   |   `-- README.md
|   |-- nanokit/
|   |   `-- README.md
|   |-- platformio/
|   |   `-- README.md
|   |-- robotics/
|   |   `-- README.md
|   |-- umt_platform/
|   |   `-- README.md
|   `-- README.md
|-- assets/
|   |-- banners/
|   |   `-- .gitkeep
|   |-- icons/
|   |   |-- fluent/
|   |   |   |-- backhand-index-pointing-right.png
|   |   |   |-- bar-chart.png
|   |   |   |-- books.png
|   |   |   |-- brain.png
|   |   |   |-- building-construction.png
|   |   |   |-- bullseye.png
|   |   |   |-- check-mark-button.png
|   |   |   |-- deciduous-tree.png
|   |   |   |-- downwards-button.png
|   |   |   |-- e-mail.png
|   |   |   |-- electric-plug.png
|   |   |   |-- file-folder.png
|   |   |   |-- gear.png
|   |   |   |-- globe-showing-europe-africa.png
|   |   |   |-- globe-with-meridians.png
|   |   |   |-- graduation-cap.png
|   |   |   |-- hammer-and-wrench.png
|   |   |   |-- handshake.png
|   |   |   |-- helicopter.png
|   |   |   |-- laptop.png
|   |   |   |-- LICENSE
|   |   |   |-- light-bulb.png
|   |   |   |-- link.png
|   |   |   |-- locked-with-key.png
|   |   |   |-- memo.png
|   |   |   |-- movie-camera.png
|   |   |   |-- page-facing-up.png
|   |   |   |-- puzzle-piece.png
|   |   |   |-- robot.png
|   |   |   |-- rocket.png
|   |   |   |-- satellite-antenna.png
|   |   |   |-- scroll.png
|   |   |   |-- spiral-calendar.png
|   |   |   |-- star.png
|   |   |   |-- technologist.png
|   |   |   |-- telephone-receiver.png
|   |   |   `-- warning.png
|   |   `-- .gitkeep
|   |-- images/
|   |   |-- .gitkeep
|   |   |-- nanokit-integrated-esp32-board-top.webp
|   |   `-- nanokit-integrated-esp32-pinout-v2020-smd-tht.jpg
|   |-- logos/
|   |   `-- .gitkeep
|   |-- videos/
|   |   `-- .gitkeep
|   `-- README.md
|-- docs/
|   |-- api/
|   |   `-- README.md
|   |-- architecture/
|   |   `-- README.md
|   |-- audits/
|   |   |-- 2026-10-25-repository-audit.md
|   |   `-- 2026-12-31-circuit-studio-and-al-bashir-review.md
|   |-- circuit-studio/
|   |   |-- parts/
|   |   |   |-- at24c256.glb
|   |   |   |-- at24c256.webp
|   |   |   |-- bec-5v.glb
|   |   |   |-- bec-5v.webp
|   |   |   |-- bh1750.glb
|   |   |   |-- bh1750.webp
|   |   |   |-- bme280.glb
|   |   |   |-- bme280.webp
|   |   |   |-- buck-regulator-5v.glb
|   |   |   |-- buck-regulator-5v.webp
|   |   |   |-- buzzer.glb
|   |   |   |-- buzzer.webp
|   |   |   |-- dht22.glb
|   |   |   |-- dht22.webp
|   |   |   |-- dps310.glb
|   |   |   |-- dps310.webp
|   |   |   |-- emergency-stop.glb
|   |   |   |-- emergency-stop.webp
|   |   |   |-- esc-4in1.glb
|   |   |   |-- esc-4in1.webp
|   |   |   |-- esp32-cam.glb
|   |   |   |-- esp32-cam.webp
|   |   |   |-- float-switch.glb
|   |   |   |-- float-switch.webp
|   |   |   |-- gnss-ublox-m9n.glb
|   |   |   |-- gnss-ublox-m9n.webp
|   |   |   |-- hc-sr04.glb
|   |   |   |-- hc-sr04.webp
|   |   |   |-- i2c-module-generic.glb
|   |   |   |-- i2c-module-generic.webp
|   |   |   |-- icm-20948.glb
|   |   |   |-- icm-20948.webp
|   |   |   |-- ina219.glb
|   |   |   |-- ina219.webp
|   |   |   |-- ina226.glb
|   |   |   |-- ina226.webp
|   |   |   |-- inmp441.glb
|   |   |   |-- inmp441.webp
|   |   |   |-- ir-break-beam.glb
|   |   |   |-- ir-break-beam.webp
|   |   |   |-- led-5mm.glb
|   |   |   |-- led-5mm.webp
|   |   |   |-- level-shifter-4ch.glb
|   |   |   |-- level-shifter-4ch.webp
|   |   |   |-- limit-switch.glb
|   |   |   |-- limit-switch.webp
|   |   |   |-- lipo-battery.glb
|   |   |   |-- lipo-battery.webp
|   |   |   |-- max98357a.glb
|   |   |   |-- max98357a.webp
|   |   |   |-- micro-servo.glb
|   |   |   |-- micro-servo.webp
|   |   |   |-- microsd-spi.glb
|   |   |   |-- microsd-spi.webp
|   |   |   |-- mosfet-switch-module.glb
|   |   |   |-- mosfet-switch-module.webp
|   |   |   |-- mpu6050.glb
|   |   |   |-- mpu6050.webp
|   |   |   |-- ntc-10k-probe.glb
|   |   |   |-- ntc-10k-probe.webp
|   |   |   |-- oled-ssd1306-128x64.glb
|   |   |   |-- oled-ssd1306-128x64.webp
|   |   |   |-- ov2640-camera.glb
|   |   |   |-- ov2640-camera.webp
|   |   |   |-- pmw3901.glb
|   |   |   |-- pmw3901.webp
|   |   |   |-- potentiometer-10k.glb
|   |   |   |-- potentiometer-10k.webp
|   |   |   |-- power-distribution-board.glb
|   |   |   |-- power-distribution-board.webp
|   |   |   |-- push-button.glb
|   |   |   |-- push-button.webp
|   |   |   |-- reflectance-array-5ch.glb
|   |   |   |-- reflectance-array-5ch.webp
|   |   |   |-- relay-module-4ch-hw280.glb
|   |   |   |-- relay-module-4ch-hw280.webp
|   |   |   |-- resistor.glb
|   |   |   |-- resistor.webp
|   |   |   |-- rgb-led.glb
|   |   |   |-- rgb-led.webp
|   |   |   |-- sht31.glb
|   |   |   |-- sht31.webp
|   |   |   |-- slide-switch.glb
|   |   |   |-- slide-switch.webp
|   |   |   |-- soil-moisture-capacitive.glb
|   |   |   |-- soil-moisture-capacitive.webp
|   |   |   |-- speaker-small.glb
|   |   |   |-- speaker-small.webp
|   |   |   |-- stepper-28byj-48.glb
|   |   |   |-- stepper-28byj-48.webp
|   |   |   |-- stepper-driver-step-dir.glb
|   |   |   |-- stepper-driver-step-dir.webp
|   |   |   |-- tb6612fng.glb
|   |   |   |-- tb6612fng.webp
|   |   |   |-- tca9548a.glb
|   |   |   |-- tca9548a.webp
|   |   |   |-- tcs34725.glb
|   |   |   |-- tcs34725.webp
|   |   |   |-- touch-pad-coin.glb
|   |   |   |-- touch-pad-coin.webp
|   |   |   |-- touch-pad-foil.glb
|   |   |   |-- touch-pad-foil.webp
|   |   |   |-- uln2003-driver-board.glb
|   |   |   |-- uln2003-driver-board.webp
|   |   |   |-- vl53l1x.glb
|   |   |   |-- vl53l1x.webp
|   |   |   |-- voltage-divider-1k-2k.glb
|   |   |   |-- voltage-divider-1k-2k.webp
|   |   |   |-- wheel-encoder-quadrature.glb
|   |   |   `-- wheel-encoder-quadrature.webp
|   |   |-- vendor/
|   |   |   `-- esptool-js/
|   |   |       |-- bundle.js
|   |   |       |-- LICENSE
|   |   |       |-- LICENSE-atob-lite.md
|   |   |       |-- LICENSE-pako.txt
|   |   |       `-- README.md
|   |   |-- board-tools.css
|   |   |-- board-tools.js
|   |   |-- board-top.webp
|   |   |-- board.json
|   |   |-- catalog.js
|   |   |-- code-debug.css
|   |   |-- code-debug.js
|   |   |-- coverage.md
|   |   |-- debug-dock.css
|   |   |-- debug-dock.js
|   |   |-- design.js
|   |   |-- editor.css
|   |   |-- editor.js
|   |   |-- index.html
|   |   |-- parts-coverage.md
|   |   |-- parts-viewer.js
|   |   |-- parts.css
|   |   |-- parts.js
|   |   |-- parts.json
|   |   |-- README.md
|   |   |-- release.js
|   |   |-- studio-data.json
|   |   |-- studio.css
|   |   `-- studio.js
|   |-- getting_started/
|   |   `-- README.md
|   |-- hardware/
|   |   |-- nanokit-integrated-esp32-pinout.md
|   |   |-- README.md
|   |   `-- usb-driver.md
|   |-- i18n/
|   |   |-- README.ar.md
|   |   |-- README.de.md
|   |   |-- README.el.md
|   |   |-- README.es.md
|   |   |-- README.fa.md
|   |   |-- README.fr.md
|   |   |-- README.id.md
|   |   |-- README.it.md
|   |   |-- README.ja.md
|   |   |-- README.ko.md
|   |   |-- README.md
|   |   |-- README.ml.md
|   |   |-- README.pl.md
|   |   |-- README.pt-BR.md
|   |   |-- README.ro.md
|   |   |-- README.ru.md
|   |   |-- README.th.md
|   |   |-- README.tr.md
|   |   |-- README.uk.md
|   |   |-- README.ur-Latn.md
|   |   |-- README.vi.md
|   |   |-- README.zh-CN.md
|   |   `-- README.zh-TW.md
|   |-- installation/
|   |   `-- README.md
|   |-- roadmap/
|   |   |-- directory-migration.md
|   |   |-- project-backlog.md
|   |   `-- README.md
|   |-- software/
|   |   |-- genius-generator-spec.md
|   |   |-- hardware-debugging.md
|   |   |-- platformio-example-standard.md
|   |   `-- README.md
|   |-- troubleshooting/
|   |   `-- README.md
|   |-- docs-workstation.css
|   |-- docs-workstation.js
|   |-- index.html
|   `-- README.md
|-- examples_on_platformio_and_circuit_studio/
|   |-- analog_input_potentiometer/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- camera_tracking/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- deep_sleep_wakeup/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- digital_input_output/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- dual_core_tasks/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- hall_sensor/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- i2c_scanner/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- interrupts_and_timers/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- preferences_flash_storage/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- pwm_led_fade/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- stepper_motor_control/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- touch_sensor/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- ultrasonic_distance/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- .vscode/
|   |   |   `-- extensions.json
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- README.md
|   |   |-- lib/
|   |   |   `-- README.md
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- README.md
|   |   |-- .gitignore
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- PROJECT_STANDARD.md
|   `-- README.md
|-- graduation_projects_for_universities_and_institutes/
|   |-- 01_line_following_robot/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- line_following_robot-presentation.pptx
|   |   |   |-- line_following_robot-report.docx
|   |   |   |-- package.json
|   |   |   `-- project.yaml
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- line_logic.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_line_logic.cpp
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- 02_obstacle_avoidance_robot/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- obstacle_avoidance_robot-presentation.pptx
|   |   |   |-- obstacle_avoidance_robot-report.docx
|   |   |   |-- package.json
|   |   |   `-- project.yaml
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   |-- avoid_logic.h
|   |   |   `-- robot_base.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_avoid_logic.cpp
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- 03_vision_lane_following_robot/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- package.json
|   |   |   |-- project.yaml
|   |   |   |-- vision_lane_following_robot-presentation.pptx
|   |   |   `-- vision_lane_following_robot-report.docx
|   |   |-- camera_node/
|   |   |   |-- include/
|   |   |   |   `-- camera_pins.h
|   |   |   |-- src/
|   |   |   |   `-- main.cpp
|   |   |   |-- platformio.ini
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   |-- lane_logic.h
|   |   |   `-- robot_base.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_lane_logic.cpp
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- 04_maze_mapping_robot/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- maze_mapping_robot-presentation.pptx
|   |   |   |-- maze_mapping_robot-report.docx
|   |   |   |-- package.json
|   |   |   `-- project.yaml
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   |-- maze_logic.h
|   |   |   `-- robot_base.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_maze_logic.cpp
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- 05_cnc_xy_plotter/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- cnc_xy_plotter-presentation.pptx
|   |   |   |-- cnc_xy_plotter-report.docx
|   |   |   |-- package.json
|   |   |   `-- project.yaml
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- plotter_logic.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_plotter_logic.cpp
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- 06_cnc_digital_twin/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- cnc_digital_twin-presentation.pptx
|   |   |   |-- cnc_digital_twin-report.docx
|   |   |   |-- package.json
|   |   |   `-- project.yaml
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   |-- Web_Control.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   |-- twin_logic.h
|   |   |   `-- web_files.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_twin_logic.cpp
|   |   |-- web_control/
|   |   |   |-- assets/
|   |   |   |   |-- icon-192.png
|   |   |   |   |-- icon-512.png
|   |   |   |   |-- nanokit-ui.js
|   |   |   |   |-- web-control-app.css
|   |   |   |   `-- web-control-app.js
|   |   |   |-- app.js
|   |   |   |-- index.html
|   |   |   |-- manifest.json
|   |   |   |-- service-worker.js
|   |   |   `-- style.css
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- 07_smart_greenhouse/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- package.json
|   |   |   |-- project.yaml
|   |   |   |-- smart_greenhouse-presentation.pptx
|   |   |   `-- smart_greenhouse-report.docx
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   |-- Web_Control.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   |-- irrigation_logic.h
|   |   |   `-- web_files.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_irrigation_logic.cpp
|   |   |-- web_control/
|   |   |   |-- assets/
|   |   |   |   |-- icon-192.png
|   |   |   |   |-- icon-512.png
|   |   |   |   |-- nanokit-ui.js
|   |   |   |   |-- web-control-app.css
|   |   |   |   `-- web-control-app.js
|   |   |   |-- app.js
|   |   |   |-- index.html
|   |   |   |-- manifest.json
|   |   |   |-- service-worker.js
|   |   |   `-- style.css
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- 08_industrial_condition_monitor/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- industrial_condition_monitor-presentation.pptx
|   |   |   |-- industrial_condition_monitor-report.docx
|   |   |   |-- package.json
|   |   |   `-- project.yaml
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   |-- Web_Control.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   |-- vibration_logic.h
|   |   |   `-- web_files.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_vibration_logic.cpp
|   |   |-- web_control/
|   |   |   |-- assets/
|   |   |   |   |-- icon-192.png
|   |   |   |   |-- icon-512.png
|   |   |   |   |-- nanokit-ui.js
|   |   |   |   |-- web-control-app.css
|   |   |   |   `-- web-control-app.js
|   |   |   |-- app.js
|   |   |   |-- index.html
|   |   |   |-- manifest.json
|   |   |   |-- service-worker.js
|   |   |   `-- style.css
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- 09_smart_energy_monitor/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- package.json
|   |   |   |-- project.yaml
|   |   |   |-- smart_energy_monitor-presentation.pptx
|   |   |   `-- smart_energy_monitor-report.docx
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   |-- Web_Control.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   |-- energy_logic.h
|   |   |   `-- web_files.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_energy_logic.cpp
|   |   |-- web_control/
|   |   |   |-- assets/
|   |   |   |   |-- icon-192.png
|   |   |   |   |-- icon-512.png
|   |   |   |   |-- nanokit-ui.js
|   |   |   |   |-- web-control-app.css
|   |   |   |   `-- web-control-app.js
|   |   |   |-- app.js
|   |   |   |-- index.html
|   |   |   |-- manifest.json
|   |   |   |-- service-worker.js
|   |   |   `-- style.css
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- 10_smart_conveyor_sorter/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- package.json
|   |   |   |-- project.yaml
|   |   |   |-- smart_conveyor_sorter-presentation.pptx
|   |   |   `-- smart_conveyor_sorter-report.docx
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   `-- Wiring.md
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- include/
|   |   |   `-- sorter_logic.h
|   |   |-- src/
|   |   |   `-- main.cpp
|   |   |-- test/
|   |   |   `-- test_sorter_logic.cpp
|   |   |-- nanokit.yaml
|   |   |-- platformio.ini
|   |   `-- README.md
|   |-- nanokit_al_bashir_store_assistant/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- nanokit_al_bashir_store_assistant-presentation.pptx
|   |   |   |-- nanokit_al_bashir_store_assistant-report.docx
|   |   |   |-- package.json
|   |   |   `-- project.yaml
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   |-- Results_Sheet.md
|   |   |   |-- Web_Control.md
|   |   |   `-- Wiring.md
|   |   |-- firmware/
|   |   |   `-- platformio.ini
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- test/
|   |   |   `-- experiment_traces.cpp
|   |   |-- nanokit.yaml
|   |   `-- README.md
|   |-- nanokit_drone_4x/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- academic/
|   |   |   |-- figures/
|   |   |   |   `-- circuit-view.jpg
|   |   |   |-- nanokit_drone_4x-presentation.pptx
|   |   |   |-- nanokit_drone_4x-report.docx
|   |   |   |-- package.json
|   |   |   `-- project.yaml
|   |   |-- camera_node/
|   |   |   `-- platformio.ini
|   |   |-- docs/
|   |   |   |-- Implementation_Guide.md
|   |   |   |-- Web_Control.md
|   |   |   `-- Wiring.md
|   |   |-- firmware/
|   |   |   `-- platformio.ini
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- test/
|   |   |   |-- host/
|   |   |   |   `-- Arduino.h
|   |   |   `-- test_flight_logic.cpp
|   |   |-- nanokit.yaml
|   |   `-- README.md
|   |-- templates/
|   |   |-- README.md
|   |   `-- student.example.yaml
|   |-- PROJECT_STANDARD.md
|   `-- README.md
|-- open_source_projects_on_platformio_and_circuit_studio/
|   |-- community_projects/
|   |   `-- README.md
|   |-- contributor_projects/
|   |   `-- README.md
|   |-- hackathon_projects/
|   |   `-- README.md
|   |-- nanokit_al_bashir_store_assistant/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- docs/
|   |   |   |-- Bill_of_Materials.md
|   |   |   |-- Bring_Up.md
|   |   |   |-- Demo_Script_AR.md
|   |   |   |-- Gateway_Setup.md
|   |   |   |-- Implementation_Guide.md
|   |   |   |-- Local_Vibration_Monitoring.md
|   |   |   |-- Optional_Sensors.md
|   |   |   |-- Pairing_and_Recovery.md
|   |   |   |-- Power.md
|   |   |   |-- Privacy.md
|   |   |   |-- Safety.md
|   |   |   `-- Wiring.md
|   |   |-- firmware/
|   |   |   |-- .vscode/
|   |   |   |   `-- extensions.json
|   |   |   |-- include/
|   |   |   |   |-- al_bashir_pins.h
|   |   |   |   |-- climate_logic.h
|   |   |   |   |-- drivers.h
|   |   |   |   |-- motion_classifier.h
|   |   |   |   |-- motion_limiter.h
|   |   |   |   |-- presence_logic.h
|   |   |   |   |-- README.md
|   |   |   |   `-- robot_logic.h
|   |   |   |-- lib/
|   |   |   |   `-- README.md
|   |   |   |-- src/
|   |   |   |   `-- main.cpp
|   |   |   |-- test/
|   |   |   |   |-- README.md
|   |   |   |   `-- test_logic.cpp
|   |   |   |-- web_control/
|   |   |   |   |-- assets/
|   |   |   |   |   |-- icon-192.png
|   |   |   |   |   |-- icon-512.png
|   |   |   |   |   |-- web-control-app.css
|   |   |   |   |   `-- web-control-app.js
|   |   |   |   |-- app.js
|   |   |   |   |-- index.html
|   |   |   |   |-- manifest.json
|   |   |   |   |-- service-worker.js
|   |   |   |   `-- style.css
|   |   |   |-- .gitignore
|   |   |   |-- platformio.ini
|   |   |   `-- README.md
|   |   |-- gateway/
|   |   |   |-- al_bashir_gateway/
|   |   |   |   |-- providers/
|   |   |   |   |   |-- __init__.py
|   |   |   |   |   `-- openai_voice.py
|   |   |   |   |-- __init__.py
|   |   |   |   |-- __main__.py
|   |   |   |   |-- alerts.py
|   |   |   |   |-- auth.py
|   |   |   |   |-- catalog.py
|   |   |   |   |-- config.py
|   |   |   |   |-- dialogue.py
|   |   |   |   |-- importer.py
|   |   |   |   |-- robot_link.py
|   |   |   |   |-- server.py
|   |   |   |   |-- text.py
|   |   |   |   `-- watch.py
|   |   |   |-- tests/
|   |   |   |   |-- conftest.py
|   |   |   |   |-- test_auth.py
|   |   |   |   |-- test_catalog_and_alerts.py
|   |   |   |   |-- test_dialogue.py
|   |   |   |   |-- test_import.py
|   |   |   |   |-- test_server.py
|   |   |   |   `-- test_watch.py
|   |   |   |-- .env.example
|   |   |   |-- .gitignore
|   |   |   |-- README.md
|   |   |   `-- requirements-dev.txt
|   |   |-- images/
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   `-- system-diagram.md
|   |   |-- mechanical/
|   |   |   |-- head_bracket.scad
|   |   |   `-- README.md
|   |   |-- resources/
|   |   |   |-- pending_review/
|   |   |   |   `-- phrases.json
|   |   |   `-- reviewed/
|   |   |       |-- creator_profile.json
|   |   |       |-- demo_catalog.csv
|   |   |       `-- robot_phrases.json
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   `-- README.md
|   |-- nanokit_drone_4x_quadcopter/
|   |   |-- .genius/
|   |   |   |-- design.json
|   |   |   |-- project.json
|   |   |   |-- README.md
|   |   |   `-- VALIDATION_REPORT.md
|   |   |-- assets/
|   |   |   `-- README.md
|   |   |-- camera_node/
|   |   |   |-- include/
|   |   |   |   |-- audio_service.h
|   |   |   |   |-- camera_node_config.h
|   |   |   |   |-- camera_service.h
|   |   |   |   `-- recording_service.h
|   |   |   |-- src/
|   |   |   |   |-- audio_service.cpp
|   |   |   |   |-- camera_service.cpp
|   |   |   |   |-- main.cpp
|   |   |   |   `-- recording_service.cpp
|   |   |   |-- platformio.ini
|   |   |   `-- README.md
|   |   |-- docs/
|   |   |   |-- Architecture.md
|   |   |   |-- Bill_of_Materials.md
|   |   |   |-- Bluetooth_Protocol.md
|   |   |   |-- Calibration.md
|   |   |   |-- Camera_Audio_Node.md
|   |   |   |-- Camera_Integration.md
|   |   |   |-- Flight_Deck_Web_Control.md
|   |   |   |-- Open_Source_References.md
|   |   |   |-- PID_Tuning.md
|   |   |   |-- Safety.md
|   |   |   |-- Sensor_Integration.md
|   |   |   |-- Testing.md
|   |   |   |-- WiFi_WebSocket_Protocol.md
|   |   |   `-- Wiring.md
|   |   |-- firmware/
|   |   |   |-- .vscode/
|   |   |   |   `-- extensions.json
|   |   |   |-- include/
|   |   |   |   |-- config/
|   |   |   |   |   |-- board_config.h
|   |   |   |   |   `-- feature_flags.h
|   |   |   |   |-- control/
|   |   |   |   |   |-- flight_controller.h
|   |   |   |   |   |-- motor_mixer.h
|   |   |   |   |   `-- pid_controller.h
|   |   |   |   |-- core/
|   |   |   |   |   |-- flight_types.h
|   |   |   |   |   `-- safety_manager.h
|   |   |   |   |-- navigation/
|   |   |   |   |   `-- navigation_manager.h
|   |   |   |   |-- network/
|   |   |   |   |   `-- flight_link.h
|   |   |   |   |-- sensors/
|   |   |   |   |   `-- sensor_hub.h
|   |   |   |   |-- storage/
|   |   |   |   |   `-- config_store.h
|   |   |   |   `-- README.md
|   |   |   |-- lib/
|   |   |   |   `-- README.md
|   |   |   |-- src/
|   |   |   |   |-- control/
|   |   |   |   |   |-- flight_controller.cpp
|   |   |   |   |   `-- motor_mixer.cpp
|   |   |   |   |-- core/
|   |   |   |   |   |-- flight_types.cpp
|   |   |   |   |   `-- safety_manager.cpp
|   |   |   |   |-- navigation/
|   |   |   |   |   `-- navigation_manager.cpp
|   |   |   |   |-- network/
|   |   |   |   |   `-- flight_link.cpp
|   |   |   |   |-- sensors/
|   |   |   |   |   `-- sensor_hub.cpp
|   |   |   |   |-- storage/
|   |   |   |   |   `-- config_store.cpp
|   |   |   |   `-- main.cpp
|   |   |   |-- test/
|   |   |   |   `-- README.md
|   |   |   |-- web_control/
|   |   |   |   |-- assets/
|   |   |   |   |   |-- icon-192.png
|   |   |   |   |   |-- icon-512.png
|   |   |   |   |   |-- nanokit-drone-4x-reference.png
|   |   |   |   |   |-- web-control-app.css
|   |   |   |   |   `-- web-control-app.js
|   |   |   |   |-- app.js
|   |   |   |   |-- index.html
|   |   |   |   |-- manifest.json
|   |   |   |   |-- service-worker.js
|   |   |   |   `-- style.css
|   |   |   |-- .gitignore
|   |   |   `-- platformio.ini
|   |   |-- images/
|   |   |   |-- camera-wiring.md
|   |   |   |-- circuit-view.svg
|   |   |   |-- connection-diagram.md
|   |   |   |-- control-loop.md
|   |   |   |-- motor-layout.md
|   |   |   `-- system-diagram.md
|   |   |-- nanokit.trace.yaml
|   |   |-- nanokit.yaml
|   |   |-- project.yml
|   |   `-- README.md
|   |-- showcase_projects/
|   |   `-- README.md
|   |-- templates/
|   |   `-- README.md
|   |-- PROJECT_STANDARD.md
|   `-- README.md
|-- registry/
|   |-- catalog.yaml
|   |-- nanokit-esp32.yaml
|   |-- parts.yaml
|   `-- README.md
|-- simulator/
|   |-- assets/
|   |   `-- .gitkeep
|   |-- engine/
|   |   `-- README.md
|   |-- examples/
|   |   `-- README.md
|   |-- web/
|   |   `-- README.md
|   `-- README.md
|-- templates/
|   |-- application_template/
|   |   |-- web_control/
|   |   |   |-- assets/
|   |   |   |   |-- icon-192.png
|   |   |   |   |-- icon-512.png
|   |   |   |   |-- nanokit-ui.js
|   |   |   |   |-- web-control-app.css
|   |   |   |   `-- web-control-app.js
|   |   |   |-- app.js
|   |   |   |-- index.html
|   |   |   |-- manifest.json
|   |   |   |-- service-worker.js
|   |   |   `-- style.css
|   |   `-- README.md
|   |-- documentation_template/
|   |   `-- README.md
|   |-- example_template/
|   |   `-- README.md
|   |-- thesis_template/
|   |   `-- README.md
|   `-- README.md
|-- tools/
|   |-- academic/
|   |   |-- __init__.py
|   |   |-- blocks.py
|   |   |-- docx_kit.py
|   |   |-- flow.py
|   |   |-- model.py
|   |   |-- pptx_kit.py
|   |   |-- report.py
|   |   |-- scene.py
|   |   `-- slides.py
|   |-- genius/
|   |   |-- assets/
|   |   |   `-- nanokit-board-top.webp
|   |   |-- tests/
|   |   |   `-- test_generate.py
|   |   |-- circuit_view.py
|   |   |-- generate.py
|   |   |-- manifest_reference.py
|   |   `-- README.md
|   |-- parts3d/
|   |   |-- kit.py
|   |   `-- models.py
|   |-- tests/
|   |   |-- design_runner.js
|   |   |-- test_academic_package.py
|   |   |-- test_al_bashir.py
|   |   |-- test_circuit_studio_catalog.py
|   |   |-- test_circuit_studio_code_panel.py
|   |   |-- test_circuit_studio_debug_dock.py
|   |   |-- test_circuit_studio_editor.py
|   |   |-- test_firmware_bundle.py
|   |   |-- test_parts_library.py
|   |   |-- test_repository_index.py
|   |   |-- test_repository_standards.py
|   |   |-- test_shared_hardware.py
|   |   |-- test_source_index.py
|   |   `-- test_web_control.py
|   |-- academic_package.py
|   |-- firmware_bundle.py
|   |-- parts_library.py
|   |-- README.md
|   |-- site_release.py
|   |-- source_index.py
|   |-- sync_with_github.ps1
|   |-- update_repository_index.py
|   `-- web_control.py
|-- tutorials/
|   |-- advanced/
|   |   `-- README.md
|   |-- beginner/
|   |   `-- README.md
|   |-- intermediate/
|   |   `-- README.md
|   |-- projects/
|   |   `-- README.md
|   |-- video_links/
|   |   `-- README.md
|   `-- README.md
|-- .gitattributes
|-- .gitignore
|-- AGENTS.md
|-- CHANGELOG.md
|-- CLAUDE.md
|-- CONTRIBUTING.md
|-- DEVELOPMENT_CREDIT.md
|-- LICENSE
|-- NOTICE
|-- PROJECT_SPECIFICATION.md
|-- README.md
|-- REPOSITORY_INDEX.md
`-- REPOSITORY_TREE.md
```
<!-- GENERATED_REPOSITORY_TREE:END -->

</details>

## <img src="assets/icons/fluent/building-construction.png" width="28" alt=""> How the Repository Is Built

```mermaid
flowchart TD
  A[[PROJECT_SPECIFICATION.md]] --> B(Example and project standards)
  R[(registry/nanokit-esp32.yaml)] --> G
  P[/project nanokit.yaml/] --> G(Genius generator)
  S[/firmware pin constants/] --> G
  B --> F(Complete project folder)
  G --> D[[Connection and system diagrams]]
  G --> T[[README and Wiring pin tables]]
  G --> V[[.genius validation report]]
  F --> C(PlatformIO Build workflow)
  D --> F
  T --> F
  V --> F

  classDef document fill:#25243a,stroke:#9ca9ff,stroke-width:1.8px,color:#f6f8ff
  classDef process fill:#142735,stroke:#69d6ff,stroke-width:1.8px,color:#f2fbff
  classDef data fill:#183326,stroke:#7ccd91,stroke-width:1.8px,color:#f4fff6
  class A,D,T,V document
  class B,G,F,C process
  class R,P,S data
  linkStyle default stroke:#7e98aa,stroke-width:1.4px
```

## <img src="assets/icons/fluent/helicopter.png" width="28" alt=""> Featured Open-Source Project

[NanoKit Drone 4X (Quadcopter)](open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/README.md) is the repository's safety-first Quad-X flight-control reference. A NanoKit flight controller runs a 250 Hz control loop with Quad-X motor mixing and safety gates, a browser Flight Deck connects over Wi-Fi and WebSocket, and a second NanoKit runs an isolated camera and audio payload with no motor authority. The project is in bench development: propellers stay removed and motor output stays at the safe minimum until the ESC protocol is verified.

## <img src="assets/icons/fluent/check-mark-button.png" width="28" alt=""> Quality Contract

Official content in this repository should be production-ready, educational, complete, and maintainable.

- Do not leave directories empty as final work.
- Do not add placeholder content when real educational material can be provided.
- Build on existing work instead of overwriting it unnecessarily.
- Every example teaches the code, wiring, algorithm, pin mapping, and troubleshooting path.
- Every hardware example documents NanoKit pin numbers and ESP32 GPIO numbers, written in full as "Pin 36 / GPIO5".

Use [docs/software/platformio-example-standard.md](docs/software/platformio-example-standard.md) when creating or reviewing examples.

## <img src="assets/icons/fluent/hammer-and-wrench.png" width="28" alt=""> PlatformIO Baseline

PlatformIO projects use the ESP32 Arduino framework as the first public baseline:

```ini
[env:nanokit_esp32]
; espressif32 8.0.0 = Arduino-ESP32 core 3.3.12, pinned so a platform update cannot break the build
platform = espressif32 @ 8.0.0
board = esp32dev
framework = arduino
monitor_speed = 115200
upload_speed = 921600
```

Dedicated NanoKit board definitions can replace the generic `esp32dev` board profile as the hardware package evolves.

## <img src="assets/icons/fluent/scroll.png" width="28" alt=""> Firmware Rule

Official examples in this repository must use:

- PlatformIO
- Arduino framework for ESP32
- C++
- Markdown documentation
- Normal ESP32 GPIO numbers in source code

Do not use UMT SDK code or Virtual Register API code in PlatformIO examples.

## <img src="assets/icons/fluent/electric-plug.png" width="28" alt=""> Hardware Pinout

Use [docs/hardware/nanokit-integrated-esp32-pinout.md](docs/hardware/nanokit-integrated-esp32-pinout.md) as the source of truth for NanoKit pin numbers, ESP32 GPIO mappings, electrical notes, and warnings.

Every hardware example documents:

```text
NanoKit Pin -> GPIO -> Component Pin -> Description
```

Important restrictions:

- GPIO34, GPIO35, GPIO36, and GPIO39 are input-only.
- GPIO6, GPIO7, GPIO8, GPIO9, GPIO10, and GPIO11 are internal SPI flash pins and must not be used.
- GPIO0 is the BOOT pin.
- GPIO1 and GPIO3 are shared with USB Serial.
- EN is Reset / Enable and is not a GPIO.

## <img src="assets/icons/fluent/spiral-calendar.png" width="28" alt=""> Roadmap

The [Project Backlog](docs/roadmap/project-backlog.md) plans the library in five waves: board fundamentals, sensors and modules, web applications, protocols and cloud, and external modules. The [roadmap summary](docs/roadmap/README.md) shows how many projects of each wave are done.

## <img src="assets/icons/fluent/handshake.png" width="28" alt=""> Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first: it explains the project standards, the `nanokit.yaml` manifest, the pre-commit hook, and the license of contributions.

## <img src="assets/icons/fluent/globe-showing-europe-africa.png" width="28" alt=""> Translations

This README is available in 23 languages through the language bar at the top. The translations live in [`docs/i18n/`](docs/i18n/); when a translation and this English README differ, the English README is authoritative.

## <img src="assets/icons/fluent/telephone-receiver.png" width="28" alt=""> Support

- <img src="assets/icons/fluent/globe-with-meridians.png" width="20" alt=""> Website: [https://proamine.tech](https://proamine.tech)
- <img src="assets/icons/fluent/puzzle-piece.png" width="20" alt=""> Git Architecture Diagram: [https://gitarchitecturediagram.com](https://gitarchitecturediagram.com/ProAmineOfficial/NanoKit-ESP32)
- <img src="assets/icons/fluent/e-mail.png" width="20" alt=""> Email: `technology@proamine.tech`
- <img src="assets/icons/fluent/movie-camera.png" width="20" alt=""> TikTok: [@pro_amine](https://www.tiktok.com/@pro_amine)
- <img src="assets/icons/fluent/movie-camera.png" width="20" alt=""> YouTube: [@pro_amine](https://www.youtube.com/@pro_amine)

## <img src="assets/icons/fluent/locked-with-key.png" width="28" alt=""> License

NanoKit-ESP32 is licensed under the [GNU Affero General Public License v3.0 only](LICENSE) (`AGPL-3.0-only`), with additional terms under section 7 listed in [NOTICE](NOTICE):

- **Attribution:** every copy or modified version keeps the line "© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir" and states that it is based on NanoKit-ESP32 by Amine Saoud ibn al-Bashir (Pro_Amine LLC).
- **Modified versions** are marked as different from the original and are not presented as the official NanoKit-ESP32 repository.
- **Names:** no rights are granted to the names NanoKit, Pro_Amine, or UMT, or to their logos; a redistributed version uses its own name.
- **Network use:** if you run a modified version as a network service, the AGPL requires you to offer its source code to its users.

You are free to study, use, and modify this code for learning, teaching, research, and your own projects under these terms. Versions published before the switch to the AGPL were distributed under the Apache License 2.0. The Fluent Emoji icons in `assets/icons/fluent/` are © Microsoft Corporation under the MIT License.

<div align="center">

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

</div>
