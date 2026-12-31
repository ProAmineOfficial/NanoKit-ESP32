# NanoKit ESP32 - instructions for Claude

© 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir

Follow [AGENTS.md](AGENTS.md): it holds the rules for every AI agent in this repository and they apply to Claude unchanged. The authoritative text is [PROJECT_SPECIFICATION.md](PROJECT_SPECIFICATION.md).

The repository skill is `.claude/skills/nanokit-project-authoring/SKILL.md`. It is an identical copy of `.agents/skills/nanokit-project-authoring/SKILL.md`; a test in `tools/tests` fails when the two differ, so edit both together.

In short:

- Section titles: Examples, Applications and Open Source Projects "on PlatformIO & Circuit Studio"; Graduation Projects for Universities and Institutes. The four directories carry the same names since 2026-12-29 (`docs/roadmap/directory-migration.md`); never write a former name.
- Graduation projects: one catalog, design sheet in `academic/project.yaml`, Word and PowerPoint files from `python tools/academic_package.py`.
- A web interface served by the ESP32 lives in `web_control/` (`index.html`, `style.css`, `app.js`, `manifest.json`, `service-worker.js`, icons, shared `web-control-app` files) and is both Web Control and the Web Control App. Run `python tools/web_control.py --sync` after changing it.
- Circuit Studio shows the source beside the circuit (specification, section 13). Every pin has a constant and its `symbol:` in `nanokit.yaml`; a project with logic worth walking through has `nanokit.trace.yaml` (places by text, never by line number; illustrative values that agree with the firmware). Run `python tools/source_index.py` after changing firmware or a trace file. The panel never sends a command to a board, and a Serial report is not proof that hardware acted.
- Every component names its shared part: `part: <id>` from `registry/parts.yaml` (`quantity:`, `also:`, or `part: none`). Models are original drawings (`tools/parts3d/`), labelled illustrative unless a datasheet is named; run `python tools/parts_library.py` after changing them.
- Circuit Studio (specification, section 14): one release per commit (`tools/site_release.py`, catalog ids in `registry/catalog.yaml`, no fallback to `main`); official projects read-only; a visitor's design stays in the browser, is imported as untrusted data and never gets Upload; previews, the editor and the six Guided Debug controls (Restart, Previous, Play, Pause, Next, Stop) reach no board.
- An edition of an existing project copies neither hardware nor firmware: `hardware_from:`, firmware `sources:`, and a `platformio.ini` that points at the original sources.
- Never invent hardware facts, measurements or results; say what was not run or not tested.
- Never push or merge into `main` without the owner's explicit authorization.
