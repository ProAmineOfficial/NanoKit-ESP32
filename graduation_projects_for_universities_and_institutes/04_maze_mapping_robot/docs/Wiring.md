# Wiring Guide - Autonomous Maze-Mapping and Navigation Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Maze-Mapping and Navigation Robot is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 40 | GPIO16 | 0x04 | Two quadrature wheel encoders | Left A | Input | Proposed | Interrupt on every rising edge |
| 39 | GPIO17 | 0x05 | Two quadrature wheel encoders | Left B | Input | Proposed | Its level at the edge gives the direction |
| 36 | GPIO5 | 0x17 | Two quadrature wheel encoders | Right A | Input | Proposed | Interrupt on every rising edge |
| 24 | GPIO23 | 0x14 | Two quadrature wheel encoders | Right B | Input | Proposed | Its level at the edge gives the direction |
| 20 | GPIO33 | 0x83 | Three HC-SR04 sensors | Front TRIG | Output | Proposed | Starts a front measurement |
| 2 | GPIO34 | 0x56 | Three HC-SR04 sensors | Front ECHO | Input | Proposed | 1 kOhm / 2 kOhm divider |
| 7 | GPIO32 | 0x54 | Three HC-SR04 sensors | Left TRIG | Output | Proposed | Starts a left measurement |
| 6 | GPIO35 | 0x80 | Three HC-SR04 sensors | Left ECHO | Input | Proposed | 1 kOhm / 2 kOhm divider |
| 23 | GPIO21 | 0x30 | Three HC-SR04 sensors | Right TRIG | Output | Proposed | Starts a right measurement |
| 5 | GPIO36 | 0x50 | Three HC-SR04 sensors | Right ECHO | Input | Proposed | 1 kOhm / 2 kOhm divider |
| 3 | GPIO25 | 0x71 | TB6612FNG dual motor driver | PWMA | Output | Proposed | Speed of the left motor |
| 37 | GPIO26 | 0x8A | TB6612FNG dual motor driver | AIN1 | Output | Proposed | Left motor direction input 1 |
| 19 | GPIO27 | 0x82 | TB6612FNG dual motor driver | AIN2 | Output | Proposed | Left motor direction input 2 |
| 8 | GPIO13 | 0x10 | TB6612FNG dual motor driver | STBY | Output | Proposed | LOW puts both outputs to sleep; add a 10 kOhm pull-down so the driver sleeps during reset |
| 15 | GPIO14 | 0x12 | TB6612FNG dual motor driver | PWMB | Output | Proposed | Speed of the right motor |
| 38 | GPIO18 | 0x16 | TB6612FNG dual motor driver | BIN1 | Output | Proposed | Right motor direction input 1 |
| 16 | GPIO19 | 0x15 | TB6612FNG dual motor driver | BIN2 | Output | Proposed | Right motor direction input 2 |
| 10 | GPIO4 | 0x81 | Start / stop push button | Leg 1 | Input | Confirmed | Internal pull-up keeps the pin HIGH; pressing reads LOW |
| 17 | GPIO2 | 0xC0 | Onboard LED | LED | Output | Confirmed | Shows the robot state without extra wiring |
| 12 or 31 | GND | 0xD0 | Two quadrature wheel encoders | GND | Power | Proposed | Encoder ground |
| 12 or 31 | GND | 0xD0 | Three HC-SR04 sensors | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | TB6612FNG dual motor driver | GND | Power | Proposed | Common ground of board, driver and battery |
| 12 or 31 | GND | 0xD0 | Start / stop push button | Leg 2 | Power | Confirmed | Pressing connects the GPIO to ground |
| 12 or 31 | GND | 0xD0 | 5 V step-down regulator | OUT- | Power | Proposed | Regulator ground |
| 13 or 14 | 3V3 | - | Two quadrature wheel encoders | VCC | Power | Proposed | Encoder supply |
| 13 or 14 | 3V3 | - | TB6612FNG dual motor driver | VCC | Power | Proposed | Logic supply of the driver |
| 11 or 32 | 5V | - | Three HC-SR04 sensors | VCC | Power | Proposed | Sensor supply from the regulator |
| 11 or 32 | 5V | - | 5 V step-down regulator | OUT+ 5 V | Power | Proposed | Runs the board; USB power is switched off automatically while it is present |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The battery feeds the motor driver (VM) through a fuse and a switch, and a 5 V step-down regulator. The regulator runs the board through Pin 11 or Pin 32 and the three ultrasonic sensors. The encoders and the driver logic take 3.3 V from Pin 13 or Pin 14, so the encoder outputs are 3.3 V signals. All grounds meet at one point.

## Electrical Notes

- Each HC-SR04 runs from 5 V; every ECHO passes its own 1 kOhm / 2 kOhm divider before Pin 2, Pin 6 or Pin 5, which are not 5 V tolerant.
- The three echo pins are input-only pins and have no internal pull resistors; the dividers define their level.
- Power the encoders from 3.3 V. If your encoders need 5 V, their outputs need dividers too.
- Pin 23 / GPIO21 is used as a plain output here, so the I2C bus is not available in this project.
- Pin 36 / GPIO5 is a boot strapping pin; an encoder output there must not hold it LOW while the board resets. Verify on the bench that uploads still start.
- A 10 kOhm resistor from STBY to GND keeps the driver asleep while the board resets.

## Wiring Order

Wire with every supply disconnected.

1. Connect all grounds - battery minus, regulator, driver, encoders, sensors, Pin 12 or Pin 31.
2. Adjust the regulator to 5.0 V, then connect it to Pin 11 or Pin 32 and to the three sensor VCC pins.
3. Build the three echo dividers and connect them and the three TRIG lines as in the table.
4. Connect the encoders - supply from Pin 13 or Pin 14, channels A and B as in the table.
5. Connect the driver logic and its inputs with the pull-down on STBY, then the button.
6. Connect the motors, then the battery through fuse and switch.

## Safety

- Test with the wheels off the ground until both counters rise when both wheels turn forward.
- The battery needs a fuse close to its positive terminal and a switch within reach.
- Run the robot only inside the closed maze; it does not detect table edges.
- After any FAULT put the robot back at the start by hand; its position is no longer known.
