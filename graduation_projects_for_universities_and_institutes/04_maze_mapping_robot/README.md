# Autonomous Maze-Mapping and Navigation Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

A two-wheel robot explores a maze built on a square grid. It moves one cell at a time using wheel encoders, looks for walls in front, to the left and to the right with three ultrasonic sensors, and stores what it sees in a wall map. A flood-fill search on that map chooses every next step, first towards the goal and then back to the start. The controller is a NanoKit Integrated ESP32 programmed with PlatformIO.

### Problem

A robot that follows one wall can circle forever in a maze with islands and never learns anything for the next run. The project asks how a robot with simple sensors can build a map while it moves, plan on an incomplete map, and notice when its own position estimate can no longer be trusted.

### Objectives

1. Move by exact cells and quarter turns using quadrature wheel encoders.
2. Record walls in a grid map from three distance readings per cell.
3. Plan the next step with a flood-fill search on the partly known map.
4. Stop when a wheel stalls or a move times out, because the position is then uncertain.
5. Compare flood fill with wall following on cells visited, path length and collisions.

### Scope of the Reference Implementation

Included: encoder odometry in ticks, cell and quarter-turn moves with wheel synchronisation, two-of-three wall detection, a 6 x 6 wall map, flood fill with unknown sides treated as open, exploration to a goal cell and return, a printed text map. Not included: position correction from the walls, diagonal or continuous motion, speed profiles, saving the map in flash, a gyroscope.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Controller |
| Geared DC motor with quadrature encoder and wheel | 2 | Traction and odometry |
| TB6612FNG dual motor driver | 1 | Drives both motors |
| HC-SR04 ultrasonic sensor | 3 | Walls in front, left and right |
| Resistors 1 kOhm and 2 kOhm | 3 each | Dividers for the three 5 V echo signals |
| Two-wheel chassis with caster | 1 | Mechanics |
| Battery pack, 6 to 9 V, with fuse and switch | 1 | Motor supply |
| 5 V step-down regulator (1 A or more) | 1 | Board and sensor supply |
| Push button and 10 kOhm resistor | 1 each | Start / stop and STBY pull-down |
| Maze, 6 x 6 cells of 180 mm with walls | 1 | Test environment |

The battery feeds the motor driver (VM) through a fuse and a switch, and a 5 V step-down regulator. The regulator runs the board through Pin 11 or Pin 32 and the three ultrasonic sensors. The encoders and the driver logic take 3.3 V from Pin 13 or Pin 14, so the encoder outputs are 3.3 V signals. All grounds meet at one point.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/04_maze_mapping_robot) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Maze-Mapping and Navigation Robot is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 40 | GPIO16 | Left A · proposed | Input | Interrupt on every rising edge | 3.3 V logic |
| 39 | GPIO17 | Left B · proposed | Input | Its level at the edge gives the direction | 3.3 V logic |
| 36 | GPIO5 | Right A · proposed | Input | Interrupt on every rising edge | 3.3 V logic |
| 24 | GPIO23 | Right B · proposed | Input | Its level at the edge gives the direction | 3.3 V logic |
| 20 | GPIO33 | Front TRIG · proposed | Output | Starts a front measurement | 3.3 V logic |
| 2 | GPIO34 | Front ECHO · proposed | Input | 1 kOhm / 2 kOhm divider | input-only pin; 5V signal: level shift divider |
| 7 | GPIO32 | Left TRIG · proposed | Output | Starts a left measurement | 3.3 V logic |
| 6 | GPIO35 | Left ECHO · proposed | Input | 1 kOhm / 2 kOhm divider | input-only pin; 5V signal: level shift divider |
| 23 | GPIO21 | Right TRIG · proposed | Output | Starts a right measurement | 3.3 V logic |
| 5 | GPIO36 | Right ECHO · proposed | Input | 1 kOhm / 2 kOhm divider | input-only pin; 5V signal: level shift divider |
| 3 | GPIO25 | PWMA · proposed | Output | Speed of the left motor | 3.3 V logic; PWM / LEDC |
| 37 | GPIO26 | AIN1 · proposed | Output | Left motor direction input 1 | 3.3 V logic |
| 19 | GPIO27 | AIN2 · proposed | Output | Left motor direction input 2 | 3.3 V logic |
| 8 | GPIO13 | STBY · proposed | Output | LOW puts both outputs to sleep; add a 10 kOhm pull-down so the driver sleeps during reset | 3.3 V logic |
| 15 | GPIO14 | PWMB · proposed | Output | Speed of the right motor | 3.3 V logic; PWM / LEDC |
| 38 | GPIO18 | BIN1 · proposed | Output | Right motor direction input 1 | 3.3 V logic |
| 16 | GPIO19 | BIN2 · proposed | Output | Right motor direction input 2 | 3.3 V logic |
| 10 | GPIO4 | Leg 1 | Input | Internal pull-up keeps the pin HIGH; pressing reads LOW | 3.3 V logic |
| 17 | GPIO2 | LED | Output | Shows the robot state without extra wiring | 3.3 V logic |
| 12 or 31 | GND | Two quadrature wheel encoders GND | Power | Encoder ground | Common ground required |
| 12 or 31 | GND | Three HC-SR04 sensors GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | TB6612FNG dual motor driver GND | Power | Common ground of board, driver and battery | Common ground required |
| 12 or 31 | GND | Start / stop push button Leg 2 | Power | Pressing connects the GPIO to ground | Common ground required |
| 12 or 31 | GND | 5 V step-down regulator OUT- | Power | Regulator ground | Common ground required |
| 13 or 14 | 3V3 | Two quadrature wheel encoders VCC | Power | Encoder supply | 3.3 V rail, approx. 0.5-1 W available |
| 13 or 14 | 3V3 | TB6612FNG dual motor driver VCC | Power | Logic supply of the driver | 3.3 V rail, approx. 0.5-1 W available |
| 11 or 32 | 5V | Three HC-SR04 sensors VCC | Power | Sensor supply from the regulator | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
| 11 or 32 | 5V | 5 V step-down regulator OUT+ 5 V | Power | Runs the board; USB power is switched off automatically while it is present | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
04_maze_mapping_robot/
├── src/main.cpp           pins, drivers, state machine
├── include/               decision logic without any pin access, shared with the computer test
├── test/                  computer test of that logic
├── docs/                  wiring and implementation guides
├── academic/              design sheet, editable report (Word) and presentation (PowerPoint)
└── nanokit.yaml           hardware manifest read by Genius and Circuit Studio
```

| Feature | Status |
|---|---|
| Wall map with both sides of every wall | Implemented; logic tested on a computer; not hardware-tested |
| Flood-fill distances on a partly known map | Implemented; logic tested on a computer; not hardware-tested |
| Next-step choice and turn computation | Implemented; logic tested on a computer; not hardware-tested |
| Exploration and return in a simulated maze | Implemented; logic tested on a computer; not hardware-tested |
| Encoder counting with interrupts | Implemented; not hardware-tested |
| Cell move, quarter turn, stall and timeout detection | Implemented; not hardware-tested |
| Wall detection with three ultrasonic sensors | Implemented; not hardware-tested |
| Position correction from side walls | Not implemented |

The Serial Monitor at 115200 baud prints every pose, each fault with its cell, and a text drawing of the map at the goal and back at the start. There are no commands. The values that must be measured first are constants at the top of `src/main.cpp`: `TICKS_PER_MM`, `TICKS_PER_QUARTER_TURN`, `CELL_MM`, `WALL_DISTANCE_CM`.

The onboard LED shows the state: short flash IDLE, slow blink moving, quick blink at the goal, long on FAULT.

## Build, Upload and First Run

```bash
pio run
pio run --target upload
pio device monitor -b 115200
```

1. Measure `TICKS_PER_MM` - push the robot 500 mm by hand, read the tick count, divide.
2. With the wheels off the ground, start once and check that both wheels turn forward and both counters rise.
3. Tune `TICKS_PER_QUARTER_TURN` on the floor until four turns bring the robot back to its heading.
4. Place the robot in cell (0,0) facing north and press the button. The same button stops any move.
5. At the goal read the printed map, then press the button to send the robot back.

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_maze_logic.cpp -o test_maze_logic && ./test_maze_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/maze_mapping_robot-report.docx`](academic/maze_mapping_robot-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/maze_mapping_robot-presentation.pptx`](academic/maze_mapping_robot-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/04_maze_mapping_robot`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- Test with the wheels off the ground until both counters rise when both wheels turn forward.
- The battery needs a fuse close to its positive terminal and a switch within reach.
- Run the robot only inside the closed maze; it does not detect table edges.
- After any FAULT put the robot back at the start by hand; its position is no longer known.
