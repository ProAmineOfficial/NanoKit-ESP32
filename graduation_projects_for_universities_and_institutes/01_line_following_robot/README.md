# Line-Following Mobile Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

A two-wheel differential-drive robot follows a dark line on a bright floor. Five analog reflectance sensors give the lateral position of the line, a proportional-derivative controller turns that position into two wheel speeds, and a small state machine handles calibration, start, stop and a lost line. The controller is a NanoKit Integrated ESP32 programmed with PlatformIO.

### Problem

A robot that follows a line with one or two on/off sensors oscillates and leaves the line in curves. The project asks how a continuous position estimate from an array of sensors and a tuned PD controller improve tracking accuracy and speed, and how the robot should behave when the line disappears.

### Objectives

1. Estimate the line position continuously from five calibrated reflectance readings.
2. Design and tune a PD steering controller for a differential-drive chassis.
3. Define safe behaviour for calibration faults, a lost line and operator stop.
4. Measure tracking error, lap time and recovery, and compare P control with PD control.

### Scope of the Reference Implementation

Included: sensor calibration by sweeping, weighted position estimate, PD steering, lost-line search with timeout, one start/stop button, tuning over the Serial Monitor. Not included: wheel encoders, speed control, junction or branch handling, battery monitoring, wireless telemetry.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Controller |
| 5-channel analog reflectance sensor array | 1 | Line position |
| TB6612FNG dual motor driver | 1 | Drives both motors |
| Geared DC motor with wheel | 2 | Traction |
| Two-wheel chassis with caster | 1 | Mechanics |
| Battery pack, 6 to 9 V, with fuse and switch | 1 | Motor supply |
| 5 V step-down regulator (1 A or more) | 1 | Board supply from the battery |
| Push button | 1 | Calibrate / start / stop |
| 10 kOhm resistor | 1 | Pull-down on the driver's STBY input |

The battery feeds the motor driver (VM) through a fuse and a switch, and a 5 V step-down regulator that runs the board through Pin 11 or Pin 32. The sensors and the driver logic take 3.3 V from Pin 13 or Pin 14. All grounds meet at one point. Never power the motors from the board's 5 V or 3.3 V pins.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/01_line_following_robot) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Line-Following Mobile Robot is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 5 | GPIO36 | OUT1 far left · proposed | Input | ADC1_CH0, input-only pin | input-only pin; 3.3 V logic; ADC1_CH0 |
| 4 | GPIO39 | OUT2 left · proposed | Input | ADC1_CH3, input-only pin | input-only pin; 3.3 V logic; ADC1_CH3 |
| 2 | GPIO34 | OUT3 centre · proposed | Input | ADC1_CH6, input-only pin | input-only pin; 3.3 V logic; ADC1_CH6 |
| 6 | GPIO35 | OUT4 right · proposed | Input | ADC1_CH7, input-only pin | input-only pin; 3.3 V logic; ADC1_CH7 |
| 7 | GPIO32 | OUT5 far right · proposed | Input | ADC1_CH4 | 3.3 V logic; ADC1_CH4 |
| 3 | GPIO25 | PWMA · proposed | Output | Speed of the left motor | 3.3 V logic; PWM / LEDC |
| 37 | GPIO26 | AIN1 · proposed | Output | Left motor direction input 1 | 3.3 V logic |
| 19 | GPIO27 | AIN2 · proposed | Output | Left motor direction input 2 | 3.3 V logic |
| 8 | GPIO13 | STBY · proposed | Output | LOW puts both outputs to sleep; add a 10 kOhm pull-down so the driver sleeps during reset | 3.3 V logic |
| 15 | GPIO14 | PWMB · proposed | Output | Speed of the right motor | 3.3 V logic; PWM / LEDC |
| 38 | GPIO18 | BIN1 · proposed | Output | Right motor direction input 1 | 3.3 V logic |
| 16 | GPIO19 | BIN2 · proposed | Output | Right motor direction input 2 | 3.3 V logic |
| 10 | GPIO4 | Leg 1 | Input | Internal pull-up keeps the pin HIGH; pressing reads LOW | 3.3 V logic |
| 17 | GPIO2 | LED | Output | Shows the robot state without extra wiring | 3.3 V logic |
| 12 or 31 | GND | 5-channel reflectance array GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | TB6612FNG dual motor driver GND | Power | Common ground of board, driver and battery | Common ground required |
| 12 or 31 | GND | Start / stop push button Leg 2 | Power | Pressing connects the GPIO to ground | Common ground required |
| 12 or 31 | GND | 5 V step-down regulator OUT- | Power | Regulator ground | Common ground required |
| 13 or 14 | 3V3 | 5-channel reflectance array VCC | Power | Sensor supply | 3.3 V rail, approx. 0.5-1 W available |
| 13 or 14 | 3V3 | TB6612FNG dual motor driver VCC | Power | Logic supply of the driver | 3.3 V rail, approx. 0.5-1 W available |
| 11 or 32 | 5V | 5 V step-down regulator OUT+ 5 V | Power | Runs the board; USB power is switched off automatically while it is present | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
01_line_following_robot/
├── src/main.cpp           pins, drivers, state machine
├── include/               decision logic without any pin access, shared with the computer test
├── test/                  computer test of that logic
├── docs/                  wiring and implementation guides
├── academic/              design sheet, editable report (Word) and presentation (PowerPoint)
└── nanokit.yaml           hardware manifest read by Genius and Circuit Studio
```

| Feature | Status |
|---|---|
| Sensor calibration and normalisation | Implemented; logic tested on a computer; not hardware-tested |
| Weighted line position with lost-line memory | Implemented; logic tested on a computer; not hardware-tested |
| PD steering with output clamping | Implemented; logic tested on a computer; not hardware-tested |
| Motor driver control with standby as the safe state | Implemented; not hardware-tested |
| State machine with button and status LED | Implemented; not hardware-tested |
| Tuning commands over the Serial Monitor | Implemented; not hardware-tested |
| Wheel encoders and speed control | Not implemented |

Serial Monitor at 115200 baud:

| Command | Effect |
|---|---|
| `kp <value>` | Proportional gain, 0 to 2 |
| `kd <value>` | Derivative gain, 0 to 20 |
| `speed <value>` | Base speed, 0 to 220 PWM counts |
| `status` | Current state and gains |
| `stop` | Stop the motors and return to IDLE |

The onboard LED shows the state: short flash IDLE, fast blink CALIBRATING, solid READY, slow blink RUNNING, long on FAULT.

## Build, Upload and First Run

```bash
pio run
pio run --target upload
pio device monitor -b 115200
```

1. Lift the robot so the wheels are free and upload the firmware.
2. Press the button; during the fast blink move the sensors slowly across the line several times.
3. A solid LED means the calibration is usable. A long-on LED means one sensor never saw both floor and line.
4. Put the robot on the line and press the button again to start. The same button always stops it.

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_line_logic.cpp -o test_line_logic && ./test_line_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/line_following_robot-report.docx`](academic/line_following_robot-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/line_following_robot-presentation.pptx`](academic/line_following_robot-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/01_line_following_robot`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- Test with the wheels off the ground first; a wrong gain makes the robot spin at once.
- The battery needs a fuse close to its positive terminal and a switch within reach.
- The button stops the robot, but it is software. Keep a hand on the power switch during the first runs.
- Charge lithium cells only with a proper charger and never leave them unattended.
