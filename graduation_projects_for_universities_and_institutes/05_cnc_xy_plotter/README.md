# Two-Axis CNC Pen Plotter

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

A two-axis machine draws vector paths with a pen. A NanoKit Integrated ESP32 reads a small subset of G-code line by line from the Serial Monitor, checks every target against the travel limits, and turns each straight segment into step pulses for two stepper drivers. The pen is lifted and lowered by a servo. The machine homes on two end switches and releases its motors on any fault.

### Problem

Moving two motors so that a pen draws a straight line between two points, at a chosen speed and without losing steps, needs interpolation and a speed profile. The project asks how to build that chain from a text command to step pulses on a small controller, and how the machine must react to wrong commands, limits and faults.

### Objectives

1. Parse a defined G-code subset and refuse everything outside it.
2. Convert millimetres to steps and interpolate straight segments so both axes arrive together.
3. Apply a trapezoid speed ramp so the motors do not lose steps.
4. Home on end switches, enforce travel limits and lift the pen on a fault.
5. Measure position error, repeatability and line straightness, and compare speed profiles.

### Scope of the Reference Implementation

Included: G0 G1 G21 G28 G90 G91 M3 M5 M17 M18 M114 with X Y F, comments, travel limits, Bresenham interpolation, trapezoid ramp per segment, homing with back-off, stop character, alarm state. Not included: arcs (G2 G3), look-ahead between segments, a Z axis, work offsets, a file sender, acceleration across corners.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Controller |
| NEMA 17 stepper motor | 2 | X and Y axes |
| STEP/DIR stepper driver (A4988 class) | 2 | Motor current control |
| Capacitor 100 uF, 35 V or more | 2 | Across VMOT and GND of each driver |
| Micro servo | 1 | Pen lift |
| End switch (normally closed) | 2 | Home position of X and Y |
| 12 V supply, 2 A or more, with fuse | 1 | Motor supply |
| Emergency stop switch (latching) | 1 | Cuts the 12 V motor supply |
| 5 V regulator (1 A) | 1 | Servo supply |
| 10 kOhm resistor | 1 | Pull-up on ENABLE |
| XY frame with belts or lead screws | 1 | Mechanics |

The 12 V supply passes a fuse and the emergency stop switch and feeds VMOT of both drivers; a 5 V regulator on the same supply feeds the servo. The board is powered from USB while a computer sends the G-code. Driver logic takes 3.3 V from Pin 13 or Pin 14. Logic ground and motor supply ground are joined at the drivers. Never connect or disconnect a motor while its driver is powered.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Two-Axis CNC Pen Plotter is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 37 | GPIO26 | STEP · proposed | Output | One pulse moves the X axis one microstep | 3.3 V logic |
| 3 | GPIO25 | DIR · proposed | Output | Level selects the X direction | 3.3 V logic |
| 8 | GPIO13 | ENABLE · proposed | Output | Shared by both drivers, LOW = motors powered; a 10 kOhm pull-up to 3.3 V keeps them off during reset | 3.3 V logic |
| 19 | GPIO27 | STEP · proposed | Output | One pulse moves the Y axis one microstep | 3.3 V logic |
| 15 | GPIO14 | DIR · proposed | Output | Level selects the Y direction | 3.3 V logic |
| 20 | GPIO33 | Signal · proposed | Output | 50 Hz pulse; one angle lifts the pen, one lowers it | 3.3 V logic; PWM / LEDC |
| 7 | GPIO32 | X min · proposed | Input | Internal pull-up; LOW while the switch is closed, HIGH when pressed | 3.3 V logic |
| 10 | GPIO4 | Y min · proposed | Input | Internal pull-up; LOW while the switch is closed, HIGH when pressed | 3.3 V logic |
| 12 or 31 | GND | X stepper driver (STEP/DIR) GND | Power | Logic ground joined with the motor supply ground | Common ground required |
| 12 or 31 | GND | Y stepper driver (STEP/DIR) GND | Power | Logic ground joined with the motor supply ground | Common ground required |
| 12 or 31 | GND | Pen-lift servo GND | Power | Servo ground joins the common ground | Common ground required |
| 12 or 31 | GND | X and Y end switches Common | Power | Both switches return to ground | Common ground required |
| 13 or 14 | 3V3 | X stepper driver (STEP/DIR) VDD | Power | Logic supply | 3.3 V rail, approx. 0.5-1 W available |
| 13 or 14 | 3V3 | Y stepper driver (STEP/DIR) VDD | Power | Logic supply | 3.3 V rail, approx. 0.5-1 W available |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
05_cnc_xy_plotter/
├── src/main.cpp           pins, drivers, state machine
├── include/               decision logic without any pin access, shared with the computer test
├── test/                  computer test of that logic
├── docs/                  wiring and implementation guides
├── academic/              design sheet, editable report (Word) and presentation (PowerPoint)
└── nanokit.yaml           hardware manifest read by Genius and Circuit Studio
```

| Feature | Status |
|---|---|
| G-code subset parser with modal state and comments | Implemented; logic tested on a computer; not hardware-tested |
| Travel limits in absolute and relative mode | Implemented; logic tested on a computer; not hardware-tested |
| Bresenham interpolation in step space | Implemented; logic tested on a computer; not hardware-tested |
| Feed along the path and trapezoid ramp | Implemented; logic tested on a computer; not hardware-tested |
| Step pulse generation for two drivers | Implemented; not hardware-tested |
| Homing on two end switches with back-off | Implemented; not hardware-tested |
| Pen servo, stop character and alarm state | Implemented; not hardware-tested |
| Arcs and look-ahead between segments | Not implemented |

Serial Monitor at 115200 baud, one command per line. Every line is answered with `ok` or `error:<number> <reason>`.

| Command | Effect |
|---|---|
| `G28` | Lift the pen, home X then Y, set the position to zero |
| `G0 X.. Y..` | Lift the pen and travel fast |
| `G1 X.. Y.. F..` | Move in a straight line at the feed in mm/min |
| `G90` / `G91` | Absolute / relative coordinates |
| `M3` / `M5` | Pen down / pen up |
| `M17` / `M18` | Power / release the motors (releasing cancels the home position) |
| `M114` | Report position, pen and feed |
| `!` | Stop the running move and raise an alarm |

Errors: 1 unsupported word, 2 bad number, 3 outside the limits, 4 not homed, 5 line too long.

## Build, Upload and First Run

```bash
pio run
pio run --target upload
pio device monitor -b 115200
```

1. Set the current limit of each driver for your motor before connecting the motor.
2. With the 12 V supply off, upload the firmware and send `M114`; the answer must be a position line.
3. Press each end switch by hand and check with a multimeter that Pin 7 and Pin 10 go HIGH.
4. Switch on 12 V, keep a hand on the emergency stop, and send `G28`. If an axis runs away from its switch, change `X_DIR_POSITIVE` or `Y_DIR_POSITIVE`.
5. Send `G1 X20 Y20 F600`, then `M3`, a square of four `G1` lines, and `M5`.

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_plotter_logic.cpp -o test_plotter_logic && ./test_plotter_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/cnc_xy_plotter-report.docx`](academic/cnc_xy_plotter-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/cnc_xy_plotter-presentation.pptx`](academic/cnc_xy_plotter-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/05_cnc_xy_plotter`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- The emergency stop must be reachable and must cut the motor supply itself.
- Keep hands, hair and sleeves out of the frame while the motors are powered; belts and carriages pinch.
- Stepper drivers and motors get hot. Set the current limit and let the parts cool before touching them.
- Never unplug a motor from a powered driver.
- This is a pen plotter. Do not mount a laser, a spindle or a heated tool on it.
