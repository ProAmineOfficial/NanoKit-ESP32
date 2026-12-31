# PlatformIO Example Engineering Standard

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

This standard applies to every new or substantially extended project inside `examples_on_platformio_and_circuit_studio/`. It is a project-authoring rule, not a background service or unattended watcher.

## Quality Benchmark

Use `examples_on_platformio_and_circuit_studio/ultrasonic_distance/` as the minimum documentation-quality benchmark. Adapt its structure to the real example; do not copy sections that do not apply.

A complete example should normally contain:

- `README.md` for the goal, learning outcomes, hardware, software, build, upload, and usage.
- `platformio.ini` for a reproducible PlatformIO environment.
- `src/main.cpp` or the project-owned source files.
- `docs/Wiring.md` for connection tables, electrical notes, and wiring order.
- `docs/Implementation_Guide.md` for the algorithm, pseudocode, flowchart, tests, troubleshooting, and exercises.
- `nanokit.yaml`, the hardware manifest: every component, bus, and pin with its status and the firmware constant (`symbol:`) that carries it.
- `images/connection-diagram.md` and `images/system-diagram.md`, generated from the manifest (never edited by hand).
- Project-local `assets/`, `include/`, `lib/`, and `test/` notes when those areas are used.
- `.genius/VALIDATION_REPORT.md` and `.genius/project.json`, generated validation output.

## Hardware Evidence

Classify every hardware item as one of the following:

1. **Confirmed**: supported by an exact datasheet, board reference, schematic, or verified test.
2. **Proposed**: technically suitable but not physically verified.
3. **Blocked/TODO**: missing exact module, pinout, voltage, address, orientation, driver, power, or test evidence.

Never invent GPIO assignments, NanoKit physical pin numbers, voltages, bus addresses, limits, or electrical characteristics. Keep Proposed and Blocked/TODO hardware disabled behind Feature Flags until verification succeeds.

For every Confirmed component, document:

- Exact module name and revision.
- Purpose, signal direction, protocol, supply voltage, and logic voltage.
- NanoKit physical pin, ESP32 GPIO, and module pin.
- I2C address or multiplexer channel, SPI CS, UART baud, PWM limits, or equivalent bus data.
- Pull-ups, level shifting, protection, common ground, and power source.
- Estimated current, mounting position, axis orientation, driver status, and Feature Flag.
- Evidence source such as a datasheet, schematic, product link, or measured test.

## Required Engineering Content

Document the bill of materials, complete pin map, wiring order, power distribution, communication buses, initialization sequence, normal algorithm, failure behavior, bring-up tests, safety checks, and troubleshooting steps that apply to the example.

Mermaid diagrams should cover the physical connection and firmware flow. Add system, power, bus, boot, or safety diagrams when the example is complex enough to require them.

## Genius Guides

`.genius/` is written by a real generator: `python tools/genius/generate.py` reads the example `nanokit.yaml`, validates every pin against `registry/nanokit-esp32.yaml` (flash pins, input-only pins, strapping pins, UART0, ADC2 with Wi-Fi, 5 V inputs, double assignment) and against the firmware constants, regenerates `images/connection-diagram.md`, `images/system-diagram.md`, and the marked pin tables in `README.md` and `docs/Wiring.md`, and records the generator, command, inputs, generation time, findings, and code evidence in `.genius/VALIDATION_REPORT.md` and `.genius/project.json`. Write "Pin 36 / GPIO5" in full everywhere; never abbreviate the NanoKit pin.

## Repository Registration

After explicitly creating, removing, or renaming an example, run:

```powershell
python tools/genius/generate.py
python tools/update_repository_index.py
```

Do not run repository registration for ordinary edits that do not change the project list.

## Validation

Before handoff, build the example, run available tests and documentation checks, inspect `git diff`, and use `git diff --name-only` to verify scope. Report modified files and Confirmed, Proposed, and Blocked/TODO hardware separately. Never commit or push unless explicitly requested.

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
- A project with logic worth walking through carries `nanokit.trace.yaml`: places in the code named by their text (never by a line number), at least one guided scenario whose illustrative values agree with the constants of the firmware, and live rules for the Serial output the firmware already prints. The worked example of this section is [`pwm_led_fade`](pwm_led_fade/nanokit.trace.yaml).
- `python tools/source_index.py` checks the trace file against the source and refreshes [the coverage table](../docs/circuit-studio/coverage.md); the pre-commit hook and GitHub Actions run it. A changed source line fails the check until the trace file is updated.
- A guided scenario is an explanation, not a test result. A Serial report is not proof that hardware acted. The panel sends nothing to a board, and breakpoints stay in PlatformIO with a JTAG probe ([Hardware debugging](../docs/software/hardware-debugging.md)).

## Shared parts in Circuit Studio

- Every component in `nanokit.yaml` names its type with `part: <id>` from `registry/parts.yaml`; several of the same in one card use `quantity:`, and small extra parts go under `also:`. Circuit Studio shows the part's original model when a reader rests the pointer on the card, and uses the same library when a visitor draws a design of their own (specification, section 14).
- A part that is not in the library yet is added there with its terminals and one original model (`tools/parts3d/models.py`), then `python tools/parts_library.py`. No copied product pictures.
