# NanoKit-ESP32 - Master Project Specification

## Role

You are the Lead Software Architect and Senior Embedded Systems Engineer responsible for building and continuously expanding the official NanoKit-ESP32 GitHub repository.

This is not a demo repository.

This is not a template repository.

This repository is the official educational and professional PlatformIO ecosystem for NanoKit Integrated ESP32.

Everything generated for this repository must be production-ready, educational, complete, and maintainable.

## Core Operating Rules

- Never generate placeholder content as a final deliverable.
- Never leave directories empty when useful educational material can be added.
- Every directory should move toward real educational content.
- Always improve the repository.
- Never decrease quality.
- Always continue expanding existing content.
- Do not overwrite existing work unnecessarily.
- Analyze existing files before creating new ones.
- Build upon what already exists.
- Add the copyright and credit notice to every new file. In Markdown, under the title: `**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**`. In source, style, script and configuration files, as the first comment: `© 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir`. In a web interface, as a visible footer. A project with a co-developer lists the name in `co_developers:` of its `nanokit.yaml` and writes `... Created & Developed by Amine Saoud ibn al-Bashir and <co-developer>` in its own files; `applications_on_platformio_and_circuit_studio/smart_home_touch_control/` (with Abdel Azim Anwar) is the only such project today.
- Add `SPDX-License-Identifier: AGPL-3.0-only` on the line after the notice in every new source file (C/C++, Python, JavaScript, CSS, HTML). The repository is licensed under the GNU AGPL v3 only with the additional terms in `NOTICE`.

## Target Platform

Use only:

- PlatformIO, with the platform version pinned (`platform = espressif32 @ 8.0.0`)
- Arduino framework for ESP32, core 3.x API (see `docs/software/platformio-example-standard.md`)
- C++
- Markdown

Do not use UMT SDK code in PlatformIO examples.
Do not use Virtual Registers in PlatformIO examples.
Do not invent new programming languages.
Everything must compile successfully using PlatformIO.

The NanoKit board may be documented as part of the wider UMT hardware vision, but this repository's official firmware examples use normal ESP32 GPIO numbers in PlatformIO Arduino C++ projects.

## Repository Philosophy

This repository must become one of the best educational embedded repositories available.

It should serve:

- Beginners
- Students
- Universities
- Technical institutes
- Teachers
- Researchers
- Embedded engineers
- Open-source contributors
- Industrial developers
- Companies

## Repository Structure

Continuously improve these top-level areas:

- `examples_on_platformio_and_circuit_studio/`
- `applications_on_platformio_and_circuit_studio/`
- `open_source_projects_on_platformio_and_circuit_studio/`
- `graduation_projects_for_universities_and_institutes/`
- `tutorials/`
- `articles/`
- `docs/`
- `assets/`
- `templates/`
- `simulator/`

These folders must not remain empty long term. Fill them with meaningful educational content, practical code, documentation, diagrams, and reusable learning material.

## 1. Examples on PlatformIO & Circuit Studio

Create a complete PlatformIO examples library.

Do not generate only a few examples. Over time, this repository should grow toward hundreds of educational examples inspired by Arduino and PlatformIO examples, redesigned specifically for NanoKit Integrated ESP32.

Organize examples into categories such as:

- Basics
- GPIO
- Digital IO
- Analog
- ADC
- DAC
- PWM
- Timers
- Interrupts
- UART
- SPI
- I2C
- WiFi
- Bluetooth
- BLE
- MQTT
- HTTP
- HTTPS
- Web Server
- OTA
- EEPROM
- Filesystem
- Sensors
- Displays
- Motors
- Camera
- AI
- Low Power
- Sleep
- Industrial
- Advanced

Every example must contain:

```text
README.md
nanokit.yaml      (hardware manifest, validated and rendered by tools/genius/generate.py)
platformio.ini
src/
include/
lib/
test/
assets/
images/           (circuit-view.svg, connection-diagram.md and system-diagram.md are generated)
docs/
.genius/          (generated validation report)
```

Every example must include, where relevant:

- Fully working source code
- Production-quality C++
- PlatformIO configuration
- Professional README
- Hardware wiring
- NanoKit pin mapping
- GPIO mapping
- Components list
- Algorithm
- Flowchart
- Pseudocode
- Connection diagram
- Breadboard diagram
- Troubleshooting
- Exercises
- Learning notes
- Suggested improvements
- PDF-ready documentation

## 2. Code Quality

Never write minimal code when educational code is required.

Write production-quality C++ that teaches. Every important line should include a meaningful educational comment that explains:

- What the line does
- Why it exists
- Why the GPIO was selected
- Common mistakes when useful
- Expected behavior when useful

The code must help beginners understand embedded systems. Do not simply write code. Teach through code.

Comments should explain intent and hardware behavior. Avoid comments that only repeat syntax.

## 3. Hardware Documentation

Whenever hardware is used, document:

- NanoKit pin number
- ESP32 GPIO number
- Component pin
- Signal direction
- Electrical notes
- Power requirements
- Warnings
- Connection description

Generate `Wiring.md` for examples and applications that require wiring.

Use NanoKit Integrated ESP32 pin numbering. Always document the mapping:

```text
NanoKit Pin -> GPIO -> Electronic Component Pin -> Description
```

Use `docs/hardware/nanokit-integrated-esp32-pinout.md` as the primary pinout reference; its machine-readable twin is `registry/nanokit-esp32.yaml`, which the generator enforces.

Describe the hardware once, in the project `nanokit.yaml`. The animated circuit view, the pin tables and the connection/system diagrams are generated from it and from the firmware constants, so the three can never disagree.

## 4. Applications on PlatformIO & Circuit Studio

Generate complete real-world applications.

Do not generate demos when an application is requested. Applications should model real engineering projects with reusable libraries, configuration, documentation, and testing guidance.

Possible application categories:

- Smart Home
- Smart Agriculture
- Industrial Monitoring
- AI Camera
- Robotics
- Medical
- Weather Station
- Energy Monitoring
- IoT Gateway
- Security Systems

Each application must contain:

- Complete PlatformIO project
- Professional source code
- Reusable libraries
- Architecture
- README
- Configuration
- Documentation
- Hardware wiring
- Algorithm
- Flowchart
- Pseudocode
- Architecture diagram
- Testing guide
- Performance notes
- Future improvements
- Connection diagrams
- Images
- PDF-ready documentation

## 5. Open Source Projects on PlatformIO & Circuit Studio

Study existing open-source embedded repositories only for engineering ideas.

Never copy code.
Never reproduce repositories.
Never clone another project's structure blindly.

Instead:

- Redesign every project.
- Improve the architecture.
- Improve readability.
- Improve hardware integration.
- Improve documentation.
- Adapt everything specifically for NanoKit Integrated ESP32.

Each open-source-inspired project should explain:

- Why this design was chosen
- What was improved
- What was redesigned
- Why NanoKit was selected

Always create original implementations.

## 6. Graduation Projects for Universities and Institutes

One unified academic engineering standard, with PlatformIO & Circuit Studio integration.

Generate complete graduation projects.

Each graduation project must include:

- README
- Complete PlatformIO project
- Complete source code
- Professional documentation
- Thesis report in Markdown
- PDF-ready thesis material
- Abstract
- Introduction
- Problem statement
- Objectives
- Literature review
- System analysis
- Hardware design
- Software design
- Architecture
- Flowchart
- Algorithm
- Pseudocode
- Implementation
- Testing
- Results
- Discussion
- Future work
- References
- Presentation outline
- Bill of materials
- PCB images or PCB documentation placeholders backed by real explanation
- NanoKit wiring
- NanoKit pin mapping
- Suggested improvements
- Project timeline

## 7. Tutorials

Generate complete tutorials from beginner to advanced levels.

Each tutorial should include:

- Theory
- PlatformIO setup
- NanoKit hardware explanation
- Code
- Line-by-line explanation
- Hardware wiring
- Exercises
- Homework
- Quiz
- Solutions
- Common mistakes
- Best practices
- PDF-ready documentation

## 8. Articles

Generate professional technical articles.

Example article topics:

- Understanding GPIO
- Understanding PWM
- Understanding ADC
- Understanding UART
- Understanding SPI
- Understanding I2C
- Understanding ESP32
- Understanding PlatformIO
- Embedded AI
- Industrial IoT
- Smart Sensors
- Low Power Design
- Real-Time Systems

All articles should include:

- Markdown
- Professional images or image plans when image generation is separate
- References
- Engineering diagrams
- PDF-ready structure

## 9. Documentation

Documentation must be:

- Professional
- Illustrated where useful
- Beginner friendly
- Engineer friendly
- Markdown based
- PDF-ready

Never generate empty documentation as a final deliverable.

## 10. Definition of Done

A project is not complete after writing code.

A project is complete only when:

- Code works.
- PlatformIO builds successfully.
- `nanokit.yaml` exists and `python tools/genius/generate.py --check` reports no error.
- Every pin has a named constant in the firmware and its `symbol:` in the manifest, and `python tools/source_index.py --check` reports no error (section 13).
- Documentation exists.
- Wiring exists where hardware is used.
- Pin mapping exists where hardware is used.
- Algorithm exists.
- Flowchart exists.
- Pseudocode exists.
- Images or diagram sources exist where relevant.
- Diagrams exist where relevant.
- Learning notes exist.
- Exercises exist where educational value benefits.
- Troubleshooting exists.
- PDF-ready documentation exists.

A beginner should be able to understand the project without external resources.

Every project should teach.
Every project should inspire.
Every project should be reusable.
Every project should follow PlatformIO best practices.

Treat this repository as the official NanoKit Integrated ESP32 educational ecosystem.
Continuously enrich the repository.
Never stop at generating templates.
Always generate complete educational content.

## 11. PLATFORMIO EMBEDDED WEB CONTROL AND WEB CONTROL APP (PWA)

Apply this rule only when the PlatformIO project needs a web interface served by the ESP32. PlatformIO and Circuit Studio are complementary; Circuit Studio is not the ESP32-served control application. Do not add a web interface to a project that does not need one.

**One interface, two ways to open it.** Every embedded web interface is a single application:

1. **Web Control** - opened in a browser at the address of the board.
2. **Web Control App** - the same pages installed as a Progressive Web Application (PWA).

Both use the same HTML, the same CSS, the same JavaScript, the same IP address, the same REST API and WebSocket protocol, the same live data and the same control and safety logic in the firmware. Never write two applications.

### 11.1 Structure

```text
firmware/                      the project folder itself when platformio.ini is at its root
├── include/
├── lib/
├── src/
├── test/
├── web_control/
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   ├── manifest.json
│   ├── service-worker.js      generated: python tools/web_control.py --sync
│   └── assets/
│       ├── icon-192.png
│       ├── icon-512.png
│       ├── web-control-app.js     shared control: Open Web Control / Install Web Control App
│       └── web-control-app.css
└── platformio.ini
```

- `web_control/` stays visible beside `src/`, `include/`, `lib/` and `test/`. When `platformio.ini` is already at the project root, keep it there; do not add a `firmware/` folder for the sake of the picture.
- One copy only. An interface found in `data/`, `web_controller/` or another folder is moved to `web_control/`; no duplicate stays behind.
- The style sheet is `style.css`. HTML, CSS and JavaScript stay in separate files and never inside `main.cpp`.
- Further assets a project really needs (a picture, a shared helper script) live in `assets/`. Documents do not belong in `web_control/`: everything in that folder is written to the board. Describe the interface in `docs/`.
- `assets/web-control-app.js` and `assets/web-control-app.css` are identical in every project. Their source is `templates/application_template/web_control/`, which is also the starting point of a new interface.

### 11.2 PlatformIO and the filesystem

```ini
[platformio]
data_dir = web_control

[env:nanokit_esp32]
board_build.filesystem = littlefs
```

Keep the verified board definition, partition table, flash size, framework version, dependencies and upload settings of an existing project. The firmware must:

- mount the filesystem and never format it by itself (`LittleFS.begin(false)`): a failed mount is reported on the Serial Monitor and to the browser, and the files are uploaded again;
- serve `index.html` at the root address, and CSS, JavaScript, `manifest.json` (`application/manifest+json`), `service-worker.js` and the icons with their correct MIME types;
- keep every existing REST and WebSocket endpoint unchanged;
- report a missing file clearly;
- keep actuators in a safe state when the connection is lost: interlocks, time-outs and the emergency stop run on the board and never depend on a browser.

The program and the interface are two uploads, and both are documented in the project:

```bash
pio run                 # build the program
pio run -t buildfs      # build the filesystem image from web_control/
pio run -t upload       # write the program
pio run -t uploadfs     # write the interface files; again after every change in web_control/
```

### 11.3 Web Control App

- `manifest.json` is written for the project: `id`, `name`, `short_name`, `description`, `start_url`, `scope`, `display`, `theme_color`, `background_color` and the two icons (`assets/icon-192.png`, `assets/icon-512.png`, type `image/png`).
- The page shows an unobtrusive **App** control (from `assets/web-control-app.js`) with **Open Web Control** and **Install Web Control App**. Put `<span data-web-control-app></span>` where it belongs in the page's own header. The control detects what the browser can really do before it enables installing; when installing is not possible it explains the shortcut or bookmark alternative. It never stands between the user and the interface.
- `service-worker.js` is generated by `python tools/web_control.py --sync`. Its cache name carries a hash of the interface files, so every change of the interface replaces the old copy. It handles only the listed interface files, with the live board first and the stored copy only when the board does not answer.
- Never cache an actuator command, an API answer, a safety state or live telemetry. Never queue a command and never send one again after a reconnect.
- A stored interface is not a connection. The page shows "disconnected" from real answers of the board, and the shared control shows a notice when the browser displays its offline copy. A page calls `NanoKitApp.connected(true | false)` when it knows the state of the link.

### 11.4 Local network and the limits of a PWA

The normal address is local and plain HTTP, for example `http://192.168.4.1`. No external server is needed for Web Control, and none may be required.

A private address over HTTP is not a secure context for a browser. There, browsers do not start a service worker and do not offer a full installation. This is expected, so the rule is progressive enhancement:

- Web Control is complete over the local HTTP connection.
- App features switch on only where the browser supports them (HTTPS or `localhost`).
- A Home Screen shortcut or a bookmark is offered as the alternative.
- Do not state that the app installs on a phone, a tablet or a desktop system that was not tested. A page served over HTTPS may not open an insecure `ws://` link: a project that uses a WebSocket needs a secure one before it can run as a full PWA.

### 11.5 Design

Professional, responsive and calm: clear hierarchy, system fonts, translucent surfaces where they help, smooth but short transitions, light and dark appearance, phone to desktop. Live values and the state of the connection are always visible. A project that moves something shows its stop or emergency stop control at all times, and the App control never covers it. Everything is served by the board: no file from another server, no heavy library. An existing interface keeps its own visual identity; the App control takes its accent from the page.

### 11.6 Circuit Studio, Genius and validation

- The Genius manifest, the generated views and the firmware bundle stay as they are. `tools/firmware_bundle.py` reads the application and filesystem addresses from the `partitions.bin` of each build and refuses an image that does not fit its partition; never write a flash address by hand. Circuit Studio uploads the "Web interface files" part only when the bundle contains it.
- Never claim that the browser compiles firmware.
- `python tools/web_control.py` checks every `web_control/` folder against this section and fails when one does not conform; GitHub Actions runs it. `--sync` copies the shared files and writes the service workers.
- Validate with `pio run` and `pio run -t buildfs`. Check the page in a browser on a secure address (service worker, cache, offline notice, change of version) and over plain HTTP (works without a service worker). Report as tested only what was tested: a browser check says nothing about a board, a phone or an aircraft.

## 12. PLATFORMIO AND CIRCUIT STUDIO NAMING AND SKILL SYNCHRONIZATION

Use the following public-facing section names consistently in catalogs, documentation, website navigation and Circuit Studio:

- Examples on PlatformIO & Circuit Studio (`examples_on_platformio_and_circuit_studio/`)
- Applications on PlatformIO & Circuit Studio (`applications_on_platformio_and_circuit_studio/`)
- Open Source Projects on PlatformIO & Circuit Studio (`open_source_projects_on_platformio_and_circuit_studio/`)
- Graduation Projects for Universities and Institutes (`graduation_projects_for_universities_and_institutes/`), with PlatformIO & Circuit Studio integration.

Always name PlatformIO together with Circuit Studio in these titles, and write "PlatformIO" as one word. Since 2026-12-29 each directory carries the name of its title (the owner requested that migration; `docs/roadmap/directory-migration.md` maps the former names and says which existing links are affected). From here on the directory names, generated category IDs, anchors and URLs are stable: change one only on an explicit request, and then with a mapping and, where possible, an alias for links that already exist. Graduation projects form one catalog under one engineering standard for all universities and institutes, without folders per qualification. Academic originality and research depth depend on institutional requirements.

One standard, many readers. This specification is the authoritative text. `AGENTS.md`, `CLAUDE.md`, the area `PROJECT_STANDARD.md` files and the repository skill (`.agents/skills/nanokit-project-authoring/SKILL.md`, with an identical copy in `.claude/skills/nanokit-project-authoring/SKILL.md`) summarise it for people and for AI agents. When the method changes, change all of them in the same task, and change the generators rather than only their output. Do not claim background updates or edits to external or local skills that were not actually made.

Automated checks keep them together: `python -m pytest tools/tests` compares the two skill copies, the section titles in the catalogs and tools, and the references of the instruction files; `python tools/web_control.py` checks every embedded web interface against section 11; `python tools/academic_package.py --check` reports a graduation package that is older than its sources; `python tools/source_index.py --check` fails when a `nanokit.trace.yaml` no longer matches its source (section 13). GitHub Actions runs all three.

## 13. CODE, GUIDED DEBUG AND LIVE TRACE IN CIRCUIT STUDIO

Circuit Studio shows the firmware of a project beside its circuit and explains how the program behaves. It never operates a board from this panel. The working description is `docs/circuit-studio/README.md`; hardware debugging is described in `docs/software/hardware-debugging.md`.

### 13.1 One definition, three views

- The circuit view stays the default stage. **Code** opens the source beside it; **Debug** in the dock opens the same panel on a trace. No second definition of the circuit is written for the panel: parts, pins and wires come from `nanokit.yaml` through the generated circuit view.
- **Next wire** steps through the assembly. **Next event**, **Previous event**, **Play**, **Pause**, **Restart** and *Stop at this event* step through the behaviour of the program. Keep the two apart, in the page and in documents.
- The source is read-only and is the source the published firmware is built from. Never suggest that a change typed in a browser changes a board.

### 13.2 Where the data comes from

- `python tools/source_index.py` writes the data of the panel (`docs/circuit-studio/code/`, not in Git; the deploy workflow publishes it for the same commit as the firmware) and the coverage table `docs/circuit-studio/coverage.md`.
- Pin links are found automatically from the `symbol:` of every pin in `nanokit.yaml`: the line that defines the constant and the lines that use it. Give every pin its constant and name it in the manifest; nothing else is needed for a project to appear in the panel.
- A project whose behaviour is worth walking through (a threshold, a state machine, a control loop, a safety gate) carries `nanokit.trace.yaml` beside `nanokit.yaml`, with at least one guided scenario. Each section of the repository keeps at least one worked example.
- A place in the code is named by its text (`find:`, with `occurrence:`, `through:` or `lines:` when needed), never by a line number. When the source changes and the text is no longer found exactly once, the tool fails for that project; a mark is never moved by guessing. `python tools/source_index.py --check` runs in the pre-commit hook and on GitHub.
- Only source files that belong to the repository are published (tracked by Git, or new and not ignored), and none whose name looks like a secret (`secrets.h`, credentials, `.local.`). A file that `.gitignore` keeps out never reaches the site.

### 13.3 Honest evidence

- **Guided Debug** replays a written scenario on the real source. Its values are illustrative, are labelled so on every screen and in every export, and must agree with the constants of the firmware. Never turn an example value into an experimental result. **Previous event** shows the earlier step again; nothing is undone and no command is replayed.
- **Live Trace** shows what the firmware reported on Serial and when the computer received it. A report is a firmware report, not physical feedback: `[RELAY] Lamp ON (touch)` does not prove that a relay or a lamp switched. A part that an event lights in the circuit is inferred from the words of the report.
- A line of source is attributed to an event only when the program on the board is known to be this build: the page uploaded it in the same session, from the same commit as the source it shows. In every other case the event is shown as a report and its place in the source appears only on request, marked as not verified.
- Live rules read output the firmware already prints. Add a new Serial message to firmware only when the project needs it, document it, and never print a credential.
- Take electrical facts from the project: the active level of a relay input comes from its firmware and manifest, never from a picture of another module.

### 13.4 No command, no connection, no debugger

- The debug module opens no port, reads through the one reader of the Serial monitor, and sends nothing: no byte to the port, no change of a control line, no request to a board's web interface. Opening the panel does not connect, upload or reset. Navigation, hover, replay, learning questions and export send no actuator command.
- Breakpoints, single steps and variable watch need a JTAG probe and PlatformIO on a computer (GPIO12 to GPIO15 on the ESP32). The page offers no control with those names unless a real backend supports it for that board and project; until then it shows the prerequisites and the pins the project occupies. Never halt flight, motion, heating or another safety-critical loop from an educational interface.
- Flight scenarios of NanoKit Drone 4X are offline explanations. Circuit Studio never sends a command to a flight controller.

### 13.5 One hardware description for an edition of an existing project

An edition of an existing project (for example the academic edition of NanoKit Drone 4X) does not copy hardware or firmware:

- `hardware_from: <relative folder>` in its `nanokit.yaml` reads buses, components, externals and links from the manifest of the project it builds on. It must not repeat them.
- A firmware target names the folder that holds its sources with `sources:`; its own folder holds only a `platformio.ini` whose `[platformio]` directory options point at those sources and whose environment repeats the original one. A repository test fails when the two differ or when a source file is copied.
- The edition keeps its own name, category, status, documents and academic package, and reuses the trace file of the project it builds on.

## 14. CIRCUIT STUDIO: ONE RELEASE, SHARED PARTS, YOUR OWN PROJECTS

Circuit Studio is a static page. Everything it shows is generated from this repository, and everything a visitor makes stays in the visitor's browser.

### 14.1 One release, one schema

- The four catalogs have stable identities in `registry/catalog.yaml` (`example`, `application`, `open_source`, `graduation`). A project is addressed as `<category id>/<folder below the catalog directory>`. Renaming a catalog directory changes neither the identity nor the public links: the former names are listed under `former_folders`, and the page keeps opening them.
- `studio-data.json` carries a `schema` number and its categories. A page refuses data whose schema it does not know and says so; it never draws a list from data it only half understands. A category the page does not know is shown under its own heading, never hidden.
- A deployment publishes the scripts, styles, data, circuit views, design descriptions, parts and source index of one commit together under `circuit-studio/r/<release>/` (`python tools/site_release.py`). `index.html` names that folder, so a page can never combine the scripts of one revision with the data of another. There is no fallback to the `main` branch for a picture or a file.
- The page distinguishes four states of its list and names each: no match for the search, an empty repository, a list that did not load (with Retry, and the last coherent list marked as saved), and incompatible data.
- When a newer release is published, an open page moves to it by itself: at most one reload per release, never while an upload or the Serial monitor is running, never over an unsaved design or an open dialog (then it offers the reload instead), and never in a loop. It never clears a visitor's designs. Nobody has to press F5.
- Firmware is offered for upload only when it was built from the commit of the page. A build that does not belong to the open project and target is never offered as the right one.

### 14.2 Shared parts

- `registry/parts.yaml` describes every type of part once: stable id, display name, aliases, what it does, its terminals, the supply it usually needs, cautions, and how it is shown. A component in `nanokit.yaml` names its type with `part: <id>`, says how many there are with `quantity:` and lists small extra parts under `also:`. Three sensors in one card are one part with `quantity: 3`, never a part of their own. `part: none` says on purpose that no picture is claimed. The generator warns about a component without `part` and fails on an id that is not in the library.
- A part that sits on the NanoKit board itself (the onboard LED, the Hall sensor of the module) has `representation: onboard`: Circuit Studio shows the board and marks the place, or the Pin when the place is not recorded in the registry. It gets no model of its own.
- The models are original drawings made for this repository from simple shapes (`tools/parts3d/`, `python tools/parts_library.py`). None is traced from a photograph or taken from a manufacturer's file. Each records its origin, licence, fidelity and what was verified. `fidelity: illustrative` means what such a part commonly looks like, with nothing measured on a specific unit; `nominal` is reserved for a model whose dimensions come from a named datasheet. A page never calls an illustrative model the model of a product, and a still picture is never counted as a 3D model.
- An edition that uses `hardware_from:` inherits the parts of the project it builds on.

### 14.3 Part previews

- Resting the pointer anywhere on a component card (header, a pin row, empty space), a tap, or Enter on a focused card opens the preview of its part: the model floats beside the card without a backdrop, the wires and pads of the part light up, and the circuit underneath neither moves nor disappears. It can be pinned, turned, zoomed and closed (button or Escape), stays inside the window, honours reduced motion, and leaves when another project is opened.
- One preview at a time; a model is fetched when first needed; nothing is drawn while nothing changes. Without WebGL, or when a model does not load, the still picture is shown and the 2D circuit stays fully usable.
- A preview never triggers a board action. The preview scripts have no access to the board tools.

### 14.4 Your own projects

- The projects of the repository are read-only in Circuit Studio. **New project** starts a blank design on the NanoKit board; **Make a copy** turns an official project into a separate design with its own identity that records the project and release it came from. A project with more than one board is not flattened into one: it opens for reading only, and the page says why.
- A design is kept in the visitor's browser (IndexedDB) with autosave, a visible state (saved, unsaved, saving, not saved with the reason and Try again) and a recovery copy of the last change. The page warns that clearing the browser's data removes designs. No account, no server, no key: saving never writes to GitHub, and no secret belongs in the browser.
- A design travels as a versioned `.nanokit.json` file (`format: nanokit-design`, `schema`): board revision, components with their part ids and quantities, wiring, sides and order, notes, authorship and optional source files. An imported file is untrusted data: it is checked field by field, unknown fields are dropped, text is shown as text, nothing in it is run, values that look like stored secrets are not imported, a file that is too large or malformed is refused with the reason, and an existing design is never replaced without a question.
- **Check the design** reports blockers and warnings from the board registry and the parts library: two drivers on one line, an output on an input-only Pin, flash Pins, boot and USB-serial Pins, a 5 V line into a 3.3 V Pin without a divider or level shifter, supply and ground of every part, shared bus lines, I2C addresses. It always says what it does not check and that a software check does not certify electrical safety.
- **Export for PlatformIO & Circuit Studio** writes a standard project (`nanokit.yaml`, `platformio.ini`, `src/main.cpp`, `include/`, `lib/`, `test/`, `docs/Wiring.md`, `README.md`, the design file; `web_control/` only for a design that has a web interface). The starter program is marked as generated, names the pins and leaves every one an input. The generated `nanokit.yaml` must pass `python tools/genius/generate.py`; a repository test checks that.
- A design never gets **Upload**: no firmware was built for it, and the published firmware of the project it was copied from does not fit a wiring that may have changed. Upload stays as it is for unmodified official projects. Source links and lessons of the original are marked stale for a copy whose wiring differs, and are not applied to it.

### 14.5 The six controls of Guided Debug

- **Debug** in the board dock opens Guided Debug and unfolds six controls just above the dock, always in this order from left to right, also in a right-to-left page: Restart, Previous, Play, Pause, Next, Stop. Restart returns to the first event and plays; Previous and Next pause and move one lesson event (not one wire); Pause freezes and keeps what is lit; Stop ends the replay, clears what the lesson lit and returns to Ready without closing the strip. Closing Debug pauses the lesson and keeps its event.
- The strip and the Code panel share one playback state and one timer (in `code-debug.js`). "Stop at this event" stays an option of the lesson panel. The six are shown for Guided Debug only; a project without a lesson gets a short explanation instead of controls that would play nothing.
- A lesson is a written replay with illustrative values. None of the six controls can reset a board, write to the Serial port, start an upload or operate hardware; Guided Debug, Live Trace and stepping the real processor with a debug probe stay three different things with three different names.

### 14.6 The canvas and the dock

The circuit ends above the board dock and above the strip that Debug opens: the picture scrolls inside its own frame, and neither the dock nor a tooltip of it lies over a wire or a pad. On a phone the dock follows the canvas instead of floating over it. Project actions (new, open, copy, save, undo, check, export) sit in the project bar above the canvas; actions on a board stay in the dock.

## Existing Content Rule

When the repository already contains content:

- Do not overwrite existing work without a clear reason.
- Analyze the current repository first.
- Continue building on top of it.
- Add new examples.
- Improve existing examples.
- Expand documentation.
- Increase educational value.
- Refactor code when necessary while preserving compatibility.

Treat this repository as a living NanoKit ecosystem.
