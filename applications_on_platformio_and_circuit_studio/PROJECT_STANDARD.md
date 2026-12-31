# PlatformIO Application Engineering Standard

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

This standard applies to every new or substantially extended application inside `applications_on_platformio_and_circuit_studio/`. It defines the expected project package; it does not run automatically in the background.

## Application Package

A complete application should keep all implementation and documentation inside its own project path and normally include:

- A root `README.md` describing the problem, architecture, features, hardware, software, and operation.
- Reproducible PlatformIO configuration and project-owned source code for each firmware target.
- Project-local wiring and implementation guides for each hardware node.
- Communication contracts for Wi-Fi, BLE, WebSocket, UART, I2C, SPI, or other links.
- User-interface instructions when a web, desktop, or mobile controller exists.
- Bring-up tests, integration tests, failure behavior, safety rules, and troubleshooting.
- Mermaid connection, architecture, power, bus, boot, firmware-flow, and safety diagrams as applicable.
- A `nanokit.yaml` hardware manifest and the `.genius/` reports it generates.

Use `examples_on_platformio_and_circuit_studio/ultrasonic_distance/` as the minimum detail benchmark for each hardware-facing node, while adapting the material to the application's real architecture.

## Hardware Evidence

Every component must be classified as **Confirmed**, **Proposed**, or **Blocked/TODO**. Never invent NanoKit pins, ESP32 GPIOs, voltages, addresses, bus limits, module revisions, or electrical properties.

For every Confirmed component, record:

- Exact module and revision, purpose, and evidence source.
- Module pin, signal direction, protocol, supply voltage, and logic voltage.
- NanoKit physical pin and ESP32 GPIO.
- I2C address or TCA9548A channel, SPI CS, UART baud, PWM limits, or equivalent configuration.
- Pull-ups, level shifting, protection, common ground, power source, and estimated current.
- Mounting position, axis orientation, driver status, and Feature Flag when relevant.

Proposed and Blocked/TODO components must state exactly what evidence is missing and remain disabled until verification succeeds.

## Integration Documentation

Document every node and the links between nodes. Include data ownership, message formats, connection sequence, timeouts, reconnection behavior, validity gating, and the safe state entered when a link or sensor fails.

When repeated bus addresses exist, document the verified re-addressing sequence or multiplexer channels. Treat PSRAM as module-level hardware and verify the exact ESP32 module and runtime PSRAM size instead of proposing breadboard wiring.

## Genius Guides

`.genius/` is written by a real generator: `python tools/genius/generate.py` reads the project `nanokit.yaml`, validates every pin against `registry/nanokit-esp32.yaml` and the firmware constants, regenerates `images/connection-diagram.md`, `images/system-diagram.md`, and the marked pin tables, and records the generator, command, inputs, generation time, findings, and code evidence in `.genius/VALIDATION_REPORT.md` and `.genius/project.json`. Classify every component in the manifest as `confirmed`, `proposed`, or `blocked`; blocked components keep `gpio: null` and still appear in the diagrams.

## Repository Registration

Run `python tools/update_repository_index.py` only after explicitly creating, removing, or renaming an application. Ordinary application edits do not require repository registration.

## Validation

Build every affected firmware target, run available application and documentation tests, inspect `git diff`, and verify scope with `git diff --name-only`. Report modified files and hardware status groups separately. Never commit or push unless explicitly requested.

## PlatformIO & Circuit Studio - Web Control and Web Control App

Follow [section 11 of the master specification](../PROJECT_SPECIFICATION.md#11-platformio-embedded-web-control-and-web-control-app-pwa) only for a project that serves a web page from the ESP32; do not add a web interface to a project that does not need one. The interface is one application, opened in a browser (Web Control) or installed (Web Control App):

- `web_control/` beside `src/`: `index.html`, `style.css`, `app.js`, `manifest.json`, `service-worker.js`, `assets/icon-192.png`, `assets/icon-512.png`, and the shared `assets/web-control-app.js` and `assets/web-control-app.css`. Start from [`templates/application_template/web_control/`](../templates/application_template/README.md). No second copy in `data/` or elsewhere.
- `platformio.ini`: `[platformio] data_dir = web_control` and `board_build.filesystem = littlefs`. The firmware mounts the filesystem without formatting it, serves the files with correct MIME types, keeps its API and WebSocket protocol, and keeps actuators safe when the connection is lost.
- `python tools/web_control.py --sync` after every change in `web_control/`; `python tools/web_control.py` checks every interface. The service worker stores interface files only: never a command, an API answer or live data.
- Build and upload are two steps each: `pio run` and `pio run -t buildfs`; `pio run -t upload` and `pio run -t uploadfs`. Circuit Studio uploads the web interface files only from a bundle whose addresses come from the build's own partition table.
- Plain `http://192.168.4.1` is not a secure address for a browser: Web Control must be complete there, without a service worker and without installation. Do not state that the app installs on a device that was not tested.

## PlatformIO & Circuit Studio - Code, Guided Debug and Live Trace

Follow [section 13 of the master specification](../PROJECT_SPECIFICATION.md#13-code-guided-debug-and-live-trace-in-circuit-studio). Circuit Studio shows the source of every project beside its circuit:

- Every pin has one named constant in the firmware, and `nanokit.yaml` names it in `symbol:`. That is all a project needs to appear in the Code panel with its pins linked to the circuit.
- A project with logic worth walking through carries `nanokit.trace.yaml`: places in the code named by their text (never by a line number), at least one guided scenario whose illustrative values agree with the constants of the firmware, and live rules for the Serial output the firmware already prints. The worked example of this section is [`smart_home_touch_control`](smart_home_touch_control/nanokit.trace.yaml), with the touch path and the web path of the same lamp.
- `python tools/source_index.py` checks the trace file against the source and refreshes [the coverage table](../docs/circuit-studio/coverage.md); the pre-commit hook and GitHub Actions run it. A changed source line fails the check until the trace file is updated.
- A guided scenario is an explanation, not a test result. A Serial report is not proof that hardware acted. The panel sends nothing to a board, and breakpoints stay in PlatformIO with a JTAG probe ([Hardware debugging](../docs/software/hardware-debugging.md)).

## Shared parts in Circuit Studio

- Every component in `nanokit.yaml` names its type with `part: <id>` from `registry/parts.yaml`; several of the same in one card use `quantity:`, and small extra parts go under `also:`. Circuit Studio shows the part's original model when a reader rests the pointer on the card, and uses the same library when a visitor draws a design of their own (specification, section 14).
- A part that is not in the library yet is added there with its terminals and one original model (`tools/parts3d/models.py`), then `python tools/parts_library.py`. No copied product pictures.
