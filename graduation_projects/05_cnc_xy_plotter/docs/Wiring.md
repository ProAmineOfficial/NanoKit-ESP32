# Wiring Guide - Two-Axis CNC Pen Plotter

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Two-Axis CNC Pen Plotter is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 37 | GPIO26 | 0x8A | X stepper driver (STEP/DIR) | STEP | Output | Proposed | One pulse moves the X axis one microstep |
| 3 | GPIO25 | 0x71 | X stepper driver (STEP/DIR) | DIR | Output | Proposed | Level selects the X direction |
| 8 | GPIO13 | 0x10 | X stepper driver (STEP/DIR) | ENABLE | Output | Proposed | Shared by both drivers, LOW = motors powered; a 10 kOhm pull-up to 3.3 V keeps them off during reset |
| 19 | GPIO27 | 0x82 | Y stepper driver (STEP/DIR) | STEP | Output | Proposed | One pulse moves the Y axis one microstep |
| 15 | GPIO14 | 0x12 | Y stepper driver (STEP/DIR) | DIR | Output | Proposed | Level selects the Y direction |
| 20 | GPIO33 | 0x83 | Pen-lift servo | Signal | Output | Proposed | 50 Hz pulse; one angle lifts the pen, one lowers it |
| 7 | GPIO32 | 0x54 | X and Y end switches | X min | Input | Proposed | Internal pull-up; LOW while the switch is closed, HIGH when pressed |
| 10 | GPIO4 | 0x81 | X and Y end switches | Y min | Input | Proposed | Internal pull-up; LOW while the switch is closed, HIGH when pressed |
| 12 or 31 | GND | 0xD0 | X stepper driver (STEP/DIR) | GND | Power | Proposed | Logic ground joined with the motor supply ground |
| 12 or 31 | GND | 0xD0 | Y stepper driver (STEP/DIR) | GND | Power | Proposed | Logic ground joined with the motor supply ground |
| 12 or 31 | GND | 0xD0 | Pen-lift servo | GND | Power | Proposed | Servo ground joins the common ground |
| 12 or 31 | GND | 0xD0 | X and Y end switches | Common | Power | Proposed | Both switches return to ground |
| 13 or 14 | 3V3 | - | X stepper driver (STEP/DIR) | VDD | Power | Proposed | Logic supply |
| 13 or 14 | 3V3 | - | Y stepper driver (STEP/DIR) | VDD | Power | Proposed | Logic supply |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The 12 V supply passes a fuse and the emergency stop switch and feeds VMOT of both drivers; a 5 V regulator on the same supply feeds the servo. The board is powered from USB while a computer sends the G-code. Driver logic takes 3.3 V from Pin 13 or Pin 14. Logic ground and motor supply ground are joined at the drivers. Never connect or disconnect a motor while its driver is powered.

## Electrical Notes

- Put a 100 uF capacitor across VMOT and GND of each driver, close to the driver; without it the supply spikes can destroy the driver.
- Tie the driver's RESET and SLEEP pins together if your driver board requires it, and leave the microstep pins set for 16 microsteps to match the 80 steps per millimetre in the source.
- ENABLE of both drivers goes to Pin 8 / GPIO13 with a 10 kOhm pull-up to 3.3 V, so the motors stay released while the board resets.
- The end switches are wired normally closed between the pin and ground. A broken wire then reads as a pressed switch.
- The emergency stop cuts the 12 V motor supply directly. It does not depend on the firmware.
- Pin 15 / GPIO14 shows a short burst of pulses while the ESP32 boots; it is the Y direction line, and the motors are released at that moment.

## Wiring Order

Wire with every supply disconnected.

1. Wire the 12 V path first - supply, fuse, emergency stop, VMOT of both drivers with their capacitors - and leave it switched off.
2. Join the driver logic grounds with Pin 12 or Pin 31 and connect the 3.3 V logic supply from Pin 13 or Pin 14.
3. Connect STEP, DIR and ENABLE as in the table, with the pull-up on ENABLE.
4. Connect the two end switches between Pin 7 / GPIO32, Pin 10 / GPIO4 and ground.
5. Connect the servo - signal to Pin 20 / GPIO33, supply from the 5 V regulator, ground to the common ground.
6. Set the driver current limits, switch everything off, then plug in the motors.

## Safety

- The emergency stop must be reachable and must cut the motor supply itself.
- Keep hands, hair and sleeves out of the frame while the motors are powered; belts and carriages pinch.
- Stepper drivers and motors get hot. Set the current limit and let the parts cool before touching them.
- Never unplug a motor from a powered driver.
- This is a pen plotter. Do not mount a laser, a spindle or a heated tool on it.
