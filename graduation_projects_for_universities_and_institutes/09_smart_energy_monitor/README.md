# Smart Low-Voltage Energy Monitoring

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

An energy monitor for low-voltage DC circuits measures voltage and current with a shunt-based sensor ten times per second, computes power, and integrates it to energy with two numerical rules side by side. It opens a load switch when the current stays above a limit and marks readings it cannot trust. A NanoKit Integrated ESP32 runs the measurement and serves a live web dashboard from its own Wi-Fi network. The design is for circuits of 26 V or less and has no connection to mains voltage.

### Problem

Energy is not measured, it is computed from samples of voltage and current, so its accuracy depends on the sensor, the sampling and the integration rule. The project asks how accurate a small monitor can be against a reference meter, what happens to the result when samples are lost, and how the monitor should protect the circuit it measures.

### Objectives

1. Read bus and shunt voltage from a digital sensor and convert them to volts, amperes and watts.
2. Integrate power to energy and compare the rectangle with the trapezoid rule.
3. Detect invalid readings and keep them out of the result.
4. Disconnect the load on sustained overcurrent, independently of the browser.
5. Measure power error, accumulated energy error and sample loss against a reference meter.

### Scope of the Reference Implementation

Included: sensor configuration and readout over I2C, register conversions, two energy integrators, dropped sample counter, overcurrent trip with latch, load switch, JSON API, web dashboard with chart. Not included: AC or mains measurement, several channels, calibration storage, tariff and cost calculation, logging to a card or a cloud service.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Controller and web server |
| INA219 current and voltage breakout with 0.1 ohm shunt | 1 | High-side measurement |
| Logic-level MOSFET switch module | 1 | Disconnects the load |
| DC source, 5 to 24 V, current-limited | 1 | Supply of the measured circuit |
| Fuse and holder, rated below 3 A | 1 | Protection of the measured circuit |
| Resistive loads (power resistors or lamps) | 3 | Known test loads |
| 10 kOhm resistor | 1 | Pull-down on the MOSFET input |
| Reference multimeter or power meter | 1 | Comparison |

The board is powered from USB. The sensor's logic takes 3.3 V from Pin 13 or Pin 14. The measured circuit is separate - source plus, fuse, sensor VIN+, sensor VIN-, load, MOSFET switch, source minus - and shares only its ground with the board. The sensor measures on the high side, so the bus voltage is the voltage at the load. Stay below 26 V and 3.2 A, the limits of the sensor with a 0.1 ohm shunt.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/09_smart_energy_monitor) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Smart Low-Voltage Energy Monitoring is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 23 | GPIO21 | I2C SDA · proposed | Bidirectional | I2C0 data line; open-drain, needs a pull-up to 3.3 V | 3.3 V logic; external pull-ups per module |
| 18 | GPIO22 | I2C SCL · proposed | Bidirectional | I2C0 clock line; open-drain, needs a pull-up to 3.3 V | 3.3 V logic; external pull-ups per module |
| 37 | GPIO26 | SIG · proposed | Output | HIGH connects the load; a 10 kOhm pull-down keeps it off during reset | 3.3 V logic |
| 12 or 31 | GND | INA219 current and voltage sensor GND | Power | Ground, shared with the measured circuit | Common ground required |
| 12 or 31 | GND | MOSFET switch module for the load GND | Power | Common ground of board and measured circuit | Common ground required |
| 13 or 14 | 3V3 | INA219 current and voltage sensor VCC | Power | Logic supply of the sensor | 3.3 V rail, approx. 0.5-1 W available |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
09_smart_energy_monitor/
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
| Register conversions for bus voltage and shunt voltage | Implemented; logic tested on a computer; not hardware-tested |
| Trapezoid and rectangle energy integration with gap handling | Implemented; logic tested on a computer; not hardware-tested |
| Overcurrent trip with latch | Implemented; logic tested on a computer; not hardware-tested |
| Sensor configuration and readout over I2C | Implemented; not hardware-tested |
| Load switch | Implemented; not hardware-tested |
| Web dashboard and JSON API served from LittleFS | Implemented; not hardware-tested |
| Calibration against a reference meter | Not implemented |

The board creates the Wi-Fi network `NanoKit-Energy` (password `nanokit-lab`, change it in `src/main.cpp`). Join it and open `http://192.168.4.1/`.

| Route | Effect |
|---|---|
| `GET /api/state` | Voltage, current, power, both energy values, sample counters, load, trip, limit |
| `POST /api/load` | `on=1` connects the load (refused while tripped), `on=0` disconnects it |
| `POST /api/limit` | `amps` between 0.05 and 3.0 |
| `POST /api/reset` | `what=trip` clears the trip and leaves the load off; `what=energy` clears the counters |

The Serial Monitor prints one data line every two seconds.

## Build, Upload and First Run

```bash
pio run
pio run --target upload
pio run --target buildfs
pio run --target uploadfs
pio device monitor -b 115200
```

The firmware and the web interface are two separate uploads: `upload` writes the program, `uploadfs` writes the files of `web_control/` to the LittleFS partition. Repeat `uploadfs` whenever a file in `web_control/` changes.

1. Upload the firmware and the web files with the measured circuit unpowered.
2. Open the page - without a source the voltage reads about zero and the reading is valid.
3. Connect a source of 5 V and a known resistor; compare voltage and current with a multimeter.
4. Set the limit below the current of a second, heavier load and connect it - the trip must open the switch.
5. Reset the trip from the page. The load stays off until you connect it again.

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_energy_logic.cpp -o test_energy_logic && ./test_energy_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/smart_energy_monitor-report.docx`](academic/smart_energy_monitor-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/smart_energy_monitor-presentation.pptx`](academic/smart_energy_monitor-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/09_smart_energy_monitor`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [Web Control and Web Control App](docs/Web_Control.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- Low-voltage DC only, 26 V or less. This project must never be connected to mains voltage.
- Always keep the fuse in the measured circuit; the firmware trip does not replace it.
- Power resistors and lamps get hot. Mount test loads on a non-flammable surface.
- Use a current-limited bench supply for the first tests.
