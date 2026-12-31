# Genius Validation Report - Al-Bashir Store Assistant Robot - Academic Edition

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

- Generator: NanoKit Genius Generator 1.1.0
- Command: `python tools/genius/generate.py`
- Generated: 2026-12-31 03:43:15 UTC
- Board registry: `registry/nanokit-esp32.yaml` (NanoKit Integrated ESP32 V2020 SMD/THT)
- Result: **PASSED WITH WARNINGS** (0 errors, 1 warnings)

## Inputs

- `graduation_projects_for_universities_and_institutes/nanokit_al_bashir_store_assistant/nanokit.yaml` · sha256 fd5def8068da
- `open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h` · sha256 002014015597
- `open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/climate_logic.h` · sha256 9a2bdf83f0c1
- `open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/drivers.h` · sha256 6e3da6647a2e
- `open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/motion_classifier.h` · sha256 e730f20678bb
- `open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/motion_limiter.h` · sha256 2eb5a3e29a6e
- `open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/presence_logic.h` · sha256 bb98fef4f2ab
- `open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/robot_logic.h` · sha256 d835d13344e1
- `open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/src/main.cpp` · sha256 85d4a55c0caf
- `open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/nanokit.yaml` · sha256 295c2b0fd4d0

## Hardware Classification

- Confirmed: none
- Proposed: bus i2c0 (I2C), bus i2s0 (I2S), SG90-class pan servo (head), SSD1306 OLED face display (head), RGB status LED + resistors (head), HC-SR04 + ECHO divider (head), MPU-6050 motion sensor (base), DHT22 climate + pull-up (base), INMP441 I2S microphone (base), MAX98357A amp + speaker (base), Talk button + pull-up (base), Mic mute switch + pull-up (base), Onboard LED, Regulated 5 V supply (external)
- Blocked/TODO: none

## Rules Checked

flash-pin (GPIO6-11), input-only (GPIO34/35/36/39), uart0-shared (GPIO1/3), strapping (GPIO0/2/12/15), adc2-wifi, dac-capable, 5v-input level shifting, double-assigned GPIO, header-mismatch, i2c-collision, confirmed-needs-gpio, evidence (manifest GPIO vs firmware constant).

## Findings

| Level | Rule | Where | Message |
|---|---|---|---|
| warning | 5v-input | range.ECHO | range.ECHO: 5 V signal on GPIO34 needs the declared level shifting (divider). |
| info | strapping | heartbeat.LED | GPIO2 (NanoKit Pin 17): must be low or floating at boot for download mode; the onboard LED and a signal output are acceptable loads. |
| info | builtin-led | heartbeat.LED | heartbeat.LED uses GPIO2 (NanoKit Pin 17); the onboard LED will blink with this signal. |

## Code Evidence

| Symbol | Manifest GPIO | Code value | Location | Status |
|---|---:|---:|---|---|
| `I2C_SDA_PIN` | 21 | 21 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:15 | match |
| `I2C_SCL_PIN` | 22 | 22 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:16 | match |
| `AUDIO_BCLK_PIN` | 18 | 18 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:30 | match |
| `AUDIO_WS_PIN` | 19 | 19 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:31 | match |
| `PAN_SERVO_PIN` | 26 | 26 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:19 | match |
| `LED_RED_PIN` | 25 | 25 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:22 | match |
| `LED_GREEN_PIN` | 33 | 33 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:23 | match |
| `LED_BLUE_PIN` | 32 | 32 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:24 | match |
| `RANGE_TRIG_PIN` | 4 | 4 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:20 | match |
| `RANGE_ECHO_PIN` | 34 | 34 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:21 | match |
| `CLIMATE_DATA_PIN` | 27 | 27 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:27 | match |
| `AUDIO_IN_PIN` | 35 | 35 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:33 | match |
| `AUDIO_OUT_PIN` | 23 | 23 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:32 | match |
| `TALK_BUTTON_PIN` | 36 | 36 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:28 | match |
| `MIC_MUTE_PIN` | 39 | 39 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:29 | match |
| `HEARTBEAT_LED_PIN` | 2 | 2 | open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/firmware/include/al_bashir_pins.h:34 | match |

## Known Limitations

- The generator proves consistency between manifest, registry, and source constants. It does not prove that the hardware was bench-tested; the `status:` field is a human statement of evidence.
- Flowcharts describe algorithms and remain hand-authored in `docs/Implementation_Guide.md`.
