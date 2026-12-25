# Tools

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

| Tool | Purpose |
|---|---|
| `genius/generate.py` | Validates every project `nanokit.yaml` against `registry/nanokit-esp32.yaml` and the firmware source, then regenerates connection/system diagrams, pin tables, and `.genius/` reports. |
| `genius/tests/` | Self-tests for the validation rules (`python -m pytest tools/genius/tests -q`). |
| `update_repository_index.py` | Regenerates `REPOSITORY_TREE.md`, `REPOSITORY_INDEX.md`, and the per-area catalogs from the manifests. |
| `firmware_bundle.py` | Collects what PlatformIO built (`bootloader.bin`, `partitions.bin`, `firmware.bin`, the LittleFS image) into a folder that Circuit Studio can upload from the browser, with every flash address read from the partition table. It compiles nothing; GitHub Actions runs it after `pio run` when the site is published. |
| `web_control.py` | Web Control and Web Control App: checks every `web_control/` folder against section 11 of the master specification (files, manifest, icons, `platformio.ini`, no automatic formatting, nothing loaded from another server). `--sync` copies the shared files from `templates/application_template/web_control/` and writes each `service-worker.js`, whose cache name carries a hash of the interface files. |
| `academic_package.py`, `academic/` | Builds the editable Word report and PowerPoint presentation of every graduation project from `academic/project.yaml`, `nanokit.yaml` and the board registry, with native diagrams and flowcharts. `--check` tells when a package is older than its sources. It writes no measurement and no citation. |
| `tests/` | Self-tests for `firmware_bundle.py`, `web_control.py`, `academic_package.py`, and the consistency of titles, standards and agent instructions (`python -m pytest tools/tests -q`). |
| `sync_with_github.ps1` | Windows helper for pushing local work. |

Run order after any hardware or project change:

```bash
pip install pyyaml
python tools/genius/generate.py
python tools/update_repository_index.py
python tools/web_control.py --sync          # after a change in a web_control/ folder
python tools/academic_package.py           # after a change in a graduation project (needs python-docx, python-pptx, pillow)
```
