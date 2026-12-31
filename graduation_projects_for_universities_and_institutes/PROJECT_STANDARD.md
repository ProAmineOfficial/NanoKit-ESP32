# Graduation Project Engineering Standard

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

This single standard applies to students at universities and technical institutes in `graduation_projects_for_universities_and_institutes/`, regardless of qualification. The academic depth, originality and assessment requirements remain those of the institution; a reference project is not by itself a doctoral contribution or completed thesis. It defines a reproducible academic project package; it is not a background automation service.

## Academic Project Package

Each graduation project includes:

- `README.md` with the problem statement, objectives, scope, requirements, architecture, and reproduction steps.
- Literature and design references with clear source attribution.
- Project-owned firmware, applications, internal libraries, configuration, datasets, and tests as applicable.
- Hardware inventory, bill of materials, cost assumptions, and procurement references.
- Complete wiring, pin mapping, power, grounding, protection, and bus documentation.
- Implementation guide with algorithms, pseudocode, flowcharts, initialization, and failure behavior.
- Experimental method, calibration procedure, test plan, acceptance criteria, results, limitations, and future work.
- Mermaid system, connection, power, communication, firmware-flow, boot, and safety diagrams as applicable.
- User, installation, build, upload, filesystem-upload, and Serial Monitor instructions where relevant.
- A `nanokit.yaml` hardware manifest and the `.genius/` reports it generates.

Use `examples_on_platformio_and_circuit_studio/ultrasonic_distance/` as the minimum detail benchmark for hardware-facing documentation, while expanding the academic material to fit the thesis or capstone objectives.

## Hardware Evidence

Classify every component as **Confirmed**, **Proposed**, or **Blocked/TODO**. Never invent NanoKit pins, ESP32 GPIOs, module revisions, voltages, addresses, electrical limits, or measured performance.

For every Confirmed component, document:

- Exact module name, revision, quantity, purpose, and evidence source.
- Module pin, direction, protocol, voltage, and logic level.
- NanoKit physical pin and ESP32 GPIO.
- Bus address or channel, SPI CS, UART baud, PWM limits, or equivalent configuration.
- Pull-ups, level shifting, protection, common ground, power source, and estimated current.
- Mounting location, axis orientation, driver, Feature Flag, calibration, and bring-up result.

Proposed and Blocked/TODO hardware must state the missing evidence and remain disabled until verification and testing succeed.

## Reproducibility and Safety

Document software versions, build environment, test equipment, calibration data, experiment conditions, expected outputs, failure handling, and safety constraints. Separate observed results from assumptions and future proposals.

## Genius Guides

`.genius/` is written by a real generator: `python tools/genius/generate.py` reads the project `nanokit.yaml`, validates every pin against `registry/nanokit-esp32.yaml` and the firmware constants, regenerates `images/connection-diagram.md`, `images/system-diagram.md`, and the marked pin tables, and records the generator, command, inputs, generation time, findings, and code evidence in `.genius/VALIDATION_REPORT.md` and `.genius/project.json`. Classify every component in the manifest as `confirmed`, `proposed`, or `blocked`; blocked components keep `gpio: null` and still appear in the diagrams.

## Repository Registration

Run `python tools/update_repository_index.py` only after explicitly creating, removing, or renaming a graduation project. Ordinary edits do not require repository registration.

## Validation

Build affected code, run available tests and documentation checks, inspect `git diff`, and verify scope with `git diff --name-only`. Report modified files, validation evidence, and Confirmed, Proposed, and Blocked/TODO hardware separately. Never commit or push unless explicitly requested.

## Project Structure

One catalog for all universities and institutes: `graduation_projects_for_universities_and_institutes/NN_project_name/`. There are no folders per qualification; the qualification is a field of the report.

```text
NN_project_name/
├── nanokit.yaml              hardware manifest (Genius)
├── platformio.ini            PlatformIO project, platform pinned
├── src/main.cpp              pins, timing, states
├── include/<name>_logic.h    calculations and decisions, no pin access
├── test/                     the same logic tested on a computer
├── web_control/              only when the board serves a web page (Web Control and Web Control App)
├── docs/                     Wiring.md, Implementation_Guide.md, Web_Control.md when there is an interface
├── images/                   circuit view and diagrams, generated
├── academic/
│   ├── project.yaml          design sheet: the source of the report and the presentation
│   ├── <name>-report.docx    generated, editable
│   ├── <name>-presentation.pptx
│   ├── figures/circuit-view.jpg
│   ├── package.json          what the two files were built from
│   └── student.yaml          optional, written by the student
└── README.md
```

A reference implementation that was not built and measured keeps `status: bench-development`, its external parts stay `proposed`, and every feature states its real status: tested on a computer, not tested on hardware, or not implemented. Do not mark a project `complete` until its implementation and validation justify it.

## Academic Documentation Standard

Every graduation project provides an editable Microsoft Word report and an editable PowerPoint presentation. Both are generated, so they always match the design sheet and the hardware manifest:

```bash
python -m pip install pyyaml python-docx python-pptx pillow
python tools/academic_package.py graduation_projects_for_universities_and_institutes/NN_project_name    # one project
python tools/academic_package.py                                        # every project that is out of date
python tools/academic_package.py --check                                # used by GitHub Actions
```

**Sources.** `academic/project.yaml` (title, abstract, problem, objectives, scope, bill of materials, theory with equations, flowchart, short overview flow for the slides, pseudocode, wiring notes, safety, calibration, experiments, limitations, future work), `nanokit.yaml`, the board registry and the generated circuit view. Edit the sheet, not the generated files, when the reference implementation changes.

**Word report.** Cover with university or institute, faculty, department, academic qualification, academic year, student names, team members and supervisors; original work and student contribution; abstract; contents; introduction; problem statement; literature review; engineering objectives; hardware architecture with a block diagram; bill of materials; electronic circuit diagrams with the circuit view and the tables of NanoKit pins, GPIOs and UMT virtual register addresses; software architecture; algorithms and mathematical explanations with the flowchart; implementation methodology; experimental methodology; calibration procedures; test results; discussion; limitations; conclusion; future improvements; references; appendices.

**PowerPoint presentation.** Title, outline, problem, objectives, system architecture, circuit view, pin mapping, bill of materials, software architecture, control flow, method and mathematics, interface, experiment plan, results, safety and limitations, conclusion, contribution, questions. Diagrams and flowcharts are native shapes that appear step by step; slides change with a fade. `--no-animations` builds a deck without them.

**Fields of the student.** Text in [brackets] is a field: institution, names, sources read, measured results, discussion and conclusion. Two ways to fill the cover: type into the files, or copy [`templates/student.example.yaml`](templates/student.example.yaml) to `academic/student.yaml`, fill it and run the tool again.

**Authorship and honesty.**

- The attribution of the reference implementation stays in the report, the presentation and the source files.
- The section "Original work and student contribution" separates what the reference provides from what the student did. A reference project submitted unchanged is not the student's work.
- The tool writes no measurement, no citation and no hardware result. Result tables are empty, the literature review lists topics and not sources, and the only checks reported are the ones the reference implementation really has.
- Cite reused code and every source that was read; never invent data or claim originality automatically.

## PlatformIO & Circuit Studio - Web Control and Web Control App

Follow [section 11 of the master specification](../PROJECT_SPECIFICATION.md#11-platformio-embedded-web-control-and-web-control-app-pwa) only for a project that serves a web page from the ESP32; do not add a web interface to a project that does not need one. The interface is one application, opened in a browser (Web Control) or installed (Web Control App):

- `web_control/` beside `src/`: `index.html`, `style.css`, `app.js`, `manifest.json`, `service-worker.js`, `assets/icon-192.png`, `assets/icon-512.png`, and the shared `assets/web-control-app.js` and `assets/web-control-app.css`. Start from [`templates/application_template/web_control/`](../templates/application_template/README.md). No second copy in `data/` or elsewhere.
- `platformio.ini`: `[platformio] data_dir = web_control` and `board_build.filesystem = littlefs`. The firmware mounts the filesystem without formatting it, serves the files with correct MIME types, keeps its API and WebSocket protocol, and keeps actuators safe when the connection is lost.
- `python tools/web_control.py --sync` after every change in `web_control/`; `python tools/web_control.py` checks every interface. The service worker stores interface files only: never a command, an API answer or live data.
- Build and upload are two steps each: `pio run` and `pio run -t buildfs`; `pio run -t upload` and `pio run -t uploadfs`. Circuit Studio uploads the web interface files only from a bundle whose addresses come from the build's own partition table.
- Plain `http://192.168.4.1` is not a secure address for a browser: Web Control must be complete there, without a service worker and without installation. Do not state that the app installs on a device that was not tested.

## Academic Edition of an Existing Project

An academic edition of a project that already exists in the repository (the first one is [`nanokit_drone_4x`](nanokit_drone_4x/README.md), built on the open-source NanoKit Drone 4X) describes and builds the reference implementation without copying it:

- `hardware_from:` in its `nanokit.yaml` reads the hardware of the original project; `sources:` on each firmware target names the folder of the original sources.
- Its `firmware/` folders hold only a `platformio.ini` that points PlatformIO at those sources (`src_dir`, `include_dir`, `lib_dir`, `test_dir`, `data_dir`) and repeats the original environment. No source file is copied; `python -m pytest tools/tests` fails when one is, or when the environments differ.
- It carries its own README, documents, tests of the decision logic, design sheet and academic package, keeps the attribution of the original project, and stays `bench-development` until someone builds and measures it.

## PlatformIO & Circuit Studio - Code, Guided Debug and Live Trace

Follow [section 13 of the master specification](../PROJECT_SPECIFICATION.md#13-code-guided-debug-and-live-trace-in-circuit-studio). Circuit Studio shows the source of every project beside its circuit:

- Every pin has one named constant in the firmware, and `nanokit.yaml` names it in `symbol:`. That is all a project needs to appear in the Code panel with its pins linked to the circuit.
- A project with logic worth walking through carries `nanokit.trace.yaml`: places in the code named by their text (never by a line number), at least one guided scenario whose illustrative values agree with the constants of the firmware, and live rules for the Serial output the firmware already prints. The worked example of this section is [`01_line_following_robot`](01_line_following_robot/nanokit.trace.yaml). The exported walkthrough may be added to a report as an explanation of the algorithm, labelled as illustrative; measurements are recorded separately by the student.
- `python tools/source_index.py` checks the trace file against the source and refreshes [the coverage table](../docs/circuit-studio/coverage.md); the pre-commit hook and GitHub Actions run it. A changed source line fails the check until the trace file is updated.
- A guided scenario is an explanation, not a test result. A Serial report is not proof that hardware acted. The panel sends nothing to a board, and breakpoints stay in PlatformIO with a JTAG probe ([Hardware debugging](../docs/software/hardware-debugging.md)).

## Shared parts in Circuit Studio

- Every component in `nanokit.yaml` names its type with `part: <id>` from `registry/parts.yaml`; several of the same in one card use `quantity:`, and small extra parts go under `also:`. Circuit Studio shows the part's original model when a reader rests the pointer on the card, and uses the same library when a visitor draws a design of their own (specification, section 14).
- A part that is not in the library yet is added there with its terminals and one original model (`tools/parts3d/models.py`), then `python tools/parts_library.py`. No copied product pictures.
