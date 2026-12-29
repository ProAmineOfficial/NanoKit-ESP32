# Genius Validation Report - Smart Conveyor and Object Sorting System

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

- Generator: NanoKit Genius Generator 1.1.0
- Command: `python tools/genius/generate.py --project graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter`
- Generated: 2026-12-24 23:46:46 UTC
- Board registry: `registry/nanokit-esp32.yaml` (NanoKit Integrated ESP32 V2020 SMD/THT)
- Result: **PASSED** (0 errors, 0 warnings)

## Inputs

- `graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/include/sorter_logic.h` · sha256 d72710f90421
- `graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/nanokit.yaml` · sha256 d45b95e5bc4d
- `graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp` · sha256 75b6dd190ab1

## Hardware Classification

- Confirmed: Start / stop push button, Onboard LED
- Proposed: bus i2c0 (I2C), TCS34725 colour sensor, Infrared break-beam sensor, TB6612FNG motor driver (belt), Diverter gate servo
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
| `I2C_SDA_PIN` | 21 | 21 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:16 | match |
| `I2C_SCL_PIN` | 22 | 22 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:17 | match |
| `PRESENCE_PIN` | 32 | 32 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:18 | match |
| `BELT_PWM_PIN` | 25 | 25 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:19 | match |
| `BELT_IN1_PIN` | 26 | 26 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:20 | match |
| `BELT_IN2_PIN` | 27 | 27 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:21 | match |
| `DRIVER_STANDBY_PIN` | 13 | 13 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:22 | match |
| `GATE_SERVO_PIN` | 33 | 33 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:23 | match |
| `START_BUTTON_PIN` | 4 | 4 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:24 | match |
| `STATUS_LED_PIN` | 2 | 2 | graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter/src/main.cpp:25 | match |

## Known Limitations

- The generator proves consistency between manifest, registry, and source constants. It does not prove that the hardware was bench-tested; the `status:` field is a human statement of evidence.
- Flowcharts describe algorithms and remain hand-authored in `docs/Implementation_Guide.md`.
