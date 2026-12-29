# Smart Greenhouse and Irrigation System

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

A controller for a small greenhouse or plant bed measures air temperature, air humidity and soil moisture, and switches a low-voltage water pump. Watering follows a hysteresis rule with a longest run time and a shortest rest time, and is blocked when the tank is empty or the soil probe gives an implausible reading. A NanoKit Integrated ESP32 runs the control and serves a web dashboard from its own Wi-Fi network.

### Problem

Watering by a fixed timer ignores what the soil needs, and a simple threshold switch can flood a bed when a sensor fails or run a pump dry. The project asks how to water from measurements while every failure of a sensor, the tank or the connection leaves the pump off.

### Objectives

1. Measure soil moisture with a calibrated capacitive probe and air climate with a digital sensor.
2. Control the pump with hysteresis, a longest run and a shortest rest.
3. Block the pump on an empty tank and on an implausible probe reading.
4. Serve a responsive dashboard from the board without any external server.
5. Measure water use, moisture stability and false activations, and compare control rules.

### Scope of the Reference Implementation

Included: SHT31 readout with checksum, two-point probe calibration stored in flash, plausibility check, hysteresis controller with interlocks, automatic and manual mode, JSON API, web dashboard with chart and settings. Not included: ventilation, heating, light control, several beds, logging to a card or a cloud service, user accounts.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Controller and web server |
| SHT31 temperature and humidity breakout | 1 | Air climate |
| Capacitive soil moisture probe (analog output) | 1 | Soil moisture |
| Float switch | 1 | Water level in the tank |
| Logic-level MOSFET switch module | 1 | Switches the pump |
| Diode across the pump (if the module has none) | 1 | Flyback protection |
| Water pump, 5 to 12 V | 1 | Irrigation |
| Pump supply with fuse | 1 | Power for the pump |
| 10 kOhm resistor | 1 | Pull-down on the MOSFET input |
| Tank, tube and drippers | 1 | Hydraulics |

The board is powered from USB or from a 5 V supply on Pin 11 or Pin 32. The sensors take 3.3 V from Pin 13 or Pin 14. The pump has its own fused supply and is switched on its low side by the MOSFET module; only the module's signal input and ground go to the board. Keep the pump supply ground and the board ground joined at the module.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/07_smart_greenhouse) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Smart Greenhouse and Irrigation System is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 23 | GPIO21 | I2C SDA · proposed | Bidirectional | I2C0 data line; open-drain, needs a pull-up to 3.3 V | 3.3 V logic; external pull-ups per module |
| 18 | GPIO22 | I2C SCL · proposed | Bidirectional | I2C0 clock line; open-drain, needs a pull-up to 3.3 V | 3.3 V logic; external pull-ups per module |
| 2 | GPIO34 | AOUT · proposed | Input | ADC1_CH6 on an input-only pin; works while Wi-Fi is on | input-only pin; 3.3 V logic; ADC1_CH6 |
| 7 | GPIO32 | Contact 1 · proposed | Input | Internal pull-up; LOW = water present | 3.3 V logic |
| 37 | GPIO26 | SIG · proposed | Output | HIGH runs the pump; a 10 kOhm pull-down keeps it off during reset | 3.3 V logic |
| 12 or 31 | GND | SHT31 temperature-humidity sensor GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | Capacitive soil moisture sensor GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | Tank float switch Contact 2 | Power | Return of the switch | Common ground required |
| 12 or 31 | GND | MOSFET switch module for the pump GND | Power | Common ground of board and pump supply | Common ground required |
| 13 or 14 | 3V3 | SHT31 temperature-humidity sensor VIN | Power | Sensor supply | 3.3 V rail, approx. 0.5-1 W available |
| 13 or 14 | 3V3 | Capacitive soil moisture sensor VCC | Power | Sensor supply | 3.3 V rail, approx. 0.5-1 W available |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
07_smart_greenhouse/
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
| SHT31 conversion and checksum | Implemented; logic tested on a computer; not hardware-tested |
| Probe calibration and plausibility check | Implemented; logic tested on a computer; not hardware-tested |
| Hysteresis controller with longest run, shortest rest and interlocks | Implemented; logic tested on a computer; not hardware-tested |
| Sensor readout over I2C and ADC | Implemented; not hardware-tested |
| Pump switching and float switch | Implemented; not hardware-tested |
| Web dashboard and JSON API served from LittleFS | Implemented; not hardware-tested |
| Settings and calibration stored in flash | Implemented; not hardware-tested |
| Climate control and data logging | Not implemented |

The board creates the Wi-Fi network `NanoKit-Greenhouse` (password `nanokit-lab`, change it in `src/main.cpp`). Join it and open `http://192.168.4.1/`.

| Route | Effect |
|---|---|
| `GET /api/state` | All readings, pump, mode, block reason, settings |
| `POST /api/mode` | `mode=auto` or `mode=manual`; never starts the pump |
| `POST /api/pump` | `on=1` waters once in manual mode, `on=0` stops |
| `POST /api/settings` | `start`, `stop` in percent, `run`, `rest` in seconds; refused when out of range |
| `POST /api/calibrate` | `point=dry` or `point=wet` stores the current probe reading |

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

1. Upload the firmware and the web files with the pump supply switched off.
2. Join the board's network and open the page; the three readings must appear within a few seconds.
3. Calibrate the probe - save the dry point in air, then the wet point in a glass of water.
4. Lift the float switch by hand and watch the tank state change; with the tank reported empty the pump must refuse to start.
5. Switch on the pump supply with the tube in the tank, choose manual mode and water once.

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_irrigation_logic.cpp -o test_irrigation_logic && ./test_irrigation_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/smart_greenhouse-report.docx`](academic/smart_greenhouse-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/smart_greenhouse-presentation.pptx`](academic/smart_greenhouse-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/07_smart_greenhouse`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [Web Control and Web Control App](docs/Web_Control.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- Use a low-voltage pump only (12 V or less). Nothing in this project may be connected to mains voltage.
- Water and electronics - mount the board in a splash-proof box outside the wet area.
- Fuse the pump supply and size the fuse for the pump, not for the supply.
- Test every interlock by hand before leaving the system unattended, and place the bed where an overflow does no damage.
