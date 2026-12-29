# Genius Validation Report - Smart Home Touch and Web Control

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar**

- Generator: NanoKit Genius Generator 1.1.0
- Command: `python tools/genius/generate.py`
- Generated: 2026-12-25 00:37:39 UTC
- Board registry: `registry/nanokit-esp32.yaml` (NanoKit Integrated ESP32 V2020 SMD/THT)
- Result: **PASSED** (0 errors, 0 warnings)

## Inputs

- `applications_on_platformio_and_circuit_studio/smart_home_touch_control/include/secrets.example.h` · sha256 a05b33a4db53
- `applications_on_platformio_and_circuit_studio/smart_home_touch_control/nanokit.yaml` · sha256 91f879fd1ef7
- `applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp` · sha256 8da61f8dc372

## Hardware Classification

- Confirmed: Four touch pads (coins), Onboard LED
- Proposed: 4-channel 5 V relay module (HW-280)
- Blocked/TODO: none

## Rules Checked

flash-pin (GPIO6-11), input-only (GPIO34/35/36/39), uart0-shared (GPIO1/3), strapping (GPIO0/2/12/15), adc2-wifi, dac-capable, 5v-input level shifting, double-assigned GPIO, header-mismatch, i2c-collision, confirmed-needs-gpio, evidence (manifest GPIO vs firmware constant).

## Findings

| Level | Rule | Where | Message |
|---|---|---|---|
| info | strapping | builtin_led.LED | GPIO2 (NanoKit Pin 17): must be low or floating at boot for download mode; the onboard LED and a signal output are acceptable loads. |

## Code Evidence

| Symbol | Manifest GPIO | Code value | Location | Status |
|---|---:|---:|---|---|
| `TOUCH_OVEN_PIN` | 32 | 32 | applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp:27 | match |
| `TOUCH_LAMP_PIN` | 4 | 4 | applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp:28 | match |
| `TOUCH_TV_PIN` | 27 | 27 | applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp:29 | match |
| `TOUCH_AC_PIN` | 33 | 33 | applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp:30 | match |
| `RELAY_OVEN_PIN` | 16 | 16 | applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp:21 | match |
| `RELAY_LAMP_PIN` | 17 | 17 | applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp:22 | match |
| `RELAY_TV_PIN` | 18 | 18 | applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp:23 | match |
| `RELAY_AC_PIN` | 26 | 26 | applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp:24 | match |
| `STATUS_LED_PIN` | 2 | 2 | applications_on_platformio_and_circuit_studio/smart_home_touch_control/src/main.cpp:32 | match |

## Known Limitations

- The generator proves consistency between manifest, registry, and source constants. It does not prove that the hardware was bench-tested; the `status:` field is a human statement of evidence.
- Flowcharts describe algorithms and remain hand-authored in `docs/Implementation_Guide.md`.
