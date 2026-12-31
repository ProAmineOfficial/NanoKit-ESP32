# Bill of Materials - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Three words describe every line, and they are used strictly:

- **Verified**: checked on the real part, on the bench, with the result written down.
- **Proposed**: a concrete choice from the board registry and the usual data of such a part. Not bought, not wired, not measured.
- **Blocked**: cannot be chosen or used yet; the line says what is missing.

**No line is verified. The robot has not been built.**

## Proposed

| Part | Qty | Where | Connection | Open point before it becomes verified |
|---|---|---|---|---|
| NanoKit Integrated ESP32 | 1 | Base | USB, or 5 V on Pin 11 or Pin 32 | Its Pin numbers and power figures come from the board's own data sheet; the wiring of this project on it is untested |
| SG90-class micro servo | 1 | Base, carries the head | Signal on Pin 37 / GPIO26, power from the supply | Exact model; pulse width at centre and at 45 degrees; current when blocked; free travel in the housing |
| SSD1306 OLED module, 128 x 64, I2C | 1 | Head | I2C, address 0x3C assumed | Address on the owner's module; whether it runs from 3.3 V; its size, for the bracket |
| RGB LED, common cathode, 5 mm | 1 | Head | Pin 3 / GPIO25, Pin 20 / GPIO33, Pin 7 / GPIO32 | Common cathode confirmed; brightness with 330 Ohm |
| Resistor 330 Ohm | 3 | Head | One per colour | - |
| HC-SR04 ultrasonic sensor | 1 | Head | TRIG Pin 10 / GPIO4, ECHO Pin 2 / GPIO34 through the divider | Divider output measured below 3.4 V; range and angle in the real housing |
| Resistors 1 kOhm and 2 kOhm | 1 + 1 | Near the board | ECHO divider | - |
| MPU-6050 module | 1 | Base, screwed down | I2C, address 0x68 assumed | Address; axis directions as mounted; noise at rest on the real counter |
| DHT22 (AM2302) | 1 | Base, in free air | Pin 19 / GPIO27 | Reads plausibly beside a reference thermometer; placed away from the amplifier and the board |
| Resistor 10 kOhm | 3 | Base | Pull-ups: DHT22 data, talk button, mute switch | - |
| INMP441 I2S microphone | 1 | Base | BCLK Pin 38 / GPIO18, WS Pin 16 / GPIO19, SD Pin 6 / GPIO35 | Level number changes with speech; nothing more is implemented for it |
| MAX98357A I2S amplifier | 1 | Base | BCLK, WS, DIN Pin 24 / GPIO23, 5 V from the supply | Gain setting; current on loud peaks |
| Speaker, 4 or 8 Ohm, 3 W | 1 | Base | To the amplifier | Impedance and power of the real part |
| Push button | 1 | Base, front | Pin 5 / GPIO36 to ground | - |
| Slide switch | 1 | Base, visible | Pin 4 / GPIO39 to ground | One pole (the firmware obeys it) or two poles (the second cuts the microphone's supply) |
| Regulated 5 V supply | 1 | Outside | Pin 11 or Pin 32, ground Pin 12 or Pin 31 | Rated for the measured peak; planning value in the order of 2 A |
| Capacitor, 470 uF or more, 10 V | 1 | At the servo | Across the servo supply | Value from a measurement of the 5 V during a servo start |
| Fuse or current-limited supply | 1 | At the supply | In the positive line | Rating from the measured current |
| Printed head bracket and servo mount | 1 + 1 | Head, base | [`mechanical/`](../mechanical/README.md) | Every dimension; never rendered or printed |
| Computer in the shop | 1 | Shop | Same network as the robot | Python 3.10 or newer; runs the gateway |

## Blocked

| Item | What is missing |
|---|---|
| Housing of the base | No design. It decides where the speaker, the switches, the sensor openings and the cable exit are |
| Recorded speech | No recordings of the robot's sentences exist. The firmware plays only clips the owner approved and stored as `/clips/<phrase>.wav` |
| The robot's microphone as the source of a question | The firmware does not send sound to the gateway. Voice, when the owner enables it, uses the microphone of the shop's computer |
| Doorway radar (LD2450 class) for counting entries | Not chosen and not integrated. Pin 39 / GPIO17 and Pin 40 / GPIO16 are kept free for it. See [Optional sensors](Optional_Sensors.md) |
| Battery operation | No battery, charger or boost stage was chosen or sized |
| Feedback of the head angle | An SG90-class servo reports nothing. The firmware knows the angle it commanded, never the angle reached |
