# Three-Axis CNC Digital Twin and Motion Supervisor

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

The project is a motion supervisor for a three-axis machine. It receives a G-code job from a web page, checks every line against the machine envelope and the allowed feed, refuses the whole job when one line is wrong, and then plays the planned motion in real time with an acceleration-limited model. The page, served by the board itself, shows the toolpath in three dimensions and the planned tool point. In this baseline the stepper outputs are disabled, so the twin is a simulation and no machine moves. The controller is a NanoKit Integrated ESP32 programmed with PlatformIO.

### Problem

A machine that executes a wrong program damages the tool, the part or itself. A supervisor that checks a job before any motion, and a model that shows what the machine is about to do, remove a class of errors at low cost. The project asks which checks are sufficient, how closely a simple motion model predicts the time and the path of a job, and what must be added before a model may be called a twin of a real machine.

### Objectives

1. Parse a defined subset of G-code and refuse everything outside it.
2. Check every target against a three-axis work envelope and every feed against a limit.
3. Model the motion of each segment with a trapezoid speed profile and predict the job time.
4. Serve a responsive web page that draws the path and the planned tool point.
5. Define and run the experiments that compare the model with a reference and, later, with a real axis.

### Scope of the Reference Implementation

Included: G0, G1, G21, G90, G91, M2, M30 with X, Y, Z and F; comments; envelope and feed checks; a job of up to 200 moves; trapezoid profile per segment with a stop at every corner; run, hold, resume and stop; a web page with an isometric view; an optional monitoring contact for an emergency stop. Not included: step pulse generation, arcs, tool and spindle commands, homing, look-ahead through corners, position feedback, and any comparison with a physical machine.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Controller and web server |
| Phone, tablet or computer with a browser | 1 | Shows the digital twin |
| USB cable | 1 | Power and upload |
| Optional, later stage: three STEP/DIR stepper drivers and motors | 3 | Low-energy test frame |
| Optional, later stage: emergency stop switch with two contacts | 1 | Cuts the motor supply and informs the firmware |
| Optional, later stage: 10 kOhm resistor | 1 | Pull-up on the shared ENABLE line |

The baseline needs only USB power. When a test frame is added later, the motor supply passes a fuse and the emergency stop switch before the drivers, the driver logic takes 3.3 V from Pin 13 or Pin 14, and all grounds are joined at the drivers.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/06_cnc_digital_twin) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Three-Axis CNC Digital Twin is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 37 | GPIO26 | X STEP · proposed | Output | Reserved for the X axis | 3.3 V logic |
| 3 | GPIO25 | X DIR · proposed | Output | Reserved for the X axis | 3.3 V logic |
| 19 | GPIO27 | Y STEP · proposed | Output | Reserved for the Y axis | 3.3 V logic |
| 15 | GPIO14 | Y DIR · proposed | Output | Reserved for the Y axis | 3.3 V logic |
| 38 | GPIO18 | Z STEP · proposed | Output | Reserved for the Z axis | 3.3 V logic |
| 16 | GPIO19 | Z DIR · proposed | Output | Reserved for the Z axis | 3.3 V logic |
| 8 | GPIO13 | ENABLE · proposed | Output | Shared, LOW = motors powered; held HIGH by the baseline, with a 10 kOhm pull-up to 3.3 V | 3.3 V logic |
| 7 | GPIO32 | Contact 1 · proposed | Input | Internal pull-up; LOW = released, HIGH = pressed or wire broken | 3.3 V logic |
| 17 | GPIO2 | LED | Output | On while a job is being simulated | 3.3 V logic |
| 12 or 31 | GND | Three STEP/DIR stepper drivers GND | Power | Logic ground joined with the motor supply ground | Common ground required |
| 12 or 31 | GND | Emergency stop monitoring contact Contact 2 | Power | Return of the contact | Common ground required |
| 13 or 14 | 3V3 | Three STEP/DIR stepper drivers VDD | Power | Logic supply of the drivers | 3.3 V rail, approx. 0.5-1 W available |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
06_cnc_digital_twin/
├── src/main.cpp           pins, drivers, state machine
├── include/               decision logic without any pin access, shared with the computer test
├── test/                  computer test of that logic
├── web_control/           Web Control and Web Control App: one interface, served by the board (LittleFS image)
├── docs/                  wiring and implementation guides
├── academic/              design sheet, editable report (Word) and presentation (PowerPoint)
└── nanokit.yaml           hardware manifest read by Genius and Circuit Studio
```

| Feature | Status |
|---|---|
| G-code subset parser with modal state | Implemented; logic tested on a computer; not hardware-tested |
| Envelope and feed checks with line numbers in the answer | Implemented; logic tested on a computer; not hardware-tested |
| Trapezoid and triangle speed profiles and job time | Implemented; logic tested on a computer; not hardware-tested |
| Real-time planned position of a running job | Implemented; logic tested on a computer; not hardware-tested |
| Web API and page served from LittleFS | Implemented; not hardware-tested |
| Emergency stop monitoring contact | Implemented; not hardware-tested |
| Step pulse generation for real axes | Not implemented |
| Comparison of the model with a measured machine | Not implemented |

The board creates the Wi-Fi network `NanoKit-CNC-Twin` (default password `nanokit-lab`; change it in `src/main.cpp` before real use). Open `http://192.168.4.1/`.

| Route | Method | Effect |
|---|---|---|
| `/api/job` | POST, plain text | Check a job. Answer: `accepted`, `segments`, `seconds`, `errorCount`, `errors` (line, code, text). A job with one error is refused as a whole |
| `/api/path` | GET | Envelope and the points of the accepted job, for the drawing |
| `/api/state` | GET | State, planned X Y Z, current job line, elapsed and planned time; `simulated` is always true and `outputs` always false in this baseline |
| `/api/run`, `/api/hold`, `/api/resume`, `/api/stop` | POST | Control of the simulated run |

States: 0 no job, 1 ready, 2 running, 3 hold, 4 done, 5 emergency stop. The onboard LED is on while a job runs.

## Build, Upload and First Run

```bash
pio run
pio run --target upload
pio run --target buildfs
pio run --target uploadfs
pio device monitor -b 115200
```

The firmware and the web interface are two separate uploads: `upload` writes the program, `uploadfs` writes the files of `web_control/` to the LittleFS partition. Repeat `uploadfs` whenever a file in `web_control/` changes.

1. Upload the program, then the web files (`pio run --target uploadfs`).
2. Join the network `NanoKit-CNC-Twin` and open `http://192.168.4.1/`.
3. Choose "Check job" with the example text; the page must report the number of moves and the planned time.
4. Change one coordinate to a value outside the envelope and check again; the job must be refused with the line number.
5. Choose "Run" and watch the planned tool point follow the path; try "Hold" and "Stop".

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_twin_logic.cpp -o test_twin_logic && ./test_twin_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/cnc_digital_twin-report.docx`](academic/cnc_digital_twin-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/cnc_digital_twin-presentation.pptx`](academic/cnc_digital_twin-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/06_cnc_digital_twin`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [Web Control and Web Control App](docs/Web_Control.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- This baseline moves nothing. Treat every later stage with motors as a machine - guard it and keep an emergency stop that cuts the motor supply itself.
- The page and the firmware never replace the emergency stop switch.
- A job accepted here is checked against the envelope in the firmware only; a real machine also needs end switches.
- Change the default network password before the board is used outside the laboratory.
