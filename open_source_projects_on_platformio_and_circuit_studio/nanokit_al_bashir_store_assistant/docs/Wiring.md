# Wiring - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Every connection on this page is proposed.** The pins were chosen from the board registry and the usual data of each part. Nothing was wired or measured yet. Change this page and `nanokit.yaml` together when a bench test corrects something.

The NanoKit Integrated ESP32 works with 3.3 V signals and is not 5 V tolerant.

## Connection table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Al-Bashir Store Assistant Robot is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 23 | GPIO21 | 0x30 | I2C bus i2c0 | SDA | Bidirectional | Proposed | I2C0 data; shared by the face display in the head and the IMU in the base |
| 18 | GPIO22 | 0x31 | I2C bus i2c0 | SCL | Bidirectional | Proposed | I2C0 clock; the cable to the head must stay short and flexible |
| 38 | GPIO18 | 0x16 | I2S bus i2s0 | BCLK | Output | Proposed | Bit clock, shared by the microphone and the amplifier |
| 16 | GPIO19 | 0x15 | I2S bus i2s0 | WS | Output | Proposed | Word select, shared by the microphone and the amplifier |
| 37 | GPIO26 | 0x8A | SG90-class pan servo (head) | Signal | Output | Proposed | 50 Hz pulse; 1.5 ms is the centre |
| 3 | GPIO25 | 0x71 | RGB status LED + resistors (head) | Red | Output | Proposed | Red part through its resistor |
| 20 | GPIO33 | 0x83 | RGB status LED + resistors (head) | Green | Output | Proposed | Green part through its resistor |
| 7 | GPIO32 | 0x54 | RGB status LED + resistors (head) | Blue | Output | Proposed | Blue part through its resistor |
| 10 | GPIO4 | 0x81 | HC-SR04 + ECHO divider (head) | TRIG | Output | Proposed | A 10 microsecond pulse starts one measurement |
| 2 | GPIO34 | 0x56 | HC-SR04 + ECHO divider (head) | ECHO | Input | Proposed | 5 V echo pulse reduced by a 1 kOhm / 2 kOhm divider |
| 19 | GPIO27 | 0x82 | DHT22 climate + pull-up (base) | DATA | Bidirectional | Proposed | One-wire data with a 10 kOhm pull-up to 3.3 V |
| 6 | GPIO35 | 0x80 | INMP441 I2S microphone (base) | SD | Input | Proposed | Serial data from the microphone |
| 24 | GPIO23 | 0x14 | MAX98357A amp + speaker (base) | DIN | Output | Proposed | Serial data to the amplifier |
| 5 | GPIO36 | 0x50 | Talk button + pull-up (base) | Leg 1 | Input | Proposed | 10 kOhm to 3.3 V keeps it HIGH; pressing reads LOW |
| 4 | GPIO39 | 0x53 | Mic mute switch + pull-up (base) | Middle leg | Input | Proposed | 10 kOhm to 3.3 V keeps it HIGH; the muted position reads LOW |
| 17 | GPIO2 | 0xC0 | Onboard LED | LED | Output | Proposed | The LED soldered on the board |
| 12 or 31 | GND | 0xD0 | SG90-class pan servo (head) | GND | Power | Proposed | Servo ground joins the common ground at the supply |
| 12 or 31 | GND | 0xD0 | RGB status LED + resistors (head) | Cathode | Power | Proposed | Common cathode to ground |
| 12 or 31 | GND | 0xD0 | HC-SR04 + ECHO divider (head) | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | DHT22 climate + pull-up (base) | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | INMP441 I2S microphone (base) | L/R | Power | Proposed | Selects the left channel |
| 12 or 31 | GND | 0xD0 | MAX98357A amp + speaker (base) | GND | Power | Proposed | Amplifier ground |
| 12 or 31 | GND | 0xD0 | Talk button + pull-up (base) | Leg 2 | Power | Proposed | Other side of the button |
| 12 or 31 | GND | 0xD0 | Mic mute switch + pull-up (base) | Outer leg | Power | Proposed | The muted position connects the Pin to ground |
| 12 or 31 | GND | 0xD0 | Regulated 5 V supply (external) | GND | Power | Proposed | Common ground of the board and of every part |
| 13 or 14 | 3V3 | - | DHT22 climate + pull-up (base) | VCC | Power | Proposed | Sensor supply |
| 11 or 32 | 5V | - | HC-SR04 + ECHO divider (head) | VCC | Power | Proposed | Sensor supply |
| 11 or 32 | 5V | - | MAX98357A amp + speaker (base) | Vin | Power | Proposed | Amplifier supply |
| 11 or 32 | 5V | - | Regulated 5 V supply (external) | 5V out | Power | Proposed | Into NanoKit +5V_IN/OUT |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Why these Pins

| Signal | Pin | Reason |
|---|---|---|
| I2C data and clock | Pin 23 / GPIO21, Pin 18 / GPIO22 | The I2C Pins of the board; the display in the head and the motion sensor in the base share them |
| Servo pulse | Pin 37 / GPIO26 | A plain output with no role at start-up, so the servo sees no stray pulse during reset |
| Ultrasonic TRIG | Pin 10 / GPIO4 | A plain output |
| Ultrasonic ECHO | Pin 2 / GPIO34 | Input only, which suits a signal the board must never drive |
| Status LED red, green, blue | Pin 3 / GPIO25, Pin 20 / GPIO33, Pin 7 / GPIO32 | Three PWM outputs side by side |
| Climate sensor data | Pin 19 / GPIO27 | A plain bidirectional Pin |
| Talk button, mute switch | Pin 5 / GPIO36, Pin 4 / GPIO39 | Input only: enough for a contact, and they free the other Pins. They have no internal pull-up, so each needs its own 10 kOhm resistor to 3.3 V |
| I2S bit clock, word select | Pin 38 / GPIO18, Pin 16 / GPIO19 | Shared by the microphone and the amplifier |
| I2S data to the amplifier, from the microphone | Pin 24 / GPIO23, Pin 6 / GPIO35 | Output, and an input-only Pin for the incoming data |

Left free on purpose: Pin 39 / GPIO17 and Pin 40 / GPIO16 (the second serial port, for an optional doorway radar), Pin 25 / GPIO1 and Pin 26 / GPIO3 (USB serial), the six flash Pins, the four JTAG Pins (Pin 33 / GPIO12, Pin 8 / GPIO13, Pin 15 / GPIO14, Pin 9 / GPIO15; GPIO12 and GPIO15 also matter at start-up) and the two other start-up Pins (Pin 34 / GPIO0, Pin 36 / GPIO5). Pin 17 / GPIO2 drives only the LED that is soldered on the board.

## Electrical notes

- **ECHO needs a divider.** The HC-SR04 runs from 5 V and answers with 5 V. Put 1 kOhm between ECHO and Pin 2 / GPIO34 and 2 kOhm from Pin 2 / GPIO34 to ground: the Pin then sees about 3.3 V. Without the divider the board can be damaged.
- **The servo and the amplifier are fed from the supply, not from the board.** Their positive wires go to the regulated 5 V source with their own wires. Only the signal wire and the common ground reach the board. See [Power](Power.md).
- **One ground.** The ground of the supply, of the board (Pin 12 or Pin 31), of the servo, of the amplifier and of every sensor meet at one point near the supply.
- **Status LED.** A common-cathode LED with one 330 Ohm resistor in each colour line. A common-anode LED would need the firmware inverted: it is not supported as written.
- **I2C to the head.** The display sits on the moving head, so its four wires flex with every turn. Keep them short, give them a slack loop at the axis and fix them at both ends. Most display and sensor modules carry their own pull-up resistors. Two modules with 4.7 kOhm each give about 2.4 kOhm together, which is fine; at 3.3 V the bus should not see less than about 1 kOhm.
- **Pull-ups.** 10 kOhm from the DHT22 data line to 3.3 V, from the talk button Pin to 3.3 V and from the mute switch Pin to 3.3 V.
- **The mute switch.** As drawn, the firmware reads the switch and obeys it. For a mute that holds even if the firmware fails, use a two-pole switch and let the second pole open the 3.3 V wire of the microphone. [Privacy](Privacy.md) explains the difference.
- **The motion sensor belongs to the base.** Screw the MPU-6050 flat to the rigid base, away from the speaker, with its axes noted. On the head it would measure the head's own turning.

## Wiring order

Do every step with the supply and the USB cable disconnected.

1. Ground first: join the ground of the supply to Pin 12 or Pin 31 and to the ground rail of the breadboard.
2. The motion sensor: 3.3 V from Pin 13 or Pin 14, ground, SDA to Pin 23 / GPIO21, SCL to Pin 18 / GPIO22.
3. The display, on the same four lines.
4. The climate sensor: 3.3 V, ground, data to Pin 19 / GPIO27, and its 10 kOhm pull-up.
5. The talk button between Pin 5 / GPIO36 and ground, the mute switch between Pin 4 / GPIO39 and ground, each with its 10 kOhm pull-up to 3.3 V.
6. The status LED: three 330 Ohm resistors to Pin 3 / GPIO25, Pin 20 / GPIO33 and Pin 7 / GPIO32, the cathode to ground.
7. The ultrasonic sensor: 5 V, ground, TRIG to Pin 10 / GPIO4, ECHO through the divider to Pin 2 / GPIO34. Measure the divider's output with a meter before the wire goes to the board.
8. Stop here and run the restricted bring-up steps of [Bring-up](Bring_Up.md), on USB power alone.
9. Only then the servo: signal to Pin 37 / GPIO26, its power from the supply, a capacitor across its supply wires close to it (470 uF is a usual starting value; proposed, not measured).
10. Only then the amplifier and the speaker, and the microphone.
