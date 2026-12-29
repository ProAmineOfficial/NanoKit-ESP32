# Wiring Guide - Camera-Based Autonomous Lane-Following Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Camera-Based Lane-Following Robot is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 40 | GPIO16 | 0x04 | ESP32-CAM vision node (OV2640) | TX (its GPIO14) | Input | Proposed | Lane frames at 115200 baud arrive on UART2 RX; both boards use 3.3 V logic |
| 3 | GPIO25 | 0x71 | TB6612FNG dual motor driver | PWMA | Output | Proposed | Speed of the left motor |
| 37 | GPIO26 | 0x8A | TB6612FNG dual motor driver | AIN1 | Output | Proposed | Left motor direction input 1 |
| 19 | GPIO27 | 0x82 | TB6612FNG dual motor driver | AIN2 | Output | Proposed | Left motor direction input 2 |
| 8 | GPIO13 | 0x10 | TB6612FNG dual motor driver | STBY | Output | Proposed | LOW puts both outputs to sleep; add a 10 kOhm pull-down so the driver sleeps during reset |
| 15 | GPIO14 | 0x12 | TB6612FNG dual motor driver | PWMB | Output | Proposed | Speed of the right motor |
| 38 | GPIO18 | 0x16 | TB6612FNG dual motor driver | BIN1 | Output | Proposed | Right motor direction input 1 |
| 16 | GPIO19 | 0x15 | TB6612FNG dual motor driver | BIN2 | Output | Proposed | Right motor direction input 2 |
| 10 | GPIO4 | 0x81 | Start / stop push button | Leg 1 | Input | Confirmed | Internal pull-up keeps the pin HIGH; pressing reads LOW |
| 17 | GPIO2 | 0xC0 | Onboard LED | LED | Output | Confirmed | Shows the robot state without extra wiring |
| 12 or 31 | GND | 0xD0 | ESP32-CAM vision node (OV2640) | GND | Power | Proposed | The serial link needs the common ground |
| 12 or 31 | GND | 0xD0 | TB6612FNG dual motor driver | GND | Power | Proposed | Common ground of board, driver and battery |
| 12 or 31 | GND | 0xD0 | Start / stop push button | Leg 2 | Power | Confirmed | Pressing connects the GPIO to ground |
| 12 or 31 | GND | 0xD0 | 5 V step-down regulator | OUT- | Power | Proposed | Regulator ground |
| 13 or 14 | 3V3 | - | TB6612FNG dual motor driver | VCC | Power | Proposed | Logic supply of the driver |
| 11 or 32 | 5V | - | 5 V step-down regulator | OUT+ 5 V | Power | Proposed | Runs the board; USB power is switched off automatically while it is present |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The battery feeds the motor driver (VM) through a fuse and a switch, and a 5 V step-down regulator. The regulator runs the NanoKit through Pin 11 or Pin 32 and the camera board through its own 5 V pin. The camera board draws current in bursts, so give it short, thick supply wires and a capacitor of 470 uF or more next to it. The serial link is 3.3 V on both sides and needs the common ground.

## Electrical Notes

- The camera board's GPIO14 (TX) goes to Pin 40 / GPIO16 (UART2 RX). Both boards use 3.3 V logic, so no level shifter is needed.
- Only one data wire is used - the controller never sends anything to the camera node.
- The camera board is supplied from the regulator, never from a NanoKit pin.
- GPIO14 of the camera board is shared with its microSD slot; leave the slot empty.
- A 10 kOhm resistor from STBY to GND keeps the driver asleep while the board resets.
- Mount the camera 15 to 25 cm above the floor, tilted down so the lower half of the picture shows the lane just ahead.

## Wiring Order

Wire with every supply disconnected.

1. Connect all grounds - battery minus, regulator, driver, camera board, Pin 12 or Pin 31.
2. Adjust the regulator to 5.0 V, then connect it to Pin 11 or Pin 32 and to the 5 V pin of the camera board.
3. Connect GPIO14 of the camera board to Pin 40 / GPIO16.
4. Connect the driver logic and its inputs as in the table, with the pull-down on STBY.
5. Connect the button between Pin 10 / GPIO4 and ground, then the motors, then the battery through fuse and switch.

## Safety

- The robot is blind outside the lane picture - run it only on a closed track without people or drops.
- Test with the wheels off the ground until covering the camera reliably stops them.
- The battery needs a fuse close to its positive terminal and a switch within reach.
- Lighting changes what the camera sees; repeat the contrast check whenever the room changes.
