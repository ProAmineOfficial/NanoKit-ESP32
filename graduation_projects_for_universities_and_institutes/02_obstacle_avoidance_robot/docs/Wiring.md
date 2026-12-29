# Wiring Guide - Ultrasonic Obstacle-Avoidance Robot with Servo Scanning

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Ultrasonic Obstacle-Avoidance Robot is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 36 | GPIO5 | 0x17 | HC-SR04 ultrasonic sensor | TRIG | Output | Proposed | A 10 microsecond pulse starts one measurement |
| 2 | GPIO34 | 0x56 | HC-SR04 ultrasonic sensor | ECHO | Input | Proposed | 5 V echo pulse reduced by a 1 kOhm / 2 kOhm divider |
| 20 | GPIO33 | 0x83 | SG90 scan servo | Signal | Output | Proposed | 50 Hz pulse, 0.5 to 2.4 ms sets the angle |
| 3 | GPIO25 | 0x71 | TB6612FNG dual motor driver | PWMA | Output | Proposed | Speed of the left motor |
| 37 | GPIO26 | 0x8A | TB6612FNG dual motor driver | AIN1 | Output | Proposed | Left motor direction input 1 |
| 19 | GPIO27 | 0x82 | TB6612FNG dual motor driver | AIN2 | Output | Proposed | Left motor direction input 2 |
| 8 | GPIO13 | 0x10 | TB6612FNG dual motor driver | STBY | Output | Proposed | LOW puts both outputs to sleep; add a 10 kOhm pull-down so the driver sleeps during reset |
| 15 | GPIO14 | 0x12 | TB6612FNG dual motor driver | PWMB | Output | Proposed | Speed of the right motor |
| 38 | GPIO18 | 0x16 | TB6612FNG dual motor driver | BIN1 | Output | Proposed | Right motor direction input 1 |
| 16 | GPIO19 | 0x15 | TB6612FNG dual motor driver | BIN2 | Output | Proposed | Right motor direction input 2 |
| 10 | GPIO4 | 0x81 | Start / stop push button | Leg 1 | Input | Confirmed | Internal pull-up keeps the pin HIGH; pressing reads LOW |
| 17 | GPIO2 | 0xC0 | Onboard LED | LED | Output | Confirmed | Shows the robot state without extra wiring |
| 12 or 31 | GND | 0xD0 | HC-SR04 ultrasonic sensor | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | SG90 scan servo | GND | Power | Proposed | Servo ground joins the common ground |
| 12 or 31 | GND | 0xD0 | TB6612FNG dual motor driver | GND | Power | Proposed | Common ground of board, driver and battery |
| 12 or 31 | GND | 0xD0 | Start / stop push button | Leg 2 | Power | Confirmed | Pressing connects the GPIO to ground |
| 12 or 31 | GND | 0xD0 | 5 V step-down regulator | OUT- | Power | Proposed | Regulator ground |
| 13 or 14 | 3V3 | - | TB6612FNG dual motor driver | VCC | Power | Proposed | Logic supply of the driver |
| 11 or 32 | 5V | - | HC-SR04 ultrasonic sensor | VCC | Power | Proposed | Sensor supply from the regulator |
| 11 or 32 | 5V | - | 5 V step-down regulator | OUT+ 5 V | Power | Proposed | Runs the board; USB power is switched off automatically while it is present |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The battery feeds the motor driver (VM) through a fuse and a switch, and a 5 V step-down regulator. The regulator runs the board through Pin 11 or Pin 32, the ultrasonic sensor and the servo. A small servo can draw several hundred milliamperes when it starts, so it is wired to the regulator directly, not to a board pin. The driver logic takes 3.3 V from Pin 13 or Pin 14. All grounds meet at one point.

## Electrical Notes

- The HC-SR04 runs from 5 V and its ECHO pulse is 5 V. Pass it through a 1 kOhm / 2 kOhm divider (ECHO - 1 kOhm - Pin 2 - 2 kOhm - GND) before Pin 2 / GPIO34, which is not 5 V tolerant.
- TRIG is driven directly from Pin 36 / GPIO5; a 3.3 V pulse is accepted by the common module, which is to be confirmed on the bench.
- The servo takes its supply from the regulator. Only its signal wire goes to Pin 20 / GPIO33.
- A 10 kOhm resistor from STBY to GND keeps the driver asleep while the board resets.
- Mount the sensor at least 5 cm above the floor so it does not range the floor itself.

## Wiring Order

Wire with every supply disconnected.

1. Connect all grounds - battery minus, regulator, driver, sensor, servo, Pin 12 or Pin 31.
2. Adjust the regulator to 5.0 V before connecting it to Pin 11 or Pin 32, the sensor VCC and the servo supply.
3. Build the echo divider and connect its middle point to Pin 2 / GPIO34; connect TRIG to Pin 36 / GPIO5.
4. Connect the servo signal to Pin 20 / GPIO33.
5. Connect the driver logic and its inputs as in the table, with the pull-down on STBY.
6. Connect the button between Pin 10 / GPIO4 and ground, then the motors, then the battery through fuse and switch.

## Safety

- Ultrasound misses thin legs, glass edges, soft fabric and stairs going down. Run the robot only on a closed, level course.
- Test with the wheels off the ground first.
- The battery needs a fuse close to its positive terminal and a switch within reach.
- Keep fingers away from the servo bracket while it scans.
