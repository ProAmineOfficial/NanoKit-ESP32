# Genius Validation Report - Two-Axis CNC Pen Plotter

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

- Generator: NanoKit Genius Generator 1.1.0
- Command: `python tools/genius/generate.py --project graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter`
- Generated: 2026-12-24 23:46:43 UTC
- Board registry: `registry/nanokit-esp32.yaml` (NanoKit Integrated ESP32 V2020 SMD/THT)
- Result: **PASSED** (0 errors, 0 warnings)

## Inputs

- `graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/include/plotter_logic.h` · sha256 d7d97b3227ac
- `graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/nanokit.yaml` · sha256 e49e0811cd12
- `graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/src/main.cpp` · sha256 a578cbc78337

## Hardware Classification

- Confirmed: none
- Proposed: X stepper driver (STEP/DIR), Y stepper driver (STEP/DIR), Pen-lift servo, X and Y end switches
- Blocked/TODO: none

## Rules Checked

flash-pin (GPIO6-11), input-only (GPIO34/35/36/39), uart0-shared (GPIO1/3), strapping (GPIO0/2/12/15), adc2-wifi, dac-capable, 5v-input level shifting, double-assigned GPIO, header-mismatch, i2c-collision, confirmed-needs-gpio, evidence (manifest GPIO vs firmware constant).

## Findings

No findings.

## Code Evidence

| Symbol | Manifest GPIO | Code value | Location | Status |
|---|---:|---:|---|---|
| `X_STEP_PIN` | 26 | 26 | graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/src/main.cpp:14 | match |
| `X_DIR_PIN` | 25 | 25 | graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/src/main.cpp:15 | match |
| `DRIVERS_ENABLE_PIN` | 13 | 13 | graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/src/main.cpp:18 | match |
| `Y_STEP_PIN` | 27 | 27 | graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/src/main.cpp:16 | match |
| `Y_DIR_PIN` | 14 | 14 | graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/src/main.cpp:17 | match |
| `PEN_SERVO_PIN` | 33 | 33 | graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/src/main.cpp:19 | match |
| `X_MIN_PIN` | 32 | 32 | graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/src/main.cpp:20 | match |
| `Y_MIN_PIN` | 4 | 4 | graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter/src/main.cpp:21 | match |

## Known Limitations

- The generator proves consistency between manifest, registry, and source constants. It does not prove that the hardware was bench-tested; the `status:` field is a human statement of evidence.
- Flowcharts describe algorithms and remain hand-authored in `docs/Implementation_Guide.md`.
