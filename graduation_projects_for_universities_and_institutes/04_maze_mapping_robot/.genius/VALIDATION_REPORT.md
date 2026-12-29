# Genius Validation Report - Maze-Mapping and Navigation Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

- Generator: NanoKit Genius Generator 1.1.0
- Command: `python tools/genius/generate.py --project graduation_projects_for_universities_and_institutes/04_maze_mapping_robot`
- Generated: 2026-12-24 23:46:00 UTC
- Board registry: `registry/nanokit-esp32.yaml` (NanoKit Integrated ESP32 V2020 SMD/THT)
- Result: **PASSED WITH WARNINGS** (0 errors, 3 warnings)

## Inputs

- `graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/maze_logic.h` · sha256 e5c00d228bee
- `graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h` · sha256 c0c9ea51672a
- `graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/nanokit.yaml` · sha256 1634bfca1a18
- `graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp` · sha256 bb6e1c4a8bf8

## Hardware Classification

- Confirmed: Start / stop push button, Onboard LED
- Proposed: Two quadrature wheel encoders, Three HC-SR04 sensors, TB6612FNG dual motor driver, 5 V step-down regulator
- Blocked/TODO: none

## Rules Checked

flash-pin (GPIO6-11), input-only (GPIO34/35/36/39), uart0-shared (GPIO1/3), strapping (GPIO0/2/12/15), adc2-wifi, dac-capable, 5v-input level shifting, double-assigned GPIO, header-mismatch, i2c-collision, confirmed-needs-gpio, evidence (manifest GPIO vs firmware constant).

## Findings

| Level | Rule | Where | Message |
|---|---|---|---|
| info | strapping | encoders.Right A | GPIO5 (NanoKit Pin 36): affects SDIO slave timing only; safe as a general output. |
| warning | 5v-input | sonars.Front ECHO | sonars.Front ECHO: 5 V signal on GPIO34 needs the declared level shifting (divider). |
| warning | 5v-input | sonars.Left ECHO | sonars.Left ECHO: 5 V signal on GPIO35 needs the declared level shifting (divider). |
| warning | 5v-input | sonars.Right ECHO | sonars.Right ECHO: 5 V signal on GPIO36 needs the declared level shifting (divider). |
| info | strapping | status_led.LED | GPIO2 (NanoKit Pin 17): must be low or floating at boot for download mode; the onboard LED and a signal output are acceptable loads. |

## Code Evidence

| Symbol | Manifest GPIO | Code value | Location | Status |
|---|---:|---:|---|---|
| `LEFT_ENCODER_A_PIN` | 16 | 16 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:15 | match |
| `LEFT_ENCODER_B_PIN` | 17 | 17 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:16 | match |
| `RIGHT_ENCODER_A_PIN` | 5 | 5 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:17 | match |
| `RIGHT_ENCODER_B_PIN` | 23 | 23 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:18 | match |
| `FRONT_TRIGGER_PIN` | 33 | 33 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:19 | match |
| `FRONT_ECHO_PIN` | 34 | 34 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:20 | match |
| `LEFT_TRIGGER_PIN` | 32 | 32 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:21 | match |
| `LEFT_ECHO_PIN` | 35 | 35 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:22 | match |
| `RIGHT_TRIGGER_PIN` | 21 | 21 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:23 | match |
| `RIGHT_ECHO_PIN` | 36 | 36 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/src/main.cpp:24 | match |
| `LEFT_PWM_PIN` | 25 | 25 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h:12 | match |
| `LEFT_IN1_PIN` | 26 | 26 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h:13 | match |
| `LEFT_IN2_PIN` | 27 | 27 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h:14 | match |
| `DRIVER_STANDBY_PIN` | 13 | 13 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h:18 | match |
| `RIGHT_PWM_PIN` | 14 | 14 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h:15 | match |
| `RIGHT_IN1_PIN` | 18 | 18 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h:16 | match |
| `RIGHT_IN2_PIN` | 19 | 19 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h:17 | match |
| `START_BUTTON_PIN` | 4 | 4 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h:19 | match |
| `STATUS_LED_PIN` | 2 | 2 | graduation_projects_for_universities_and_institutes/04_maze_mapping_robot/include/robot_base.h:20 | match |

## Known Limitations

- The generator proves consistency between manifest, registry, and source constants. It does not prove that the hardware was bench-tested; the `status:` field is a human statement of evidence.
- Flowcharts describe algorithms and remain hand-authored in `docs/Implementation_Guide.md`.
