# Al-Bashir (البشير) - NanoKit AI Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench development.** The firmware compiles in a pre-check, its decisions are tested on a computer, the local gateway is tested on a computer, and Web Control is tested in a desktop browser against stand-ins. **Nothing here was run on the robot: the robot has not been built.** Every pin, address and current in this project is a proposal until a bench test confirms it.

Part of **Open Source Projects on PlatformIO & Circuit Studio**.

Al-Bashir is a small robot that stands on a shop counter. It has a fixed base and one moving head. When someone comes near it turns its head to them and greets once. A customer presses a button, or types on a page, and asks for a product; the answer comes from the shop's own list on the shop's computer: the name, the price, the shelf, available or not. The owner gets private notices when stock runs low. A motion sensor in the base lets the robot say that it leans or was turned, and report lasting vibration of its base to the owner, without ever naming a cause.

One NanoKit Integrated ESP32 runs the robot. The words of an answer are never produced by the robot and never by a model: they are sentences in [`resources/`](resources/) filled with facts from the list.

## Three ways to run it

| Way | What works | What it needs |
|---|---|---|
| **Robot alone** | Greeting, the face, the status LED, the base motion, Web Control with the demonstration and the device page | The robot |
| **Robot and the shop's computer** (the normal way) | All of the above, typed questions answered from the shop's list, the owner's stock pages and private notices | The [local gateway](gateway/README.md) on a computer in the shop. No key, no account, no internet |
| **With a voice service** (off by default) | A spoken question on the shop's computer becomes text, and the answer is read aloud | The owner's own OpenAI API key and his decision to pay for each use. **Written and not run**: see [Gateway setup](docs/Gateway_Setup.md) |

## Try it without any hardware

```bash
cd gateway
python -m al_bashir_gateway demo
```

Open `http://127.0.0.1:8765/` on the same computer. The demonstration uses four invented products, prints an owner password for this run only, and deletes everything when it is stopped. [The no-key demonstration](docs/Gateway_Setup.md#the-no-key-demonstration) walks through it.

## What is finished and what is not

| Feature | Status |
|---|---|
| State machine: one greeting per approach, talk button, typed question, every timeout, after hours | Implemented; tested on a computer; not hardware-tested |
| Presence from the ultrasonic sensor with a learned empty scene; a missing echo is unknown | Implemented; tested on a computer; not hardware-tested |
| Head limiter: angle, speed and acceleration limits | Implemented; tested on a computer; the servo output is switched off in the delivered build |
| Base motion from the MPU-6050: rest, knock, shaking, tilt, severe tilt, rotation, recovery | Implemented; tested on a computer with synthetic samples; not hardware-tested |
| Warm air that lasts and a silent sensor (DHT22) | Implemented; tested on a computer; not hardware-tested |
| Drivers for the display, the motion sensor, the climate sensor and the ultrasonic sensor | Implemented; compiled in a pre-check only; not hardware-tested |
| Web Control: demonstration, questions, device page, owner actions | Implemented; tested in desktop Chrome against stand-ins; not on the board, not on a phone |
| Owner pairing, sign-in and recovery on the robot | Implemented; not hardware-tested |
| Gateway: list, stock file import, notices, owner sign-in, dialogue without a key | Implemented; tested on a computer |
| Named cues from the gateway to the robot, private notices from the robot's reports | Implemented; tested against a stand-in; not with the robot |
| Sound: approved clips through the amplifier, a loudness number from the microphone | Implemented behind `AL_BASHIR_BENCH_AUDIO=1`; compiled in a pre-check only; not hardware-tested |
| Voice through the OpenAI API | Written; **not run** (no key, no paid use) |
| Sending the robot's own microphone sound to the gateway | Not implemented |
| Recorded speech of the robot's sentences | Not included: no recording exists |
| Counting people at the door, a doorway radar | Not implemented; weighed in [Optional sensors](docs/Optional_Sensors.md) |
| Printed head bracket | Editable source with proposed dimensions; not rendered, not printed |
| Housing of the base | Not designed |

## Hardware

Every part is **proposed**. The table is written by the generator from [`nanokit.yaml`](nanokit.yaml) and the board registry.

<!-- GENIUS:PIN_MAP:START -->
![Circuit view: how Al-Bashir Store Assistant Robot is wired to NanoKit Integrated ESP32](images/circuit-view.svg)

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

More: [Wiring](docs/Wiring.md) · [Power](docs/Power.md) · [Bill of materials](docs/Bill_of_Materials.md) · [Mechanical design](mechanical/README.md)

## Folders

```text
nanokit_al_bashir_store_assistant/
├── firmware/            PlatformIO project of the robot
│   ├── src, include     the program; the decisions are in five headers without pin access
│   ├── web_control/     Web Control and Web Control App (LittleFS)
│   └── test/            tests of the decisions on a computer
├── gateway/             the local service for the shop's computer (Python, standard library only) and its tests
├── resources/
│   ├── reviewed/        sentences and the demonstration list taken from the owner's reviewed demonstration
│   └── pending_review/  sentences written for this delivery that the owner has not read yet
├── mechanical/          editable source of the head bracket and the servo mount
├── docs/                wiring, power, safety, privacy, pairing, gateway, bring-up, implementation
├── images/              circuit view and diagrams, written by the generator
├── nanokit.yaml         hardware manifest
└── nanokit.trace.yaml   Guided Debug and Live Trace of Circuit Studio
```

## Build and upload

```bash
pio run -d firmware
pio run -d firmware -t buildfs
pio run -d firmware -t upload        # the program
pio run -d firmware -t uploadfs      # the Web Control files
pio device monitor -b 115200
```

The delivered build keeps motion and sound switched off. Follow [Bring-up](docs/Bring_Up.md) in its order before changing a switch, and read [Pairing and recovery](docs/Pairing_and_Recovery.md) before the first start.

## Safety and privacy in one place

- The robot runs from 5 V only. Never connect 9 V or 12 V to the 5 V input. The servo and the amplifier are fed from the supply, not from a board Pin. [Power](docs/Power.md)
- The head turns slowly and inside conservative limits, never while the base leans, and never to find its end stops. [Safety](docs/Safety.md)
- There is no always-on microphone, no recognition of persons, no recording. The microphone may run only while the talk button is held and the mute switch is off. [Privacy](docs/Privacy.md)
- A customer is never told a quantity. The owner's notices are shown to the signed-in owner only.
- The robot describes what it measures: a distance, a lean, a vibration, an air temperature. It never says who someone is, why the base moved, that there is a fire or an earthquake, or that anyone should leave.
- No key is in the firmware, in Web Control or in this repository. The shop's list, notices and password hash live in a folder on the shop's computer, outside the repository.

## Tests

```bash
python -m pytest tools/tests/test_al_bashir.py -q      # from the repository root: runs the two suites below and the cross-checks
cd gateway && python -m pytest tests -q                # the gateway
cd firmware/test && g++ -std=c++17 -Wall -Wextra -Werror -I ../include test_logic.cpp -o test_logic && ./test_logic
```

## Questions that only the bench and the owner can answer

1. Which exact servo, display module, speaker and 5 V supply will be used? Their data sheets decide the power budget and the bracket.
2. Does the display answer at 0x3C and the motion sensor at 0x68 on the owner's modules? Run the I2C Scanner example.
3. What is the free travel of the head in the finished housing, and where is its centre?
4. Which sentences in [`resources/pending_review/`](resources/pending_review/phrases.json) does the owner want changed? Algerian Darija above all needs his ear.
5. Should the robot speak with recorded clips of a person, or stay with the face, the LED and the page?

## Documents

[Implementation guide](docs/Implementation_Guide.md) · [Bring-up and first tests](docs/Bring_Up.md) · [Wiring](docs/Wiring.md) · [Power](docs/Power.md) · [Bill of materials](docs/Bill_of_Materials.md) · [Safety](docs/Safety.md) · [Privacy](docs/Privacy.md) · [Pairing and recovery](docs/Pairing_and_Recovery.md) · [Gateway setup](docs/Gateway_Setup.md) · [Local vibration monitoring](docs/Local_Vibration_Monitoring.md) · [Optional sensors](docs/Optional_Sensors.md) · [Demonstration script in Arabic](docs/Demo_Script_AR.md)

The academic edition for universities and institutes is in [`graduation_projects_for_universities_and_institutes/nanokit_al_bashir_store_assistant`](../../graduation_projects_for_universities_and_institutes/nanokit_al_bashir_store_assistant/README.md). It builds this firmware without copying it.

Licensed under GNU AGPL-3.0-only with the additional terms of the repository `NOTICE`.
