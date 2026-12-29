---
name: nanokit-project-authoring
description: Author or update NanoKit ESP32 examples, applications, open-source projects and graduation projects for universities and institutes with PlatformIO, Circuit Studio, Genius validation, the academic package, the unified Web Control and Web Control App (PWA) standard, and the Code, Guided Debug and Live Trace data of Circuit Studio.
---

# NanoKit ESP32 Project Authoring

© 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir

Read the repository-root `PROJECT_SPECIFICATION.md`, the `PROJECT_STANDARD.md` of the area, and `registry/nanokit-esp32.yaml` before editing. The specification is authoritative; this skill is its working summary.

## 1. Place and name

1. Choose the area and keep its path: `examples_on_platformio_and_circuit_studio/`, `applications_on_platformio_and_circuit_studio/`, `open_source_projects_on_platformio_and_circuit_studio/`, `graduation_projects_for_universities_and_institutes/`. These names date from 2026-12-29; never write a former directory name (`docs/roadmap/directory-migration.md`).
2. Use the public titles exactly: Examples on PlatformIO & Circuit Studio; Applications on PlatformIO & Circuit Studio; Open Source Projects on PlatformIO & Circuit Studio; Graduation Projects for Universities and Institutes (with PlatformIO & Circuit Studio integration). PlatformIO is always named together with Circuit Studio and written as one word.

## 2. Hardware and firmware

1. PlatformIO with the Arduino framework, platform pinned as in the area standard. One named constant per pin, with the NanoKit Pin and GPIO in its comment.
2. Describe the hardware in `nanokit.yaml`. A pin, address, voltage or limit that is not backed by the registry, a datasheet or a test is `proposed` or `blocked`, never `confirmed`. Do not invent pins, component values or compatibility.
3. Run `python tools/genius/generate.py`; it validates the manifest and writes the circuit view, the diagrams and the pin tables. Never edit generated blocks by hand.

## 3. Web Control and Web Control App (only when the ESP32 serves a web page)

One interface, two ways to open it: Web Control in a browser and the installable Web Control App. Same files, same address, same API and WebSocket protocol, same safety logic in the firmware.

1. Start from `templates/application_template/web_control/`. Keep the folder beside `src/`:
   `web_control/index.html`, `style.css`, `app.js`, `manifest.json`, `service-worker.js`, `assets/icon-192.png`, `assets/icon-512.png`, `assets/web-control-app.js`, `assets/web-control-app.css`. No copy in `data/` or elsewhere, no documents inside the folder, no HTML in `main.cpp`.
2. `platformio.ini`: `[platformio] data_dir = web_control` and `board_build.filesystem = littlefs`. Keep the verified board, partition table and dependencies of an existing project.
3. Firmware: mount with `LittleFS.begin(false)` (never format automatically) and report a failure; serve `/` as `index.html`; correct MIME types, including `application/manifest+json`; existing endpoints unchanged; interlocks, time-outs and emergency stop on the board, independent of the browser.
4. Page: load `assets/web-control-app.css` and `assets/web-control-app.js`, place `<span data-web-control-app></span>` in the header, call `NanoKitApp.connected(true | false)` from the page's own link indicator. Write `manifest.json` for the project (id, name, short_name, description, start_url, scope, display, colours, two PNG icons).
5. Run `python tools/web_control.py --sync` after every change in `web_control/`: it copies the shared files and writes `service-worker.js` with a new cache name. Never edit the service worker by hand. It caches interface files only: never a command, an API answer, a safety state or live data; nothing is queued or replayed.
6. Plain `http://192.168.4.1` is not a secure address: no service worker and no full installation there. Web Control must be complete without them. Do not claim that the app installs on a device that was not tested.
7. Migrating an existing interface: move it, keep its features, design, animations, protocols and safety behaviour, and leave no duplicate.

## 4. Graduation projects

1. One catalog, `graduation_projects_for_universities_and_institutes/NN_name/`, no folders per qualification.
2. `academic/project.yaml` is the design sheet (abstract, problem, objectives, bill of materials, theory, flowchart, experiments, limitations). `python tools/academic_package.py` builds the editable Word report and PowerPoint presentation from it and from `nanokit.yaml`.
3. Institution, names, results, discussion and conclusion are fields for the student (`academic/student.yaml` or typed in the files). Keep the attribution of the reference implementation and separate it from the student's contribution. Never write a measurement, a citation or a hardware result that does not exist.
4. Keep decision logic in a header without pin access and test it on a computer (`test/`). Status of a reference implementation without bench results: `bench-development`.

## 5. Code, Guided Debug and Live Trace (every project)

Circuit Studio shows the source of a project beside its circuit and explains its behaviour (specification, section 13). The panel never operates a board.

1. Give every pin a named constant in the firmware and write that name as `symbol:` in `nanokit.yaml`. `python tools/source_index.py` then links the constant's definition and uses to the part and its wires, with no further work.
2. For a project with logic worth walking through (a threshold, a state machine, a control loop, a safety gate), write `nanokit.trace.yaml` beside `nanokit.yaml`. Start from the example in `docs/circuit-studio/README.md` or from `applications_on_platformio_and_circuit_studio/smart_home_touch_control/nanokit.trace.yaml`.
   - `anchors`: a place in the code, named by one line of its text (`find:`), with `occurrence:`, `through:` or `lines:` when needed. Never a line number.
   - `scenarios`: steps over those places, with `set:` for the values after the step, `parts:` and `signal:` for what lights up in the circuit, `say:` in plain words, and `ask:` where a prediction teaches. Values are illustrative: choose them so they agree with the constants of the firmware, and never present them as measurements.
   - `live`: rules for Serial lines the firmware already prints, in the syntax a browser reads (`(?<name>...)`), each with `examples:` copied from the output and an `evidence:` sentence. A report is not proof that a relay, a motor or a lamp acted.
3. Run `python tools/source_index.py`. It fails when a place is not found exactly once, when a value or a part is not described, or when a rule does not match its example; fix the trace file, never the tool's verdict. It refreshes `docs/circuit-studio/coverage.md`.
4. Take electrical facts from the project itself: the level that switches a relay comes from its firmware and manifest, not from a picture of another module.
5. Do not add a breakpoint, step or watch control: they need a JTAG probe and PlatformIO (`docs/software/hardware-debugging.md`). Do not make the panel connect, upload, reset or send anything. Flight scenarios are offline explanations.
6. An edition of an existing project copies nothing: `hardware_from: <folder>` in its manifest, `sources: <folder>` on each firmware target, and a `platformio.ini` whose `[platformio]` directory options point at the original sources with the same environment. It reuses the trace file of the project it builds on.

## 6. Check and report

1. `python tools/genius/generate.py`, `python tools/update_repository_index.py`, `python tools/web_control.py`, `python tools/academic_package.py --check`, `python tools/source_index.py --check`, `python -m pytest tools/genius/tests tools/tests -q`.
2. `pio run` for every affected project, and `pio run -t buildfs` when it has `web_control/`. Explain the two uploads: `pio run -t upload` and `pio run -t uploadfs`.
3. Report each item as confirmed, proposed, blocked, untested or verified. A browser check is not a hardware test, a compile outside PlatformIO is not a PlatformIO build, and a guided scenario is not an experiment.
4. When a rule changes, update `PROJECT_SPECIFICATION.md`, the area standards, `AGENTS.md`, `CLAUDE.md` and both copies of this skill (`.agents/skills/` and `.claude/skills/`) in the same task. Do not claim skill updates that were not made.
5. Do not push or merge into `main` without the owner's explicit authorization.
