# Genius Guides

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar**

## Current Status

This directory is written by NanoKit Genius Generator 1.1.0 (`tools/genius/generate.py`). Last run: 2026-12-31 01:55:45 UTC — result **PASSED**.

Inputs: `nanokit.yaml` in this project, `registry/nanokit-esp32.yaml`, and the firmware source constants listed in the report.

## Files

- `VALIDATION_REPORT.md` — generator, command, inputs, rules, findings, code evidence.
- `project.json` — the same data for machines (Git Architecture Diagram, Genius, CI).
- `design.json` — the wiring as data, in the order of the circuit view: what Circuit Studio copies when a visitor makes an editable copy.

## Generated Elsewhere In This Project

- `images/connection-diagram.md` and `images/system-diagram.md` are fully generated.
- The pin tables between `GENIUS:*` markers in `README.md` and `docs/Wiring.md` are generated.

Edit `nanokit.yaml`, then run `python tools/genius/generate.py`. Do not edit generated files by hand.
