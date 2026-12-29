# Ultrasonic Obstacle-Avoidance Robot with Servo Scanning

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

A two-wheel robot drives through an indoor course without touching obstacles. One ultrasonic sensor on a servo measures the distance ahead; when something is too close the robot stops, looks left and right, and pivots towards the side with more free space. If both sides are closed, or the sensor falls silent, it stays stopped and waits for a person. The controller is a NanoKit Integrated ESP32 programmed with PlatformIO.

### Problem

A single fixed distance sensor tells a robot that something is in the way, not where the free space is. The project asks how far one scanning sensor and a small decision rule can take a robot through a cluttered course, and how the robot must behave when its only sensor gives no usable answer.

### Objectives

1. Measure distance reliably with an ultrasonic sensor and filter single wrong readings.
2. Scan left and right with a servo and choose a direction from the two readings.
3. Stop safely for a close obstacle, a closed corner and a silent sensor.
4. Measure collisions, minimum clearance and completion time, and compare fixed with adaptive thresholds.

### Scope of the Reference Implementation

Included: ultrasonic ranging with a median of three, sensor-alive check before the first start, stop and scan, timed pivot, trapped detection, one start/stop button. Not included: wheel encoders, heading measurement, mapping, speed control, cliff or bumper sensors.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Controller |
| HC-SR04 ultrasonic sensor | 1 | Distance ahead and to the sides |
| Resistors 1 kOhm and 2 kOhm | 1 each | Divider for the 5 V echo signal |
| SG90 micro servo with sensor bracket | 1 | Turns the sensor |
| TB6612FNG dual motor driver | 1 | Drives both motors |
| Geared DC motor with wheel | 2 | Traction |
| Two-wheel chassis with caster | 1 | Mechanics |
| Battery pack, 6 to 9 V, with fuse and switch | 1 | Motor supply |
| 5 V step-down regulator (2 A or more) | 1 | Board, sensor and servo supply |
| Push button and 10 kOhm resistor | 1 each | Start / stop and STBY pull-down |

The battery feeds the motor driver (VM) through a fuse and a switch, and a 5 V step-down regulator. The regulator runs the board through Pin 11 or Pin 32, the ultrasonic sensor and the servo. A small servo can draw several hundred milliamperes when it starts, so it is wired to the regulator directly, not to a board pin. The driver logic takes 3.3 V from Pin 13 or Pin 14. All grounds meet at one point.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/02_obstacle_avoidance_robot) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Ultrasonic Obstacle-Avoidance Robot is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 36 | GPIO5 | TRIG · proposed | Output | A 10 microsecond pulse starts one measurement | 3.3 V logic |
| 2 | GPIO34 | ECHO · proposed | Input | 5 V echo pulse reduced by a 1 kOhm / 2 kOhm divider | input-only pin; 5V signal: level shift divider |
| 20 | GPIO33 | Signal · proposed | Output | 50 Hz pulse, 0.5 to 2.4 ms sets the angle | 3.3 V logic; PWM / LEDC |
| 3 | GPIO25 | PWMA · proposed | Output | Speed of the left motor | 3.3 V logic; PWM / LEDC |
| 37 | GPIO26 | AIN1 · proposed | Output | Left motor direction input 1 | 3.3 V logic |
| 19 | GPIO27 | AIN2 · proposed | Output | Left motor direction input 2 | 3.3 V logic |
| 8 | GPIO13 | STBY · proposed | Output | LOW puts both outputs to sleep; add a 10 kOhm pull-down so the driver sleeps during reset | 3.3 V logic |
| 15 | GPIO14 | PWMB · proposed | Output | Speed of the right motor | 3.3 V logic; PWM / LEDC |
| 38 | GPIO18 | BIN1 · proposed | Output | Right motor direction input 1 | 3.3 V logic |
| 16 | GPIO19 | BIN2 · proposed | Output | Right motor direction input 2 | 3.3 V logic |
| 10 | GPIO4 | Leg 1 | Input | Internal pull-up keeps the pin HIGH; pressing reads LOW | 3.3 V logic |
| 17 | GPIO2 | LED | Output | Shows the robot state without extra wiring | 3.3 V logic |
| 12 or 31 | GND | HC-SR04 ultrasonic sensor GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | SG90 scan servo GND | Power | Servo ground joins the common ground | Common ground required |
| 12 or 31 | GND | TB6612FNG dual motor driver GND | Power | Common ground of board, driver and battery | Common ground required |
| 12 or 31 | GND | Start / stop push button Leg 2 | Power | Pressing connects the GPIO to ground | Common ground required |
| 12 or 31 | GND | 5 V step-down regulator OUT- | Power | Regulator ground | Common ground required |
| 13 or 14 | 3V3 | TB6612FNG dual motor driver VCC | Power | Logic supply of the driver | 3.3 V rail, approx. 0.5-1 W available |
| 11 or 32 | 5V | HC-SR04 ultrasonic sensor VCC | Power | Sensor supply from the regulator | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
| 11 or 32 | 5V | 5 V step-down regulator OUT+ 5 V | Power | Runs the board; USB power is switched off automatically while it is present | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
02_obstacle_avoidance_robot/
├── src/main.cpp           pins, drivers, state machine
├── include/               decision logic without any pin access, shared with the computer test
├── test/                  computer test of that logic
├── docs/                  wiring and implementation guides
├── academic/              design sheet, editable report (Word) and presentation (PowerPoint)
└── nanokit.yaml           hardware manifest read by Genius and Circuit Studio
```

| Feature | Status |
|---|---|
| Echo time to distance and median of three | Implemented; logic tested on a computer; not hardware-tested |
| Sensor-alive watch and stop rule | Implemented; logic tested on a computer; not hardware-tested |
| Turn decision from the left and right readings | Implemented; logic tested on a computer; not hardware-tested |
| Servo angle to LEDC duty | Implemented; logic tested on a computer; not hardware-tested |
| Ranging, servo scan and timed pivot on the robot | Implemented; not hardware-tested |
| State machine with button, LED and trapped detection | Implemented; not hardware-tested |
| Heading or distance feedback from encoders | Not implemented |

The Serial Monitor at 115200 baud prints the state, the front distance and each scan result. There are no commands: the settings are constants at the top of `src/main.cpp` (`STOP_DISTANCE_CM`, `CLEAR_DISTANCE_CM`, `TURN_TIME_MS`, `CRUISE_SPEED`, the servo pulse range).

The onboard LED shows the state: short flash IDLE, slow blink DRIVING, fast blink TURNING, long on BLOCKED.

## Build, Upload and First Run

```bash
pio run
pio run --target upload
pio device monitor -b 115200
```

1. Lift the robot so the wheels are free and upload the firmware.
2. Hold a flat object 20 to 100 cm in front of the sensor; the Serial Monitor must print that distance.
3. Press the button. The robot refuses to start until the sensor has produced one real echo.
4. Move the object closer than 25 cm and watch the servo look left and right, then one wheel turn each way.
5. Only then put the robot on the floor. The same button always stops it.

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_avoid_logic.cpp -o test_avoid_logic && ./test_avoid_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/obstacle_avoidance_robot-report.docx`](academic/obstacle_avoidance_robot-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/obstacle_avoidance_robot-presentation.pptx`](academic/obstacle_avoidance_robot-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/02_obstacle_avoidance_robot`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- Ultrasound misses thin legs, glass edges, soft fabric and stairs going down. Run the robot only on a closed, level course.
- Test with the wheels off the ground first.
- The battery needs a fuse close to its positive terminal and a switch within reach.
- Keep fingers away from the servo bracket while it scans.
