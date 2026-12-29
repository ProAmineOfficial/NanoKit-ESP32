# Smart Conveyor and Automatic Object Sorting System

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

A miniature conveyor sorts objects by colour. A break-beam sensor detects each object under a colour sensor, the firmware compares the measured colour with three learned references, and a servo gate is set just before the object reaches it so the object leaves the belt into its bin. Objects that match no reference, or follow too closely, go to a reject bin, and a blocked beam stops the belt. The controller is a NanoKit Integrated ESP32 programmed with PlatformIO.

### Problem

Sorting on a moving belt joins three questions - when is an object there, what is it, and when must the actuator move so that it acts on that object and not on its neighbour. The project asks how reliable a simple colour classifier is under real lighting, how spacing and belt speed limit the throughput, and how the machine must react to a jam.

### Objectives

1. Detect each object once and measure its colour while it moves.
2. Classify against learned references and reject uncertain objects.
3. Time the gate from the belt speed and the distance between sensor and gate.
4. Detect objects that are too close together and a jammed belt.
5. Measure sorting accuracy, throughput and jam detection, and compare classification rules.

### Scope of the Reference Implementation

Included: break-beam edge detection, colour readout, brightness-independent colour shares, nearest-reference classification with distance and margin limits, references stored in flash, a gate queue, spacing check, jam stop, counters, commands over the Serial Monitor. Not included: belt speed measurement, more than three classes, shape or size sorting, a camera, a web interface.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Controller |
| TCS34725 colour sensor breakout with LED | 1 | Colour of the object |
| Infrared break-beam sensor pair | 1 | Presence under the colour sensor |
| TB6612FNG motor driver | 1 | Belt motor |
| Geared DC motor, 6 to 12 V | 1 | Drives the belt |
| Micro servo with gate arm | 1 | Diverts objects into bins |
| Motor supply, 6 to 12 V, with fuse | 1 | Belt power |
| Emergency stop switch (latching) | 1 | Cuts the motor supply |
| 5 V regulator (1 A) | 1 | Servo supply |
| Push button and 10 kOhm resistor | 1 each | Start / stop and STBY pull-down |
| Miniature belt, frame, shade over the sensor, four bins | 1 | Mechanics |
| Test objects in three colours and others | 1 set | Experiments |

The motor supply passes a fuse and the emergency stop switch and feeds VM of the driver; a 5 V regulator on the same supply feeds the servo. The board is powered from USB while a computer sends the commands. The sensors and the driver logic take 3.3 V from Pin 13 or Pin 14. All grounds meet at the driver.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Smart Conveyor and Object Sorting System is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 23 | GPIO21 | I2C SDA · proposed | Bidirectional | I2C0 data line; open-drain, needs a pull-up to 3.3 V | 3.3 V logic; external pull-ups per module |
| 18 | GPIO22 | I2C SCL · proposed | Bidirectional | I2C0 clock line; open-drain, needs a pull-up to 3.3 V | 3.3 V logic; external pull-ups per module |
| 7 | GPIO32 | Receiver OUT · proposed | Input | Internal pull-up; LOW = object present | 3.3 V logic |
| 3 | GPIO25 | PWMA · proposed | Output | Belt speed | 3.3 V logic; PWM / LEDC |
| 37 | GPIO26 | AIN1 · proposed | Output | Belt direction input 1 | 3.3 V logic |
| 19 | GPIO27 | AIN2 · proposed | Output | Belt direction input 2 | 3.3 V logic |
| 8 | GPIO13 | STBY · proposed | Output | LOW puts the driver to sleep; add a 10 kOhm pull-down so the belt stays still during reset | 3.3 V logic |
| 20 | GPIO33 | Signal · proposed | Output | 50 Hz pulse; the angle selects the bin | 3.3 V logic; PWM / LEDC |
| 10 | GPIO4 | Leg 1 | Input | Internal pull-up keeps the pin HIGH; pressing reads LOW | 3.3 V logic |
| 17 | GPIO2 | LED | Output | Shows the machine state without extra wiring | 3.3 V logic |
| 12 or 31 | GND | TCS34725 colour sensor GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | Infrared break-beam sensor GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | TB6612FNG motor driver (belt) GND | Power | Common ground of board, driver and motor supply | Common ground required |
| 12 or 31 | GND | Diverter gate servo GND | Power | Servo ground joins the common ground | Common ground required |
| 12 or 31 | GND | Start / stop push button Leg 2 | Power | Pressing connects the GPIO to ground | Common ground required |
| 13 or 14 | 3V3 | TCS34725 colour sensor VIN | Power | Sensor supply | 3.3 V rail, approx. 0.5-1 W available |
| 13 or 14 | 3V3 | Infrared break-beam sensor VCC | Power | Supply of emitter and receiver | 3.3 V rail, approx. 0.5-1 W available |
| 13 or 14 | 3V3 | TB6612FNG motor driver (belt) VCC | Power | Logic supply of the driver | 3.3 V rail, approx. 0.5-1 W available |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
10_smart_conveyor_sorter/
├── src/main.cpp           pins, drivers, state machine
├── include/               decision logic without any pin access, shared with the computer test
├── test/                  computer test of that logic
├── docs/                  wiring and implementation guides
├── academic/              design sheet, editable report (Word) and presentation (PowerPoint)
└── nanokit.yaml           hardware manifest read by Genius and Circuit Studio
```

| Feature | Status |
|---|---|
| Colour shares independent of brightness | Implemented; logic tested on a computer; not hardware-tested |
| Nearest-reference classification with distance and margin limits | Implemented; logic tested on a computer; not hardware-tested |
| Gate queue and travel-time calculation | Implemented; logic tested on a computer; not hardware-tested |
| Presence edges, spacing check and jam detection | Implemented; logic tested on a computer; not hardware-tested |
| Colour sensor readout over I2C | Implemented; not hardware-tested |
| Belt drive and gate servo | Implemented; not hardware-tested |
| Learning and storing references on the machine | Implemented; not hardware-tested |
| Belt speed feedback | Not implemented |

Serial Monitor at 115200 baud:

| Command | Effect |
|---|---|
| `learn 1`, `learn 2`, `learn 3` | With the belt stopped and an object under the sensor, store its colour as the reference of that bin |
| `start` | Start the belt; refused when the colour sensor does not answer or the beam is blocked |
| `stop` | Stop the belt and forget the objects on it |
| `status` | Counters per bin, rejects, too-close objects and the three references |

The button on Pin 10 / GPIO4 starts and stops the belt. The onboard LED shows the state: short flash IDLE, slow blink RUNNING, long on FAULT.

## Build, Upload and First Run

```bash
pio run
pio run --target upload
pio device monitor -b 115200
```

1. With the motor supply off, upload the firmware; `status` must report the sensor as ok.
2. Put an object of each colour under the sensor and send `learn 1`, `learn 2`, `learn 3`.
3. Break the beam by hand and check that the Serial Monitor reports an object and a bin.
4. Set the three gate angles in `GATE_ANGLES` with the belt stopped.
5. Measure the belt speed, set `BELT_MM_PER_S` and `SENSOR_TO_GATE_MM`, then switch on the motor supply and send `start`.

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_sorter_logic.cpp -o test_sorter_logic && ./test_sorter_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/smart_conveyor_sorter-report.docx`](academic/smart_conveyor_sorter-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/smart_conveyor_sorter-presentation.pptx`](academic/smart_conveyor_sorter-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/10_smart_conveyor_sorter`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- The emergency stop must be reachable and must cut the motor supply itself.
- Guard the belt ends, the rollers and the gate; they pinch fingers.
- Use a low-voltage motor only (12 V or less).
- Stop the belt before reaching into the machine to clear a jam.
