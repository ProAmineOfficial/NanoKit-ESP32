# NanoKit ESP32 - instructions for Claude

© 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir

Follow [AGENTS.md](AGENTS.md): it holds the rules for every AI agent in this repository and they apply to Claude unchanged. The authoritative text is [PROJECT_SPECIFICATION.md](PROJECT_SPECIFICATION.md).

The repository skill is `.claude/skills/nanokit-project-authoring/SKILL.md`. It is an identical copy of `.agents/skills/nanokit-project-authoring/SKILL.md`; a test in `tools/tests` fails when the two differ, so edit both together.

In short:

- Section titles: Examples, Applications and Open Source Projects "on PlatformIO & Circuit Studio"; Graduation Projects for Universities and Institutes. Directory names stay.
- Graduation projects: one catalog, design sheet in `academic/project.yaml`, Word and PowerPoint files from `python tools/academic_package.py`.
- A web interface served by the ESP32 lives in `web_control/` (`index.html`, `style.css`, `app.js`, `manifest.json`, `service-worker.js`, icons, shared `web-control-app` files) and is both Web Control and the Web Control App. Run `python tools/web_control.py --sync` after changing it.
- Never invent hardware facts, measurements or results; say what was not run or not tested.
- Never push or merge into `main` without the owner's explicit authorization.
