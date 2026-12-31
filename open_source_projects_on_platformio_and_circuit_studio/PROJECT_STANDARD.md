# Open-Source Project Engineering Standard

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

This standard applies to every new or substantially extended project inside `open_source_projects_on_platformio_and_circuit_studio/`. It establishes the expected engineering package and does not claim unattended automation.

## Project Package

Each implemented project should be self-contained inside its project directory and normally include:

- `README.md` with purpose, scope, architecture, features, safety, build, upload, and usage.
- Project-owned firmware, applications, internal libraries, configuration, and tests.
- Hardware inventory and bill of materials.
- Complete NanoKit Pin to ESP32 GPIO to Module Pin connection tables.
- Wiring order, power distribution, grounding, protection, and power-budget documentation.
- Communication-bus maps for I2C, SPI, UART, PWM, I2S, SD, camera, audio, network, or control links that are actually used.
- Implementation guide, algorithm, pseudocode, initialization sequence, failure behavior, and troubleshooting.
- Standalone bring-up test and acceptance criteria for every component.
- Mermaid system, physical connection, power, bus, firmware-flow, boot, and failsafe diagrams as applicable.
- Project license and contribution information when required by the project.
- A `nanokit.yaml` hardware manifest and the `.genius/` reports it generates.

Use `examples_on_platformio_and_circuit_studio/ultrasonic_distance/` as the minimum documentation-detail benchmark for individual hardware connections, then expand it to match the project's complete architecture.

## Hardware Evidence

Classify every component as **Confirmed**, **Proposed**, or **Blocked/TODO**. Never invent pins, addresses, voltages, limits, module revisions, power data, or electrical behavior.

For every Confirmed component, document:

- Exact module name and revision, quantity, purpose, and evidence source.
- Module pin, signal direction, protocol, voltage, and logic level.
- NanoKit physical pin and ESP32 GPIO.
- I2C address or multiplexer channel, SPI CS, UART baud, PWM limits, or equivalent configuration.
- Pull-ups, level shifting, voltage dividers, isolation, protection, and common ground.
- Power source, estimated current, mounting location, and axis orientation.
- Driver status, Feature Flag, bring-up result, and validity gate.

A Proposed or Blocked/TODO item must state what is missing and remain disabled behind a Feature Flag until the evidence and test pass.

## System Integration

Document ownership of every actuator and data source, startup order, communication contracts, timeouts, reconnection, degraded modes, safe states, and emergency behavior. Safety-critical outputs must remain disabled during incomplete integration.

For repeated I2C addresses, document verified multiplexer channels or re-addressing. Verify the exact ESP32 module and runtime PSRAM before relying on PSRAM. Confirm motor-controller and actuator signal limits before enabling physical outputs.

## Genius Guides

`.genius/` is written by a real generator: `python tools/genius/generate.py` reads the project `nanokit.yaml`, validates every pin against `registry/nanokit-esp32.yaml` and the firmware constants, regenerates `images/connection-diagram.md`, `images/system-diagram.md`, and the marked pin tables, and records the generator, command, inputs, generation time, findings, and code evidence in `.genius/VALIDATION_REPORT.md` and `.genius/project.json`. Classify every component in the manifest as `confirmed`, `proposed`, or `blocked`; blocked components keep `gpio: null` and still appear in the diagrams.

## Repository Registration

After explicitly creating, removing, or renaming an open-source project, run:

```powershell
python tools/genius/generate.py
python tools/update_repository_index.py
```

Do not run registration for ordinary project edits that leave the project list unchanged.

## Validation

Build all affected targets, run available unit, integration, and documentation tests, inspect `git diff`, and verify scope with `git diff --name-only`. Report every modified file and separate Confirmed, Proposed, and Blocked/TODO hardware. Never commit or push unless explicitly requested.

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
- A project with logic worth walking through carries `nanokit.trace.yaml`: places in the code named by their text (never by a line number), at least one guided scenario whose illustrative values agree with the constants of the firmware, and live rules for the Serial output the firmware already prints. The worked example of this section is [`nanokit_drone_4x_quadcopter`](nanokit_drone_4x_quadcopter/nanokit.trace.yaml); its flight scenarios are offline explanations and Circuit Studio never sends a command to a flight controller.
- `python tools/source_index.py` checks the trace file against the source and refreshes [the coverage table](../docs/circuit-studio/coverage.md); the pre-commit hook and GitHub Actions run it. A changed source line fails the check until the trace file is updated.
- A guided scenario is an explanation, not a test result. A Serial report is not proof that hardware acted. The panel sends nothing to a board, and breakpoints stay in PlatformIO with a JTAG probe ([Hardware debugging](../docs/software/hardware-debugging.md)).

## Shared parts in Circuit Studio

- Every component in `nanokit.yaml` names its type with `part: <id>` from `registry/parts.yaml`; several of the same in one card use `quantity:`, and small extra parts go under `also:`. Circuit Studio shows the part's original model when a reader rests the pointer on the card, and uses the same library when a visitor draws a design of their own (specification, section 14).
- A part that is not in the library yet is added there with its terminals and one original model (`tools/parts3d/models.py`), then `python tools/parts_library.py`. No copied product pictures.
