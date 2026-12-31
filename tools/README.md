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
| `source_index.py` | Code panel of Circuit Studio: publishes the source of every project with the links between pin constants and the circuit, the guided scenarios and the live trace rules of each `nanokit.trace.yaml`, and writes `docs/circuit-studio/coverage.md`. Fails when a place named in a trace file is no longer found exactly once in the source. `--check` writes nothing. |
| `genius/manifest_reference.py` | Resolves `hardware_from:` and firmware `sources:` for a project that builds on the hardware and firmware of another one; used by the generator, the academic package tool and the source index. |
| `tests/` | Self-tests for `firmware_bundle.py`, `web_control.py`, `academic_package.py`, `source_index.py`, the shared-hardware reference, the safety rules of the Code panel, and the consistency of titles, standards and agent instructions (`python -m pytest tools/tests -q`). |
| `parts_library.py`, `parts3d/` | Parts library of Circuit Studio: checks every component's `part:` against `registry/parts.yaml`, draws the original models (`parts3d/models.py`, pure numpy, no 3D program) and writes `docs/circuit-studio/parts.json`, `board.json`, the GLB models, the transparent still pictures and `parts-coverage.md`. `--check` fails when they are older than their sources. Needs numpy and Pillow. |
| `site_release.py` | Makes Circuit Studio one coherent release: `build` copies scripts, styles, data, views, design descriptions, parts and the source index of one commit into `circuit-studio/r/<release>/` and points `index.html` at it; `check` fails on a site that mixes revisions; `local --out <folder>` builds the site from the working tree as the deploy workflow does. |
| `tests/design_runner.js` | Runs the design logic of the project editor (`docs/circuit-studio/design.js`) under Node for `tests/test_circuit_studio_editor.py`. |
| `sync_with_github.ps1` | Windows helper for pushing local work. |

Run order after any hardware or project change:

```bash
pip install pyyaml
python tools/genius/generate.py
python tools/update_repository_index.py
python tools/web_control.py --sync          # after a change in a web_control/ folder
python tools/academic_package.py           # after a change in a graduation project (needs python-docx, python-pptx, pillow)
python tools/source_index.py               # after a change in firmware or in a nanokit.trace.yaml
python tools/parts_library.py              # after a change in registry/parts.yaml or tools/parts3d (needs numpy, pillow)
```
