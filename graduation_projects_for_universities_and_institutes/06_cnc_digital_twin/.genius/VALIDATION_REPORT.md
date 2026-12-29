# Genius Validation Report - Three-Axis CNC Digital Twin

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

- Generator: NanoKit Genius Generator 1.1.0
- Command: `python tools/genius/generate.py --project graduation_projects_for_universities_and_institutes/06_cnc_digital_twin`
- Generated: 2026-12-24 23:46:00 UTC
- Board registry: `registry/nanokit-esp32.yaml` (NanoKit Integrated ESP32 V2020 SMD/THT)
- Result: **PASSED** (0 errors, 0 warnings)

## Inputs

- `graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/include/twin_logic.h` · sha256 4c67a0f8e6cd
- `graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/include/web_files.h` · sha256 a5ce4d3b7507
- `graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/nanokit.yaml` · sha256 745d385e049d
- `graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp` · sha256 42bccb1c7f7c

## Hardware Classification

- Confirmed: Onboard LED
- Proposed: Three STEP/DIR stepper drivers, Emergency stop monitoring contact
- Blocked/TODO: none

## Rules Checked

flash-pin (GPIO6-11), input-only (GPIO34/35/36/39), uart0-shared (GPIO1/3), strapping (GPIO0/2/12/15), adc2-wifi, dac-capable, 5v-input level shifting, double-assigned GPIO, header-mismatch, i2c-collision, confirmed-needs-gpio, evidence (manifest GPIO vs firmware constant).

## Findings

| Level | Rule | Where | Message |
|---|---|---|---|
| info | strapping | status_led.LED | GPIO2 (NanoKit Pin 17): must be low or floating at boot for download mode; the onboard LED and a signal output are acceptable loads. |

## Code Evidence

| Symbol | Manifest GPIO | Code value | Location | Status |
|---|---:|---:|---|---|
| `X_STEP_PIN` | 26 | 26 | graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp:17 | match |
| `X_DIR_PIN` | 25 | 25 | graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp:18 | match |
| `Y_STEP_PIN` | 27 | 27 | graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp:19 | match |
| `Y_DIR_PIN` | 14 | 14 | graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp:20 | match |
| `Z_STEP_PIN` | 18 | 18 | graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp:21 | match |
| `Z_DIR_PIN` | 19 | 19 | graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp:22 | match |
| `DRIVERS_ENABLE_PIN` | 13 | 13 | graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp:23 | match |
| `ESTOP_PIN` | 32 | 32 | graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp:24 | match |
| `STATUS_LED_PIN` | 2 | 2 | graduation_projects_for_universities_and_institutes/06_cnc_digital_twin/src/main.cpp:25 | match |

## Known Limitations

- The generator proves consistency between manifest, registry, and source constants. It does not prove that the hardware was bench-tested; the `status:` field is a human statement of evidence.
- Flowcharts describe algorithms and remain hand-authored in `docs/Implementation_Guide.md`.
