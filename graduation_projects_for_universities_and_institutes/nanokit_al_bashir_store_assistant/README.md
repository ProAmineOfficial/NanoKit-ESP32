# Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles in a pre-check, and its decisions and the gateway are tested on a computer. Nothing in this project has been built or run on real hardware, so every part is marked *proposed* and there are no measured results. The experiments and their result columns are the student's to fill in.

Part of **Graduation Projects for Universities and Institutes**, built with **PlatformIO & Circuit Studio**. It is a reference implementation to study, rebuild and extend, not a finished thesis: the measurements, the analysis and the original contribution are the student's.

## Project Brief

Al-Bashir is a small robot for the counter of a shop, built on one NanoKit Integrated ESP32. It has a fixed base and one moving head that carries a face display, a status light and an ultrasonic sensor on a single servo. When someone comes near, the robot turns to them and greets once. A customer asks for a product by a button or by typing; the answer is put together on the shop's own computer from the shop's own list, as a reviewed sentence with the price and the shelf, and never with a quantity. A motion sensor in the base lets the robot say that it leans or is being turned and report lasting vibration to the owner without naming a cause. The firmware keeps every decision in code that touches no pin and is tested on a computer. The reference implementation is a bench platform: it has not been built or run on hardware, and every pin and current is a proposal.

### Problem

A shop robot is watched by the people it serves, and it stands in a place where it sees, hears and knows more than a customer expects. Two questions follow. First, how much can a robot with one distance sensor and one inertial sensor reliably do for a customer and a shopkeeper, and where does that reliability end? Second, how is such a robot built so that the shop's data and the customers' privacy stay on the premises, and so that it never claims to know more than its sensors measure: who stands in front of it, why its base shook, whether the warm air means danger? This project treats both as engineering questions with testable answers.

### Objectives

1. Detect a person in front of a moving head with one ultrasonic sensor and a learned empty scene, and greet once per approach.
2. Move the head inside limits of travel, speed and acceleration, and hold it still when the base leans.
3. Classify the motion of the base from an inertial sensor into rest, knock, shaking, tilt, rotation and recovery, and separate the robot's own noise from outside motion.
4. Keep every decision in code without pin access, and verify it on a computer before any hardware exists.
5. Answer product questions from a local list with reviewed sentences, so that no model can invent a price and no customer is told a quantity.
6. Give the owner private notices about stock and about the robot's own reports, and nothing to the public that names a cause, a person or an emergency.
7. Measure on the bench how well the thresholds chosen on paper hold on a real counter, and state the limits.

### Scope of the Reference Implementation

Included in the reference implementation: the firmware with its state machine, presence detection, head limiter, base motion classifier, climate monitor and small drivers; Web Control with a presentation mode, a question page and a device page; the local gateway with the list, the stock file import, notices, the owner's sign-in and the dialogue; a computer test of the decisions and a computer experiment with synthetic traces. Not included: any bench result, a tuned threshold, a printed bracket, a housing, recorded speech, sending the robot's own microphone sound anywhere, counting people at a door, and a voice service that was run. These are the work of the graduation project that builds on this edition.

## Hardware

| Part | Qty | Role |
|---|---|---|
| NanoKit Integrated ESP32 | 1 | Controller of the robot |
| USB data cable | 1 | Power for the first tests, upload and Serial Monitor |
| SG90-class micro servo | 1 | Turns the head; proposed |
| SSD1306 OLED module 128 x 64, I2C | 1 | The face; proposed |
| HC-SR04 ultrasonic sensor with a 1 kOhm / 2 kOhm divider | 1 | Distance in front of the head; proposed |
| RGB LED, common cathode, with three 330 Ohm resistors | 1 | Status light; proposed |
| MPU-6050 module | 1 | Motion of the base; proposed |
| DHT22 with a 10 kOhm pull-up | 1 | Air near the robot; proposed |
| INMP441 microphone and MAX98357A amplifier with a small speaker | 1 | Sound; proposed, switched off in the delivered build |
| Push button and slide switch, each with a 10 kOhm pull-up | 1 | Talk button and microphone mute |
| Regulated 5 V supply with a fuse, capacitor at the servo | 1 | Selection pending: sized from measured current |
| Printed head bracket and servo mount | 1 | Editable source in the open-source project; proposed dimensions |
| Computer in the shop | 1 | Runs the local gateway |
| Multimeter, and a logic analyser or oscilloscope | 1 | Divider voltage, supply dips, servo pulse |
| Tape measure, protractor, room thermometer | 1 | References for the experiments |

For the first tests the board is powered from USB and neither the servo nor the amplifier is connected: the delivered firmware sends no servo pulse and plays no sound. The complete robot runs from a regulated 5 V supply on Pin 11 or Pin 32 with ground on Pin 12 or Pin 31. The servo and the amplifier take their current from that supply with their own wires, never from a board Pin, and all grounds meet at one point. Never connect 9 V or 12 V to the 5 V input. The supply is selected from measured current; the open-source project gives planning values only.

Every pin below is validated against the NanoKit board registry by the Genius generator. Open the project in [Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/#graduation_projects_for_universities_and_institutes/nanokit_al_bashir_store_assistant) to follow each wire.

## NanoKit Pin Mapping

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Al-Bashir Store Assistant Robot - Academic Edition is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](images/circuit-view.svg).*

| NanoKit Pin | GPIO | Component Pin | Direction | Reason | Electrical Notes |
|---:|---|---|---|---|---|
| 23 | GPIO21 | I2C SDA · proposed | Bidirectional | I2C0 data; shared by the face display in the head and the IMU in the base | 3.3 V logic; external pull-ups per module |
| 18 | GPIO22 | I2C SCL · proposed | Bidirectional | I2C0 clock; the cable to the head must stay short and flexible | 3.3 V logic; external pull-ups per module |
| 38 | GPIO18 | I2S BCLK · proposed | Output | Bit clock, shared by the microphone and the amplifier | 3.3 V logic |
| 16 | GPIO19 | I2S WS · proposed | Output | Word select, shared by the microphone and the amplifier | 3.3 V logic |
| 37 | GPIO26 | Signal · proposed | Output | 50 Hz pulse; 1.5 ms is the centre | 3.3 V logic; PWM / LEDC |
| 3 | GPIO25 | Red · proposed | Output | Red part through its resistor | 3.3 V logic; PWM / LEDC |
| 20 | GPIO33 | Green · proposed | Output | Green part through its resistor | 3.3 V logic; PWM / LEDC |
| 7 | GPIO32 | Blue · proposed | Output | Blue part through its resistor | 3.3 V logic; PWM / LEDC |
| 10 | GPIO4 | TRIG · proposed | Output | A 10 microsecond pulse starts one measurement | 3.3 V logic |
| 2 | GPIO34 | ECHO · proposed | Input | 5 V echo pulse reduced by a 1 kOhm / 2 kOhm divider | input-only pin; 5V signal: level shift divider |
| 19 | GPIO27 | DATA · proposed | Bidirectional | One-wire data with a 10 kOhm pull-up to 3.3 V | 3.3 V logic |
| 6 | GPIO35 | SD · proposed | Input | Serial data from the microphone | input-only pin; 3.3 V logic |
| 24 | GPIO23 | DIN · proposed | Output | Serial data to the amplifier | 3.3 V logic |
| 5 | GPIO36 | Leg 1 · proposed | Input | 10 kOhm to 3.3 V keeps it HIGH; pressing reads LOW | input-only pin; 3.3 V logic |
| 4 | GPIO39 | Middle leg · proposed | Input | 10 kOhm to 3.3 V keeps it HIGH; the muted position reads LOW | input-only pin; 3.3 V logic |
| 17 | GPIO2 | LED · proposed | Output | The LED soldered on the board | 3.3 V logic |
| 12 or 31 | GND | SG90-class pan servo (head) GND | Power | Servo ground joins the common ground at the supply | Common ground required |
| 12 or 31 | GND | RGB status LED + resistors (head) Cathode | Power | Common cathode to ground | Common ground required |
| 12 or 31 | GND | HC-SR04 + ECHO divider (head) GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | DHT22 climate + pull-up (base) GND | Power | Sensor ground | Common ground required |
| 12 or 31 | GND | INMP441 I2S microphone (base) L/R | Power | Selects the left channel | Common ground required |
| 12 or 31 | GND | MAX98357A amp + speaker (base) GND | Power | Amplifier ground | Common ground required |
| 12 or 31 | GND | Talk button + pull-up (base) Leg 2 | Power | Other side of the button | Common ground required |
| 12 or 31 | GND | Mic mute switch + pull-up (base) Outer leg | Power | The muted position connects the Pin to ground | Common ground required |
| 12 or 31 | GND | Regulated 5 V supply (external) GND | Power | Common ground of the board and of every part | Common ground required |
| 13 or 14 | 3V3 | DHT22 climate + pull-up (base) VCC | Power | Sensor supply | 3.3 V rail, approx. 0.5-1 W available |
| 11 or 32 | 5V | HC-SR04 + ECHO divider (head) VCC | Power | Sensor supply | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
| 11 or 32 | 5V | MAX98357A amp + speaker (base) Vin | Power | Amplifier supply | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
| 11 or 32 | 5V | Regulated 5 V supply (external) 5V out | Power | Into NanoKit +5V_IN/OUT | 5 V rail; never feed 5 V signals into a GPIO without level shifting |
<!-- GENIUS:PIN_MAP:END -->

## Firmware

```text
nanokit_al_bashir_store_assistant/
├── firmware/platformio.ini      build entry of the robot's firmware; the sources are not copied
├── test/experiment_traces.cpp   computer experiment: synthetic inertial and range traces through the real decision code
├── docs/                        wiring, implementation, Web Control, the blank results sheet
├── academic/                    design sheet, editable thesis (Word) and presentation (PowerPoint)
├── images/                      circuit view and diagrams, generated by Genius
└── nanokit.yaml                 manifest; hardware_from the open-source Al-Bashir

Source code, built by the entry above and kept in one place:
../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/
├── firmware/src, firmware/include     the robot: drivers and five decision headers without pin access
├── firmware/web_control/              Web Control and Web Control App, with the presentation mode
├── firmware/test/                     computer test of the decisions
├── gateway/                           the local service of the shop's computer and its tests
├── resources/                         the reviewed sentences and the demonstration list
└── mechanical/                        editable source of the head bracket
```

| Feature | Status |
|---|---|
| State machine: one greeting per approach, talk button, typed question, every timeout | Implemented; logic tested on a computer; not hardware-tested |
| Presence against a learned empty scene; a missing echo is unknown | Implemented; logic tested on a computer; not hardware-tested |
| Head limiter: travel, speed and acceleration limits | Implemented; logic tested on a computer; not hardware-tested |
| Base motion classes and separation of the robot's own noise | Implemented; logic tested on a computer; not hardware-tested |
| Warm air that lasts; a silent sensor is a fault | Implemented; logic tested on a computer; not hardware-tested |
| Drivers for display, motion sensor, climate sensor and ultrasonic sensor | Implemented; not hardware-tested |
| Web Control with presentation mode, question page and device page | Implemented; not hardware-tested |
| Local gateway: list, stock file import, notices, owner sign-in, dialogue | Implemented; logic tested on a computer; not hardware-tested |
| Cues from the gateway to the robot; private notices from the robot's reports | Implemented; not hardware-tested |
| Sound output of approved clips, loudness number of the microphone | Implemented; not hardware-tested |
| Voice through a cloud provider | Not implemented |
| Sending the robot's microphone sound to the gateway | Not implemented |
| Counting people at a door | Not implemented |

The robot opens the Wi-Fi network `Al-Bashir-` followed by four characters. Its password and the owner's pairing code are printed once on the Serial Monitor at the first start. Join the network and open `http://192.168.4.1/`.

| Section of Web Control | What it is |
|---|---|
| اكتشف البشير, المتجر, الحركة, المخزون, التغذية | Presentation mode: a written dialogue, a shop with four invented products, a simulated base, an owner's demonstration and the power paths. It needs no robot, keeps nothing and sends nothing. The header shows "عرض تجريبي" while it is open; the last scene leads back with "العودة للمتجر" |
| اسأل البشير | A typed question. Served by the shop's gateway it is answered from the shop's list; served by the robot alone it is answered from the reviewed sentences and the demonstration |
| الجهاز | What the board reports, with the age of each reading, a picture of the base as the motion sensor sees it, and the owner's named actions |

| Request to the robot | Purpose |
|---|---|
| `GET /api/state` | Its report as JSON. A range without an echo is `known: false`, never 0 |
| `POST /api/owner/login`, `POST /api/owner/action` | The owner's sign-in with the pairing code, and one named action |
| `POST /api/cue` | One of four words from the gateway: `alive`, `thinking`, `reply`, `done` |

The presentation's "بيانات المناقشة" button puts the institution, the students, the supervisor and the team's own contribution under the page for the length of the visit.

## Build, Upload and First Run

```bash
# Run from this project folder.
pio run -d firmware
pio run -d firmware --target upload      # the program
pio run -d firmware --target buildfs
pio run -d firmware --target uploadfs    # the Web Control files; again after every change in web_control/
pio device monitor -b 115200
```

The `platformio.ini` of this edition contains no code. It tells PlatformIO to compile the sources of the open-source project, so there is one firmware to maintain and the thesis always describes the code that is built. Keep the repository layout: the paths are relative. The delivered build keeps motion and sound switched off (`AL_BASHIR_BENCH_MOTION=0`, `AL_BASHIR_BENCH_AUDIO=0`).

1. Connect nothing but the USB cable. Upload the firmware and the Web Control files; they are two uploads.
2. Open the Serial Monitor at 115200 baud before the first start and write down the three `[OWNER]` lines. They are shown once.
3. Join the robot's Wi-Fi, open `http://192.168.4.1/` and walk through the presentation mode.
4. {'Open "الجهاز". With no part connected the range is unknown, the air sensor reports no reading and the motion sensor is unavailable. That is the correct state': 'nothing is invented.'}
5. Follow the bring-up plan of the open-source project part by part. Connect the servo only after the supply was measured.

## Tests

The five decision headers of the firmware touch no pin, so they are compiled unchanged on a computer. The first command runs their test; the second runs this edition's experiment, which sends synthetic inertial and range traces through the same code and prints what the firmware decided and after how long; the third tests the gateway. Every number these programs print is the answer of the code to an invented signal, not a measurement:

```bash
R=../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant
g++ -std=c++17 -Wall -Wextra -Werror -I$R/firmware/include $R/firmware/test/test_logic.cpp -o test_logic && ./test_logic
g++ -std=c++17 -Wall -Wextra -Werror -I$R/firmware/include test/experiment_traces.cpp -o experiment_traces && ./experiment_traces
(cd $R/gateway && python -m pytest tests -q)
```

The bench experiments, their metrics and acceptance limits are in the [Implementation Guide](docs/Implementation_Guide.md#experimental-method). Their result columns are empty on purpose: record your own measurements, never invented ones.

## Academic Package

| File | Purpose |
|---|---|
| [`academic/project.yaml`](academic/project.yaml) | Design sheet: abstract, objectives, theory, experiments. Edit it first. |
| [`academic/nanokit_al_bashir_store_assistant-report.docx`](academic/nanokit_al_bashir_store_assistant-report.docx) | Editable report with cover fields for the institution, the students and the supervisors |
| [`academic/nanokit_al_bashir_store_assistant-presentation.pptx`](academic/nanokit_al_bashir_store_assistant-presentation.pptx) | Editable defence presentation |
| `academic/student.yaml` (yours, optional) | Institution, names and your own contribution, written once for both files. Start from [`student.example.yaml`](../templates/student.example.yaml) |
| [`academic/figures/circuit-view.jpg`](academic/figures/circuit-view.jpg) | Picture of the circuit view used in both files |

Regenerate both files after editing the design sheet: `python tools/academic_package.py graduation_projects_for_universities_and_institutes/nanokit_al_bashir_store_assistant`. Read the [academic documentation standard](../PROJECT_STANDARD.md#academic-documentation-standard) before submitting anything.

## Reference Implementation and Attribution

This edition is an academic presentation of **Al-Bashir**, an open-source project of this repository ([`open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant`](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/README.md)), created and developed by Amine Saoud ibn al-Bashir (Pro_Amine LLC) and licensed under GNU AGPL-3.0-only with the additional terms of the repository `NOTICE`. The firmware, Web Control, the gateway and the hardware definition are used from that project unchanged; this folder adds the thesis material, the experiments, a blank results sheet and a computer experiment. In your own report keep this attribution, and describe separately what you designed, built, measured and changed yourself.

## Documentation

- [Wiring Guide](docs/Wiring.md)
- [Implementation Guide](docs/Implementation_Guide.md)
- [Web Control and Web Control App](docs/Web_Control.md)
- [Blank results sheet for the experiments](docs/Results_Sheet.md)
- [Bring-up and first physical tests](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Bring_Up.md)
- [Implementation of the reference robot](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Implementation_Guide.md)
- [Power configurations and planning values](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Power.md)
- [Local vibration monitoring: what one sensor can know](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Local_Vibration_Monitoring.md)
- [Privacy](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Privacy.md)
- [Safety](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Safety.md)
- [Gateway setup and the no-key demonstration](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Gateway_Setup.md)
- [Demonstration script in Arabic](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Demo_Script_AR.md)
- [Bill of materials: verified, proposed, blocked](../../open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Bill_of_Materials.md)
- [System diagram](images/system-diagram.md) and [connection diagram](images/connection-diagram.md), generated by Genius

## Safety Notes

- The robot runs from regulated 5 V only. Never connect 9 V or 12 V to the 5 V input.
- Disconnect the supply and the USB cable before every change of wiring.
- Keep motion switched off in the firmware until the supply was measured with the real servo, and fit the head only after the servo was centred.
- The head moves slowly and inside 45 degrees each side. Leave no gap between head and base that closes on a finger, and do not widen the limits before the free travel was measured.
- The robot is not a fire detector, an earthquake sensor or an alarm. Do not present it as one in a report or a demonstration.
- Tell people that a microphone is present, show them the mute switch, and record nothing of them for an experiment without their consent and the approval your institution requires.
- Use invented products for every demonstration and every published figure. A real shop's list, notices and passwords do not belong in a thesis or in a repository.
