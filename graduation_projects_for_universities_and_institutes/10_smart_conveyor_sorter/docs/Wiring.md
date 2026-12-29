# Wiring Guide - Smart Conveyor and Automatic Object Sorting System

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Smart Conveyor and Object Sorting System is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 23 | GPIO21 | 0x30 | I2C bus i2c0 | SDA | Bidirectional | Proposed | I2C0 data line; open-drain, needs a pull-up to 3.3 V |
| 18 | GPIO22 | 0x31 | I2C bus i2c0 | SCL | Bidirectional | Proposed | I2C0 clock line; open-drain, needs a pull-up to 3.3 V |
| 7 | GPIO32 | 0x54 | Infrared break-beam sensor | Receiver OUT | Input | Proposed | Internal pull-up; LOW = object present |
| 3 | GPIO25 | 0x71 | TB6612FNG motor driver (belt) | PWMA | Output | Proposed | Belt speed |
| 37 | GPIO26 | 0x8A | TB6612FNG motor driver (belt) | AIN1 | Output | Proposed | Belt direction input 1 |
| 19 | GPIO27 | 0x82 | TB6612FNG motor driver (belt) | AIN2 | Output | Proposed | Belt direction input 2 |
| 8 | GPIO13 | 0x10 | TB6612FNG motor driver (belt) | STBY | Output | Proposed | LOW puts the driver to sleep; add a 10 kOhm pull-down so the belt stays still during reset |
| 20 | GPIO33 | 0x83 | Diverter gate servo | Signal | Output | Proposed | 50 Hz pulse; the angle selects the bin |
| 10 | GPIO4 | 0x81 | Start / stop push button | Leg 1 | Input | Confirmed | Internal pull-up keeps the pin HIGH; pressing reads LOW |
| 17 | GPIO2 | 0xC0 | Onboard LED | LED | Output | Confirmed | Shows the machine state without extra wiring |
| 12 or 31 | GND | 0xD0 | TCS34725 colour sensor | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | Infrared break-beam sensor | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | TB6612FNG motor driver (belt) | GND | Power | Proposed | Common ground of board, driver and motor supply |
| 12 or 31 | GND | 0xD0 | Diverter gate servo | GND | Power | Proposed | Servo ground joins the common ground |
| 12 or 31 | GND | 0xD0 | Start / stop push button | Leg 2 | Power | Confirmed | Pressing connects the GPIO to ground |
| 13 or 14 | 3V3 | - | TCS34725 colour sensor | VIN | Power | Proposed | Sensor supply |
| 13 or 14 | 3V3 | - | Infrared break-beam sensor | VCC | Power | Proposed | Supply of emitter and receiver |
| 13 or 14 | 3V3 | - | TB6612FNG motor driver (belt) | VCC | Power | Proposed | Logic supply of the driver |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The motor supply passes a fuse and the emergency stop switch and feeds VM of the driver; a 5 V regulator on the same supply feeds the servo. The board is powered from USB while a computer sends the commands. The sensors and the driver logic take 3.3 V from Pin 13 or Pin 14. All grounds meet at the driver.

## Electrical Notes

- Mount the colour sensor 5 to 10 mm above the objects inside a shade so only its own LED lights them.
- Place the break-beam so that it is broken when the object is centred under the colour sensor.
- The break-beam receiver is an open-collector output; the internal pull-up on Pin 7 / GPIO32 gives it its HIGH level. Power emitter and receiver from 3.3 V.
- SDA and SCL need pull-ups to 3.3 V; most breakout boards carry them.
- A 10 kOhm resistor from STBY to GND keeps the belt still while the board resets.
- The emergency stop cuts the motor supply directly and does not depend on the firmware.

## Wiring Order

Wire with every supply disconnected.

1. Wire the motor supply path first - supply, fuse, emergency stop, VM - and leave it switched off.
2. Join all grounds at the driver and connect them to Pin 12 or Pin 31.
3. Connect the colour sensor - VIN to Pin 13 or Pin 14, SDA to Pin 23 / GPIO21, SCL to Pin 18 / GPIO22.
4. Connect the break-beam - supply from Pin 13 or Pin 14, receiver output to Pin 7 / GPIO32.
5. Connect the driver logic and its inputs as in the table, with the pull-down on STBY, and the button.
6. Connect the servo signal to Pin 20 / GPIO33 and its supply to the 5 V regulator, then the motor.

## Safety

- The emergency stop must be reachable and must cut the motor supply itself.
- Guard the belt ends, the rollers and the gate; they pinch fingers.
- Use a low-voltage motor only (12 V or less).
- Stop the belt before reaching into the machine to clear a jam.
