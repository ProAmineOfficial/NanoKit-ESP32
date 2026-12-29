# Industrial Motor Condition Monitoring

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles and its decision logic is tested on a computer. Nothing in this project has been run on real hardware yet, so every external part is marked *proposed* and there are no measured results.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

A monitor for a low-voltage bench motor samples the vibration of the motor housing with a three-axis accelerometer at one kilohertz, computes the RMS value, the crest factor and a frequency spectrum of each window, and compares the RMS with a baseline learned while the motor was healthy. A thermistor adds the housing temperature. A NanoKit Integrated ESP32 does the processing and serves a web dashboard. The result is advisory - the monitor reports Normal, Watch or Alarm and never switches the motor.

### Problem

Bearings, imbalance and loose mounts change the vibration of a motor long before it fails, but a single overall number hides which fault is growing. The project asks what a low-cost accelerometer and a small microcontroller can detect, how a baseline should be learned and compared, and how to avoid alarms from a single knock.

### Objectives

1. Sample three-axis acceleration at a fixed rate and remove gravity and offset.
2. Compute RMS, peak, crest factor and an amplitude spectrum per window on the microcontroller.
3. Learn a baseline and classify the current state with a sustained-ratio rule.
4. Present status, spectrum and trend on a dashboard served by the board.
5. Measure RMS repeatability, false alarm rate and detection latency with seeded faults.

### Scope of the Reference Implementation

Included: accelerometer setup and fixed-rate sampling, mean removal, RMS per axis and total, crest factor, Hann window and 256-point FFT, strongest frequency, baseline learning stored in flash, Watch and Alarm ratios with a three-window rule, thermistor conversion, JSON API, web dashboard. Not included: envelope analysis, order tracking, speed measurement, velocity units, automatic fault classification, switching the motor.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Processing and web server |
| MPU6050 accelerometer breakout | 1 | Vibration of the housing |
| NTC 10 kOhm probe (B about 3950) | 1 | Housing temperature |
| 10 kOhm resistor (1 percent) | 1 | Upper leg of the thermistor divider |
| LED and 220 ohm resistor | 1 each | Advisory indicator |
| Low-voltage DC motor on a rigid base, 24 V or less | 1 | Test object |
| Bench supply for the motor | 1 | Separate from the board |
| Seeded faults - small unbalance mass, loosened mount | 1 set | Experiments |

The board is powered from USB. The accelerometer and the thermistor divider take 3.3 V from Pin 13 or Pin 14. The motor has its own supply and no electrical connection to the board; only the sensor is mechanically fixed to the motor housing. Keep the sensor cable short, flexible and strain-relieved so the cable itself does not add vibration.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/08_industrial_condition_monitor) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Industrial Motor Condition Monitoring is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 23 | GPIO21 | I2C SDA · proposed | Bidirectional | I2C0 data line; open-drain, needs a pull-up to 3.3 V | 3.3 V logic; external pull-ups per module |
| 18 | GPIO22 | I2C SCL · proposed | Bidirectional | I2C0 clock line; open-drain, needs a pull-up to 3.3 V | 3.3 V logic; external pull-ups per module |
| 2 | GPIO34 | Divider middle · proposed | Input | ADC1_CH6 on an input-only pin; works while Wi-Fi is on | input-only pin; 3.3 V logic; ADC1_CH6 |
| 37 | GPIO26 | Anode via 220 ohm | Output | Blinks on Watch and stays on for Alarm | 3.3 V logic |
| 12 or 31 | GND | MPU6050 accelerometer GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | NTC 10 kOhm temperature probe Probe bottom | Power | The probe connects the middle point to ground | Common ground required |
| 12 or 31 | GND | Advisory LED + 220 ohm resistor Cathode | Power | Return path for the LED current | Common ground required |
| 13 or 14 | 3V3 | MPU6050 accelerometer VCC | Power | Sensor supply | 3.3 V rail, approx. 0.5-1 W available |
| 13 or 14 | 3V3 | NTC 10 kOhm temperature probe Resistor top | Power | 10 kOhm from 3.3 V to the middle point | 3.3 V rail, approx. 0.5-1 W available |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
08_industrial_condition_monitor/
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
| Mean removal, RMS, peak and crest factor | Implemented; logic tested on a computer; not hardware-tested |
| Hann window and radix-2 FFT with amplitude scaling | Implemented; logic tested on a computer; not hardware-tested |
| Baseline comparison with the three-window rule | Implemented; logic tested on a computer; not hardware-tested |
| Thermistor conversion with open and short detection | Implemented; logic tested on a computer; not hardware-tested |
| Fixed-rate sampling of the accelerometer over I2C | Implemented; not hardware-tested |
| Baseline storage in flash | Implemented; not hardware-tested |
| Web dashboard and JSON API served from LittleFS | Implemented; not hardware-tested |
| Fault classification from the spectrum | Not implemented |

The board creates the Wi-Fi network `NanoKit-Condition` (password `nanokit-lab`, change it in `src/main.cpp`). Join it and open `http://192.168.4.1/`.

| Route | Effect |
|---|---|
| `GET /api/state` | Status level, RMS per axis and total, crest factor, strongest frequency, temperature, baseline, 64 spectrum bins |
| `POST /api/baseline` | Learn a new baseline from the next eight windows |

The Serial Monitor prints one data line per second. The LED on Pin 37 / GPIO26 blinks on Watch and stays on for Alarm.

## Build, Upload and First Run

```bash
pio run
pio run --target upload
pio run --target buildfs
pio run --target uploadfs
pio device monitor -b 115200
```

The firmware and the web interface are two separate uploads: `upload` writes the program, `uploadfs` writes the files of `web_control/` to the LittleFS partition. Repeat `uploadfs` whenever a file in `web_control/` changes.

1. Upload the firmware and the web files, then open the page with the motor off - the RMS must be a few thousandths of a g.
2. Tap the housing; the RMS and the spectrum must react and fall back.
3. Run the motor in its normal state and choose Learn baseline; keep everything still for eight seconds.
4. Add a small unbalance mass and watch the RMS ratio and the status.
5. Compare the temperature with a thermometer on the housing.

## Tests

The decision logic in `include/` has no pin access, so it is compiled and checked on a computer:

```bash
g++ -std=c++17 -Wall -Wextra -Iinclude test/test_vibration_logic.cpp -o test_vibration_logic && ./test_vibration_logic
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/industrial_condition_monitor-report.docx`](academic/industrial_condition_monitor-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/industrial_condition_monitor-presentation.pptx`](academic/industrial_condition_monitor-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/08_industrial_condition_monitor`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [Web Control and Web Control App](docs/Web_Control.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- Use a low-voltage motor only (24 V or less) on a base that cannot tip. Guard the shaft and any unbalance mass - a mass that comes loose is a projectile.
- The monitor is advisory. It must not be the only protection of a machine or a person.
- Keep cables, hair and sleeves away from rotating parts.
- Motors get hot under load; let the housing cool before touching the probe.
