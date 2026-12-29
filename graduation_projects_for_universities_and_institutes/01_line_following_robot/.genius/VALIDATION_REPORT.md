# Genius Validation Report - Line-Following Mobile Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

- Generator: NanoKit Genius Generator 1.1.0
- Command: `python tools/genius/generate.py --project graduation_projects_for_universities_and_institutes/01_line_following_robot`
- Generated: 2026-12-24 23:45:59 UTC
- Board registry: `registry/nanokit-esp32.yaml` (NanoKit Integrated ESP32 V2020 SMD/THT)
- Result: **PASSED** (0 errors, 0 warnings)

## Inputs

- `graduation_projects_for_universities_and_institutes/01_line_following_robot/include/line_logic.h` · sha256 e9959032faaf
- `graduation_projects_for_universities_and_institutes/01_line_following_robot/nanokit.yaml` · sha256 b2d0d35681bd
- `graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp` · sha256 4b49def4b1b8

## Hardware Classification

- Confirmed: Start / stop push button, Onboard LED
- Proposed: 5-channel reflectance array, TB6612FNG dual motor driver, 5 V step-down regulator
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
| `SENSOR_1_PIN` | 36 | 36 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:15 | match |
| `SENSOR_2_PIN` | 39 | 39 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:16 | match |
| `SENSOR_3_PIN` | 34 | 34 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:17 | match |
| `SENSOR_4_PIN` | 35 | 35 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:18 | match |
| `SENSOR_5_PIN` | 32 | 32 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:19 | match |
| `LEFT_PWM_PIN` | 25 | 25 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:20 | match |
| `LEFT_IN1_PIN` | 26 | 26 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:21 | match |
| `LEFT_IN2_PIN` | 27 | 27 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:22 | match |
| `DRIVER_STANDBY_PIN` | 13 | 13 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:26 | match |
| `RIGHT_PWM_PIN` | 14 | 14 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:23 | match |
| `RIGHT_IN1_PIN` | 18 | 18 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:24 | match |
| `RIGHT_IN2_PIN` | 19 | 19 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:25 | match |
| `START_BUTTON_PIN` | 4 | 4 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:27 | match |
| `STATUS_LED_PIN` | 2 | 2 | graduation_projects_for_universities_and_institutes/01_line_following_robot/src/main.cpp:28 | match |

## Known Limitations

- The generator proves consistency between manifest, registry, and source constants. It does not prove that the hardware was bench-tested; the `status:` field is a human statement of evidence.
- Flowcharts describe algorithms and remain hand-authored in `docs/Implementation_Guide.md`.
