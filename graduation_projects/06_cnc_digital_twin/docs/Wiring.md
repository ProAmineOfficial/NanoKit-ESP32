# Wiring Guide - Three-Axis CNC Digital Twin and Motion Supervisor

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Three-Axis CNC Digital Twin is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 37 | GPIO26 | 0x8A | Three STEP/DIR stepper drivers | X STEP | Output | Proposed | Reserved for the X axis |
| 3 | GPIO25 | 0x71 | Three STEP/DIR stepper drivers | X DIR | Output | Proposed | Reserved for the X axis |
| 19 | GPIO27 | 0x82 | Three STEP/DIR stepper drivers | Y STEP | Output | Proposed | Reserved for the Y axis |
| 15 | GPIO14 | 0x12 | Three STEP/DIR stepper drivers | Y DIR | Output | Proposed | Reserved for the Y axis |
| 38 | GPIO18 | 0x16 | Three STEP/DIR stepper drivers | Z STEP | Output | Proposed | Reserved for the Z axis |
| 16 | GPIO19 | 0x15 | Three STEP/DIR stepper drivers | Z DIR | Output | Proposed | Reserved for the Z axis |
| 8 | GPIO13 | 0x10 | Three STEP/DIR stepper drivers | ENABLE | Output | Proposed | Shared, LOW = motors powered; held HIGH by the baseline, with a 10 kOhm pull-up to 3.3 V |
| 7 | GPIO32 | 0x54 | Emergency stop monitoring contact | Contact 1 | Input | Proposed | Internal pull-up; LOW = released, HIGH = pressed or wire broken |
| 17 | GPIO2 | 0xC0 | Onboard LED | LED | Output | Confirmed | On while a job is being simulated |
| 12 or 31 | GND | 0xD0 | Three STEP/DIR stepper drivers | GND | Power | Proposed | Logic ground joined with the motor supply ground |
| 12 or 31 | GND | 0xD0 | Emergency stop monitoring contact | Contact 2 | Power | Proposed | Return of the contact |
| 13 or 14 | 3V3 | - | Three STEP/DIR stepper drivers | VDD | Power | Proposed | Logic supply of the drivers |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The baseline needs only USB power. When a test frame is added later, the motor supply passes a fuse and the emergency stop switch before the drivers, the driver logic takes 3.3 V from Pin 13 or Pin 14, and all grounds are joined at the drivers.

## Electrical Notes

- The baseline needs no external wiring; the board alone runs the supervisor and the web page.
- The stepper pins in the table are reserved for a later stage. The firmware holds ENABLE HIGH and sends no steps.
- If drivers are connected for inspection, fit the 10 kOhm pull-up from ENABLE to 3.3 V so the motors stay off while the board resets.
- The monitoring contact of the emergency stop is read only when `ESTOP_CONTACT_FITTED` is set to true in `src/main.cpp`.
- Pin 15 / GPIO14 sends a short signal while the board starts; a driver's DIR input tolerates it because ENABLE is HIGH.

## Wiring Order

Wire with every supply disconnected.

1. For the baseline, connect only the USB cable.
2. Later stage - wire the motor supply path first (supply, fuse, emergency stop, driver VMOT) and leave it switched off.
3. Join the driver grounds and connect them to Pin 12 or Pin 31; connect the driver logic supply to Pin 13 or Pin 14.
4. Connect ENABLE to Pin 8 / GPIO13 with its pull-up, then STEP and DIR of each axis as in the table.
5. Connect the monitoring contact between Pin 7 / GPIO32 and GND and set `ESTOP_CONTACT_FITTED` to true.

## Safety

- This baseline moves nothing. Treat every later stage with motors as a machine - guard it and keep an emergency stop that cuts the motor supply itself.
- The page and the firmware never replace the emergency stop switch.
- A job accepted here is checked against the envelope in the firmware only; a real machine also needs end switches.
- Change the default network password before the board is used outside the laboratory.
