# Wiring Guide - NanoKit Drone 4X Quadcopter Flight Controller

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how NanoKit Drone 4X - Academic Edition is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 23 | GPIO21 | 0x30 | [flight] I2C bus i2c0 | SDA | Bidirectional | Confirmed | Confirmed I2C0 SDA, module pull-ups |
| 18 | GPIO22 | 0x31 | [flight] I2C bus i2c0 | SCL | Bidirectional | Confirmed | Confirmed I2C0 SCL |
| 39 | GPIO17 | 0x05 | [flight] UART bus uart2 | TX | Output | Proposed | Recommended UART2 TX keeps USB Serial free; not bench-verified |
| 40 | GPIO16 | 0x04 | [flight] UART bus uart2 | RX | Input | Proposed | Recommended UART2 RX; GNSS TX is 3.3 V on most M9N modules, verify |
| 24 | GPIO23 | 0x14 | [flight] SPI bus vspi | MOSI | Output | Proposed | Recommended VSPI MOSI |
| 16 | GPIO19 | 0x15 | [flight] SPI bus vspi | MISO | Input | Proposed | Recommended VSPI MISO |
| 38 | GPIO18 | 0x16 | [flight] SPI bus vspi | SCLK | Output | Proposed | Recommended VSPI clock |
| 3 | GPIO25 | 0x71 | [flight] 4-in-1 ESC (signal inputs) | M1 | Output | Confirmed | M1 front-left CCW, LEDC channel 0 |
| 37 | GPIO26 | 0x8A | [flight] 4-in-1 ESC (signal inputs) | M2 | Output | Confirmed | M2 front-right CW, LEDC channel 1 |
| 19 | GPIO27 | 0x82 | [flight] 4-in-1 ESC (signal inputs) | M3 | Output | Confirmed | M3 rear-right CCW, LEDC channel 2 |
| 7 | GPIO32 | 0x54 | [flight] 4-in-1 ESC (signal inputs) | M4 | Output | Confirmed | M4 rear-left CW, LEDC channel 3 |
| 12 or 31 | GND | 0xD0 | [flight] 4-in-1 ESC (signal inputs) | GND | Power | Confirmed | Common signal ground with the ESC |
| 12 or 31 | GND | 0xD0 | [flight] Regulated 5 V BEC | GND | Power | Proposed | Common ground |
| 11 or 32 | 5V | - | [flight] Regulated 5 V BEC | 5V out | Power | Proposed | Into NanoKit +5V_IN/OUT |
| TODO | TODO | - | PMW3901 optical flow | CS | Output | Blocked | Chip select not assigned yet; Pin 36 / GPIO5 is the recommended VSPI CS |
| TODO | TODO | - | HC-SR04 bench ranger | TRIG | Output | Blocked | Trigger pin not assigned yet |
| TODO | TODO | - | HC-SR04 bench ranger | ECHO | Input | Blocked | Echo pin not assigned; must be an input-only ADC1 pin behind level shifting |
| TODO | TODO | - | Status LED | LED | Output | Blocked | Pin not assigned yet |
| TODO | TODO | - | Buzzer | Signal | Output | Blocked | Pin not assigned yet |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

On the bench each NanoKit is powered from USB. The four motor signal pins carry 3.3 V logic only; motor power never passes through the board. In an aircraft the board is fed with regulated 5 V on Pin 11 or Pin 32 from a BEC that is rated for the controller and the verified payload, and the ESC ground is common with the board ground (Pin 12 or Pin 31). The battery, the ESC and the power distribution are selected from measured current and are not part of the verified design.

## Electrical Notes

- The four motor signals are 3.3 V logic outputs on Pin 3 / GPIO25 (M1), Pin 37 / GPIO26 (M2), Pin 19 / GPIO27 (M3) and Pin 7 / GPIO32 (M4). Check with the ESC manual that its signal input accepts 3.3 V.
- The I2C bus is on Pin 23 / GPIO21 (SDA) and Pin 18 / GPIO22 (SCL) at 400 kHz and 3.3 V. Keep the sensor wires short and away from motor wires.
- The ESC ground and the board ground must be common (Pin 12 or Pin 31). Motor current never flows through the NanoKit.
- Parts marked proposed or blocked in the pin table have no verified wiring. Wire them only after their pin, voltage and driver are confirmed, and change the manifest in the same step.
- The camera and audio node is a second NanoKit with its own supply decision. It shares no signal with the motor outputs.

## Wiring Order

Wire with every supply disconnected.

1. With every supply disconnected and the propellers removed, connect the logic analyser ground to Pin 12 or Pin 31 and its four channels to Pin 3 / GPIO25, Pin 37 / GPIO26, Pin 19 / GPIO27 and Pin 7 / GPIO32.
2. Power the board from USB and verify the four stop pulses before anything else is connected.
3. For sensor work, connect the inertial sensor to 3.3 V on Pin 13 or Pin 14, ground on Pin 12 or Pin 31, SDA to Pin 23 / GPIO21 and SCL to Pin 18 / GPIO22.
4. Connect an ESC signal input only after the pulse train has been measured and the ESC manual confirms analogue 1000 to 2000 us PWM, one ESC channel at a time, on a current-limited supply.

## Safety

- Keep the propellers removed during wiring, upload, calibration, network, sensor, mixer and ESC signal tests.
- Do not attempt tethered or free flight with this reference revision. Passing builds and bench checks do not authorise flight.
- Never set a feature flag to 1 to make the interface look complete, and never set the ESC flag to 1 before the exact ESC has been verified on the bench.
- Use a current-limited bench supply for motor tests and keep a physical battery disconnect within reach.
- The firmware cannot detect a reversed propeller, a wrong motor order, a loose motor, an undersized ESC or a damaged battery. These need physical inspection.
- Follow the rules of your institution and the aviation rules of your country before any flight test.
