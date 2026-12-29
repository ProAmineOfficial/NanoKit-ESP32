# NanoKit Drone 4X Quadcopter Flight Controller

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles, and its control and safety logic is tested on a computer. Nothing in this project has been run on real hardware as part of this edition, the inertial sensor driver is disabled and the motor outputs are locked, so the aircraft cannot arm. No flight is authorised.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

A flight controller for a four-rotor aircraft in Quad-X layout is built on the NanoKit Integrated ESP32. A 250 Hz control task on one processor core owns the four motor outputs, while Wi-Fi, the web server and the WebSocket link run on the other core and can only hand over validated pilot commands through a queue. A safety state machine decides in every cycle whether the motors may leave the stop pulse, and a browser Flight Deck, served by the board itself, shows only telemetry that a real driver marked valid. A second NanoKit carries the camera and audio payload and has no path to the motors. The reference implementation is a bench platform: the inertial sensor driver and the motor outputs are locked until their hardware has been verified.

### Problem

A multirotor is unstable without closed-loop control and dangerous when that control fails. A student design has to show three things at once: a control loop that keeps its timing while a network stack runs beside it, a clear rule for when the motors may run at all, and an operator interface that never shows a value the aircraft did not measure. Many hobby flight controllers hide these decisions; this project makes each of them explicit and testable.

### Objectives

1. Separate the deterministic flight loop from networking with two tasks on two cores and a command queue between them.
2. Implement a PID controller with output limit and anti-windup for roll, pitch and yaw rate, and a Quad-X mixer for four ESC outputs.
3. Define a safety state machine with explicit arming gates, failsafe on a lost or stale command link, and a latched emergency stop.
4. Serve a Flight Deck from the board as Web Control and Web Control App, with truthful telemetry over a WebSocket protocol.
5. Keep the camera and audio payload on a separate board that cannot command the motors.
6. Verify every stage on the bench with the propellers removed before any motor is allowed to turn.

### Scope of the Reference Implementation

Included in the reference implementation: flight task and network task, pilot command parser with limits, PID controllers, Quad-X mixer with ESC pulse generation, safety state machine, compile-time locks for unverified hardware, Flight Deck, camera node status service, and a computer test of the control and safety logic. Not included: a working inertial sensor driver and attitude estimation (the ICM-20948 driver is disabled), motor output on a real ESC (locked until the ESC protocol is confirmed), tuned gains, altitude hold, position hold, navigation, obstacle avoidance, and any flight. These are the work of the graduation project that builds on this edition.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Flight controller |
| NanoKit Integrated ESP32 (second board) | 1 | Camera and audio payload node; optional for the control work |
| USB data cable | 2 | Power, upload and Serial Monitor |
| Logic analyser or oscilloscope | 1 | Verify the four ESC pulses and the loop timing before any ESC is connected |
| Current-limited bench supply | 1 | Controlled power for every motor test |
| ICM-20948 inertial sensor breakout (3.3 V) | 1 | Attitude sensing on I2C; proposed, driver to be written and verified |
| Quad-X frame | 1 | Selection pending: mechanical analysis and measured mass |
| Brushless motors | 4 | Selection pending: chosen with propeller, voltage and thrust target |
| 4-in-1 ESC | 1 | Must explicitly accept analogue 1000 to 2000 us PWM; unconfirmed |
| Propellers, 2 clockwise and 2 counter-clockwise | 1 | Removed during every test of this edition |
| LiPo battery and regulated 5 V supply (BEC) | 1 | Selection pending: sized from measured current |

On the bench each NanoKit is powered from USB. The four motor signal pins carry 3.3 V logic only; motor power never passes through the board. In an aircraft the board is fed with regulated 5 V on Pin 11 or Pin 32 from a BEC that is rated for the controller and the verified payload, and the ESC ground is common with the board ground (Pin 12 or Pin 31). The battery, the ESC and the power distribution are selected from measured current and are not part of the verified design.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/nanokit_drone_4x) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how NanoKit Drone 4X - Academic Edition is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 23 | GPIO21 | [flight] I2C SDA | Bidirectional | Confirmed I2C0 SDA, module pull-ups | 3.3 V logic; external pull-ups per module |
| 18 | GPIO22 | [flight] I2C SCL | Bidirectional | Confirmed I2C0 SCL | 3.3 V logic; external pull-ups per module |
| 39 | GPIO17 | [flight] UART TX · proposed | Output | Recommended UART2 TX keeps USB Serial free; not bench-verified | 3.3 V logic |
| 40 | GPIO16 | [flight] UART RX · proposed | Input | Recommended UART2 RX; GNSS TX is 3.3 V on most M9N modules, verify | 3.3 V logic |
| 24 | GPIO23 | [flight] SPI MOSI · proposed | Output | Recommended VSPI MOSI | 3.3 V logic |
| 16 | GPIO19 | [flight] SPI MISO · proposed | Input | Recommended VSPI MISO | 3.3 V logic |
| 38 | GPIO18 | [flight] SPI SCLK · proposed | Output | Recommended VSPI clock | 3.3 V logic |
| 3 | GPIO25 | [flight] M1 | Output | M1 front-left CCW, LEDC channel 0 | 3.3 V logic; PWM / LEDC |
| 37 | GPIO26 | [flight] M2 | Output | M2 front-right CW, LEDC channel 1 | 3.3 V logic; PWM / LEDC |
| 19 | GPIO27 | [flight] M3 | Output | M3 rear-right CCW, LEDC channel 2 | 3.3 V logic; PWM / LEDC |
| 7 | GPIO32 | [flight] M4 | Output | M4 rear-left CW, LEDC channel 3 | 3.3 V logic; PWM / LEDC |
| 12 or 31 | GND | [flight] 4-in-1 ESC (signal inputs) GND | Power | Common signal ground with the ESC | Common ground required |
| 12 or 31 | GND | [flight] Regulated 5 V BEC GND | Power | Common ground | Common ground required |
| 11 or 32 | 5V | [flight] Regulated 5 V BEC 5V out | Power | Into NanoKit +5V_IN/OUT | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
nanokit_drone_4x/
├── firmware/platformio.ini      build entry of the flight controller; the sources are not copied
├── camera_node/platformio.ini   build entry of the camera and audio node (second NanoKit)
├── test/                        computer test of the PID controller, the mixer with its ESC lock, the safety states
├── docs/                        wiring, implementation, Web Control and Web Control App
├── academic/                    design sheet, editable thesis (Word) and presentation (PowerPoint)
├── images/                      circuit view and diagrams, generated by Genius
└── nanokit.yaml                 manifest; hardware_from the open-source NanoKit Drone 4X

Source code, built by the two entries above and kept in one place:
../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/
├── firmware/src, firmware/include     flight controller: config, core, control, sensors, network, navigation, storage
├── firmware/web_control/              Flight Deck: Web Control and Web Control App
└── camera_node/src, camera_node/include
```

| Feature | Status |
|---|---|
| PID controller: output limit, anti-windup, first-sample derivative | Implemented; logic tested on a computer; not hardware-tested |
| Quad-X mixer, pulse clamp and ESC lock | Implemented; logic tested on a computer; not hardware-tested |
| Safety state machine: arming gates, failsafe, emergency stop | Implemented; logic tested on a computer; not hardware-tested |
| 250 Hz flight task and network task on separate cores | Implemented; not hardware-tested |
| Pilot command parser and WebSocket protocol version 3 | Implemented; not hardware-tested |
| Flight Deck as Web Control and Web Control App | Implemented; not hardware-tested |
| Camera and audio node status service | Implemented; not hardware-tested |
| Inertial sensor driver and attitude estimation | Not implemented |
| Motor output on a verified ESC, gain tuning | Not implemented |
| Altitude hold, position hold, navigation, obstacle avoidance | Not implemented |

The flight controller creates the Wi-Fi network `NanoKit-Drone-4X` (bench password `NanoKit4X`, set in `firmware/include/config/board_config.h`; change it before any use outside the bench). Join it and open `http://192.168.4.1/`.

| Service | Address | Purpose |
|---|---|---|
| Flight Deck | `http://192.168.4.1/` | Web Control and Web Control App, files from `web_control/` on LittleFS |
| Status | `http://192.168.4.1/api/status` | Read-only state as JSON |
| Commands and telemetry | `ws://192.168.4.1:81` | Text packets, protocol version 3 |

A command is one line of `KEY=VALUE` fields: `PROTO=3;TYPE=CMD;SEQ=42;T=0;R=0;P=0;Y=0;A=0;CAL=0;STOP=0;MODE=MANUAL;`. The parser clamps throttle to 0 to 1000, roll and pitch targets to -25 to +25 degrees and the yaw rate to -120 to +120 degrees per second, and rejects a wrong version, type or sequence. The browser sends commands ten times per second; a command older than 600 ms counts as lost. Telemetry is sent ten times per second, and each optional measurement carries its own validity field.

## Build, Upload and First Run

```bash
# Flight controller (first NanoKit). Run from this project folder.
pio run -d firmware
pio run -d firmware --target upload      # the program
pio run -d firmware --target buildfs
pio run -d firmware --target uploadfs    # the Flight Deck files; again after every change in web_control/
pio device monitor -b 115200

# Camera and audio node (second NanoKit).
pio run -d camera_node
pio run -d camera_node --target upload
```

The two `platformio.ini` files of this edition contain no code. They tell PlatformIO to compile the sources of the open-source project, so there is one firmware to maintain and the thesis always describes the code that is built. Keep the repository layout: the paths are relative.

1. Remove every propeller. Do not connect an ESC to the board for the first run.
2. Upload the firmware and the Flight Deck files of the flight controller; they are two uploads.
3. Open the Serial Monitor at 115200 baud and read the start messages, then join `NanoKit-Drone-4X` and open `http://192.168.4.1/`.
4. Check that the Flight Deck reports the safety lock and marks the inertial sensor and attitude as unavailable. That is the correct state of this edition.
5. With a logic analyser on Pin 3 / GPIO25, Pin 37 / GPIO26, Pin 19 / GPIO27 and Pin 7 / GPIO32, confirm 50 Hz pulses of 1000 us on all four outputs, also while ARM is held.

## Tests

The PID controller, the Quad-X mixer with its ESC lock and the safety state machine are compiled on a computer, unchanged, with a small stand-in for the Arduino header (`test/host/Arduino.h`), and checked against the equations of this document:

```bash
R=../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/firmware
g++ -std=c++17 -Wall -Wextra -Werror -Itest/host -I$R/include test/test_flight_logic.cpp $R/src/core/safety_manager.cpp $R/src/control/motor_mixer.cpp -o test_flight_logic && ./test_flight_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/nanokit_drone_4x-report.docx`](academic/nanokit_drone_4x-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/nanokit_drone_4x-presentation.pptx`](academic/nanokit_drone_4x-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/nanokit_drone_4x`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Reference Implementation and Attribution

This edition is an academic presentation of **NanoKit Drone 4X**, an open-source project of this repository ([`open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter`](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/README.md)), created and developed by Amine Saoud ibn al-Bashir (Pro_Amine LLC) and licensed under GNU AGPL-3.0-only with the additional terms of the repository `NOTICE`. The firmware, the Flight Deck and the hardware definition are used from that project unchanged; this folder adds the thesis material, the experiments and a computer test. In your own report keep this attribution, and describe separately what you designed, built, measured and changed yourself.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [Web Control and Web Control App](docs/Web_Control.md)
- [Architecture of the reference implementation](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/docs/Architecture.md)
- [Safety rules and firmware protections](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/docs/Safety.md)
- [Bench test stages](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/docs/Testing.md)
- [PID tuning order](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/docs/PID_Tuning.md)
- [Wi-Fi and WebSocket protocol](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/docs/WiFi_WebSocket_Protocol.md)
- [Camera and audio node](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/docs/Camera_Audio_Node.md)
- [Bill of materials and selection gates](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_drone_4x_quadcopter/docs/Bill_of_Materials.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- Keep the propellers removed during wiring, upload, calibration, network, sensor, mixer and ESC signal tests.
- Do not attempt tethered or free flight with this reference revision. Passing builds and bench checks do not authorise flight.
- Never set a feature flag to 1 to make the interface look complete, and never set the ESC flag to 1 before the exact ESC has been verified on the bench.
- Use a current-limited bench supply for motor tests and keep a physical battery disconnect within reach.
- The firmware cannot detect a reversed propeller, a wrong motor order, a loose motor, an undersized ESC or a damaged battery. These need physical inspection.
- Follow the rules of your institution and the aviation rules of your country before any flight test.
