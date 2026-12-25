# Wiring Guide - Line-Following Mobile Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Line-Following Mobile Robot is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 5 | GPIO36 | 0x50 | 5-channel reflectance array | OUT1 far left | Input | Proposed | ADC1_CH0, input-only pin |
| 4 | GPIO39 | 0x53 | 5-channel reflectance array | OUT2 left | Input | Proposed | ADC1_CH3, input-only pin |
| 2 | GPIO34 | 0x56 | 5-channel reflectance array | OUT3 centre | Input | Proposed | ADC1_CH6, input-only pin |
| 6 | GPIO35 | 0x80 | 5-channel reflectance array | OUT4 right | Input | Proposed | ADC1_CH7, input-only pin |
| 7 | GPIO32 | 0x54 | 5-channel reflectance array | OUT5 far right | Input | Proposed | ADC1_CH4 |
| 3 | GPIO25 | 0x71 | TB6612FNG dual motor driver | PWMA | Output | Proposed | Speed of the left motor |
| 37 | GPIO26 | 0x8A | TB6612FNG dual motor driver | AIN1 | Output | Proposed | Left motor direction input 1 |
| 19 | GPIO27 | 0x82 | TB6612FNG dual motor driver | AIN2 | Output | Proposed | Left motor direction input 2 |
| 8 | GPIO13 | 0x10 | TB6612FNG dual motor driver | STBY | Output | Proposed | LOW puts both outputs to sleep; add a 10 kOhm pull-down so the driver sleeps during reset |
| 15 | GPIO14 | 0x12 | TB6612FNG dual motor driver | PWMB | Output | Proposed | Speed of the right motor |
| 38 | GPIO18 | 0x16 | TB6612FNG dual motor driver | BIN1 | Output | Proposed | Right motor direction input 1 |
| 16 | GPIO19 | 0x15 | TB6612FNG dual motor driver | BIN2 | Output | Proposed | Right motor direction input 2 |
| 10 | GPIO4 | 0x81 | Start / stop push button | Leg 1 | Input | Confirmed | Internal pull-up keeps the pin HIGH; pressing reads LOW |
| 17 | GPIO2 | 0xC0 | Onboard LED | LED | Output | Confirmed | Shows the robot state without extra wiring |
| 12 or 31 | GND | 0xD0 | 5-channel reflectance array | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | TB6612FNG dual motor driver | GND | Power | Proposed | Common ground of board, driver and battery |
| 12 or 31 | GND | 0xD0 | Start / stop push button | Leg 2 | Power | Confirmed | Pressing connects the GPIO to ground |
| 12 or 31 | GND | 0xD0 | 5 V step-down regulator | OUT- | Power | Proposed | Regulator ground |
| 13 or 14 | 3V3 | - | 5-channel reflectance array | VCC | Power | Proposed | Sensor supply |
| 13 or 14 | 3V3 | - | TB6612FNG dual motor driver | VCC | Power | Proposed | Logic supply of the driver |
| 11 or 32 | 5V | - | 5 V step-down regulator | OUT+ 5 V | Power | Proposed | Runs the board; USB power is switched off automatically while it is present |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The battery feeds the motor driver (VM) through a fuse and a switch, and a 5 V step-down regulator that runs the board through Pin 11 or Pin 32. The sensors and the driver logic take 3.3 V from Pin 13 or Pin 14. All grounds meet at one point. Never power the motors from the board's 5 V or 3.3 V pins.

## Electrical Notes

- The sensor array is powered from 3.3 V, so its analog outputs stay inside the 0 to 3.3 V range of the ADC pins.
- Four of the five sensor pins are input-only pins (Pin 5, Pin 4, Pin 2, Pin 6); they are used here only as analog inputs.
- A 10 kOhm resistor from STBY to GND keeps the driver asleep while the board resets and its pins float.
- Pin 15 / GPIO14 shows a short burst of pulses while the ESP32 boots; with the driver in standby the motors do not react.
- Mount the sensor array 3 to 6 mm above the floor and shield it from direct sunlight.
- Twist the motor wires and keep them away from the sensor cable.

## Wiring Order

Wire with every supply disconnected.

1. Connect all grounds - battery minus, regulator, driver, sensor array, Pin 12 or Pin 31.
2. Adjust the regulator to 5.0 V with a multimeter before connecting it to Pin 11 or Pin 32.
3. Connect the sensor array - VCC to Pin 13 or Pin 14, the five outputs to Pin 5, Pin 4, Pin 2, Pin 6 and Pin 7.
4. Connect the driver logic - VCC to Pin 13 or Pin 14, PWMA, AIN1, AIN2, STBY, PWMB, BIN1, BIN2 as in the table, and the pull-down on STBY.
5. Connect the button between Pin 10 / GPIO4 and ground.
6. Connect the motors to AO1/AO2 and BO1/BO2, then the battery to VM through the fuse and the switch, last.

## Safety

- Test with the wheels off the ground first; a wrong gain makes the robot spin at once.
- The battery needs a fuse close to its positive terminal and a switch within reach.
- The button stops the robot, but it is software. Keep a hand on the power switch during the first runs.
- Charge lithium cells only with a proper charger and never leave them unattended.
