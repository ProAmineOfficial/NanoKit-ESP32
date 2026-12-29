# Camera-Based Autonomous Lane-Following Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

A two-wheel robot follows a miniature road with two lane lines. The work is split between two boards: an ESP32-CAM vision node takes small grayscale pictures, finds the lane centre and reports it with a confidence value; a NanoKit Integrated ESP32 receives these reports over a serial link, checks each one and steers the motors. The robot moves only while the reports are fresh and confident, and stops otherwise.

### Problem

Camera processing is slow and can fail without warning, while motor control must stay predictable. The project asks how to separate vision from motion so that a late, damaged or uncertain vision result can never drive the motors, and how much tracking accuracy a low-resolution camera on a small microcontroller reaches.

### Objectives

1. Detect the lane centre in a 160 x 120 grayscale picture with a threshold-based row scan.
2. Define a checked serial frame between the vision node and the motor controller.
3. Steer with a PD controller on the lane offset and stop on a stale link or low confidence.
4. Measure cross-track error, frame latency, missed-lane rate and safe-stop time.

### Scope of the Reference Implementation

Included: grayscale capture, adaptive threshold per row, lane centre and confidence, text frame with checksum, receive-only link, PD steering once per frame, stop on stale or weak frames. Not included: lens correction, perspective transform, curves beyond what the row scan tolerates, signs or obstacles, a learned segmentation model, video streaming.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Motor controller |
| ESP32-CAM board with OV2640 camera | 1 | Vision node |
| USB-serial adapter (3.3 V logic) | 1 | Programs the camera board |
| TB6612FNG dual motor driver | 1 | Drives both motors |
| Geared DC motor with wheel | 2 | Traction |
| Two-wheel chassis with caster and camera mast | 1 | Mechanics |
| Battery pack, 6 to 9 V, with fuse and switch | 1 | Motor supply |
| 5 V step-down regulator (2 A or more) | 1 | Supplies both boards |
| Push button and 10 kOhm resistor | 1 each | Start / stop and STBY pull-down |

The battery feeds the motor driver (VM) through a fuse and a switch, and a 5 V step-down regulator. The regulator runs the NanoKit through Pin 11 or Pin 32 and the camera board through its own 5 V pin. The camera board draws current in bursts, so give it short, thick supply wires and a capacitor of 470 uF or more next to it. The serial link is 3.3 V on both sides and needs the common ground.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/03_vision_lane_following_robot) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Camera-Based Lane-Following Robot is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 40 | GPIO16 | TX (its GPIO14) · proposed | Input | Lane frames at 115200 baud arrive on UART2 RX; both boards use 3.3 V logic | 3.3 V logic |
| 3 | GPIO25 | PWMA · proposed | Output | Speed of the left motor | 3.3 V logic; PWM / LEDC |
| 37 | GPIO26 | AIN1 · proposed | Output | Left motor direction input 1 | 3.3 V logic |
| 19 | GPIO27 | AIN2 · proposed | Output | Left motor direction input 2 | 3.3 V logic |
| 8 | GPIO13 | STBY · proposed | Output | LOW puts both outputs to sleep; add a 10 kOhm pull-down so the driver sleeps during reset | 3.3 V logic |
| 15 | GPIO14 | PWMB · proposed | Output | Speed of the right motor | 3.3 V logic; PWM / LEDC |
| 38 | GPIO18 | BIN1 · proposed | Output | Right motor direction input 1 | 3.3 V logic |
| 16 | GPIO19 | BIN2 · proposed | Output | Right motor direction input 2 | 3.3 V logic |
| 10 | GPIO4 | Leg 1 | Input | Internal pull-up keeps the pin HIGH; pressing reads LOW | 3.3 V logic |
| 17 | GPIO2 | LED | Output | Shows the robot state without extra wiring | 3.3 V logic |
| 12 or 31 | GND | ESP32-CAM vision node (OV2640) GND | Power | The serial link needs the common ground | Common ground required |
| 12 or 31 | GND | TB6612FNG dual motor driver GND | Power | Common ground of board, driver and battery | Common ground required |
| 12 or 31 | GND | Start / stop push button Leg 2 | Power | Pressing connects the GPIO to ground | Common ground required |
| 12 or 31 | GND | 5 V step-down regulator OUT- | Power | Regulator ground | Common ground required |
| 13 or 14 | 3V3 | TB6612FNG dual motor driver VCC | Power | Logic supply of the driver | 3.3 V rail, approx. 0.5-1 W available |
| 11 or 32 | 5V | 5 V step-down regulator OUT+ 5 V | Power | Runs the board; USB power is switched off automatically while it is present | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
03_vision_lane_following_robot/
├── src/main.cpp           pins, drivers, state machine
├── include/               decision logic without any pin access, shared with the computer test
├── test/                  computer test of that logic
├── docs/                  wiring and implementation guides
├── academic/              design sheet, editable report (Word) and presentation (PowerPoint)
└── nanokit.yaml           hardware manifest read by Genius and Circuit Studio
```

| Feature | Status |
|---|---|
| Row scan with adaptive threshold and contrast check | Implemented; logic tested on a computer; not hardware-tested |
| Lane offset and confidence from eight rows | Implemented; logic tested on a computer; not hardware-tested |
| Frame format with checksum and range checks | Implemented; logic tested on a computer; not hardware-tested |
| PD steering and the stale / weak frame watch | Implemented; logic tested on a computer; not hardware-tested |
| Camera capture on the ESP32-CAM | Implemented; not hardware-tested |
| Serial link between the two boards | Implemented; not hardware-tested |
| Motor control on the robot | Implemented; not hardware-tested |
| Curved-lane model or learned segmentation | Not implemented |

Serial link, camera node to NanoKit, 115200 baud, one line per picture:

```text
$L,<sequence 0-65535>,<offset -1000..1000>,<confidence 0-100>*<XOR checksum, two hex digits>
```

The offset is the lane centre relative to the picture centre: -1000 is the left edge, +1000 the right edge. The NanoKit prints its state, the last frame and the number of rejected frames on the Serial Monitor; the camera node prints frames per second on its own USB adapter.

## Build, Upload and First Run

```bash
pio run
pio run --target upload
pio device monitor -b 115200
```

1. Upload `camera_node/` to the ESP32-CAM and watch its monitor - it must print frames per second and a confidence that rises when it looks at the lane.
2. Upload the root project to the NanoKit with the wheels off the ground.
3. Connect GPIO14 of the camera board to Pin 40 / GPIO16 and the grounds; the NanoKit monitor must show `trusted=1` and zero rejected frames.
4. Press the button. The robot refuses to start without a fresh, confident frame.
5. Cover the camera - the wheels must stop within a quarter of a second.

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_lane_logic.cpp -o test_lane_logic && ./test_lane_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/vision_lane_following_robot-report.docx`](academic/vision_lane_following_robot-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/vision_lane_following_robot-presentation.pptx`](academic/vision_lane_following_robot-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/03_vision_lane_following_robot`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- The robot is blind outside the lane picture - run it only on a closed track without people or drops.
- Test with the wheels off the ground until covering the camera reliably stops them.
- The battery needs a fuse close to its positive terminal and a switch within reach.
- Lighting changes what the camera sees; repeat the contrast check whenever the room changes.
