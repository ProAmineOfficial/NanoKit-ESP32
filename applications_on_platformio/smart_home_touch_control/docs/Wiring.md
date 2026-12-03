# Wiring Guide - Smart Home Touch and Web Control

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar**

This page covers the low-voltage side: board, touch pads and relay module. The 220 V side is described in [Safety.md](Safety.md) and must be built by a qualified person.

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Smart Home Touch and Web Control is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 7 | GPIO32 | 0x54 | Four touch pads (coins) | Pad 1 (oven) | Input | Confirmed | Touch channel T9; no boot role, so a finger on the coin cannot disturb start-up |
| 10 | GPIO4 | 0x81 | Four touch pads (coins) | Pad 2 (lamp) | Input | Confirmed | Touch channel T0 |
| 19 | GPIO27 | 0x82 | Four touch pads (coins) | Pad 3 (TV) | Input | Confirmed | Touch channel T7 |
| 20 | GPIO33 | 0x83 | Four touch pads (coins) | Pad 4 (AC) | Input | Confirmed | Touch channel T8 |
| 40 | GPIO16 | 0x04 | 4-channel 5 V relay module (HW-280) | IN1 (oven) | Output | Proposed | HIGH switches relay 1 on; the pin has no role at boot |
| 39 | GPIO17 | 0x05 | 4-channel 5 V relay module (HW-280) | IN2 (lamp) | Output | Proposed | HIGH switches relay 2 on |
| 38 | GPIO18 | 0x16 | 4-channel 5 V relay module (HW-280) | IN3 (TV) | Output | Proposed | HIGH switches relay 3 on |
| 37 | GPIO26 | 0x8A | 4-channel 5 V relay module (HW-280) | IN4 (AC) | Output | Proposed | HIGH switches relay 4 on |
| 17 | GPIO2 | 0xC0 | Onboard LED | LED | Output | Confirmed | Onboard LED on the PWM_OUT0 pin |
| 12 or 31 | GND | 0xD0 | 4-channel 5 V relay module (HW-280) | DC- | Power | Proposed | Common ground between the module and NanoKit |
| 11 or 32 | 5V | - | 4-channel 5 V relay module (HW-280) | DC+ | Power | Proposed | Coil supply: about 70 mA per energised relay, so use a charger or a separate 5 V supply |
<!-- GENIUS:CONNECTION_TABLE:END -->

Generated from [`../nanokit.yaml`](../nanokit.yaml) and `registry/nanokit-esp32.yaml` by `python tools/genius/generate.py`.

## Electrical Notes

- **Touch pads.** Pin 7 / GPIO32, Pin 10 / GPIO4, Pin 19 / GPIO27 and Pin 20 / GPIO33 are the four touch-capable pins of the board that have no duty at boot and carry no LED. A pad is one wire with a piece of metal at the end; it takes no supply and no ground. Keep the four wires short, of similar length and a few centimetres apart, and tape the coins to a non-conductive surface. Long or bundled wires lower the resting value and make neighbouring pads react together.
- **Relay inputs.** Pin 40 / GPIO16, Pin 39 / GPIO17, Pin 38 / GPIO18 and Pin 37 / GPIO26 are four neighbouring pads at the top of the right header, so IN1 to IN4 can share one four-wire ribbon. None of them has a role while the ESP32 starts.
- **Trigger level.** Set the four jumpers of the relay module to **H** (high-level trigger). The firmware drives a pin HIGH to switch a relay on. In this mode a relay stays off while the board resets or is being programmed. If your module has no jumpers and switches on a LOW, change `RELAY_ON_LEVEL` and `RELAY_OFF_LEVEL` in `src/main.cpp`, then repeat the reset test of the Implementation Guide: a module whose relays click while the board resets must not be used for a load that has to stay off.
- **Logic level.** The board gives 3.3 V on a HIGH. Whether that is enough for the input stage of your relay module is the first thing to check on the bench: the indicator LED of the channel must light fully and the relay must click every time.
- **Power budget.** One energised relay coil takes about 70 mA at 5 V; four take about 0.29 A, which is 1.4 W. The board datasheet gives about 1 W on Pin 11 or Pin 32 from a computer port and about 3 W from a charger. Power the board from a 5 V charger of 1 A or more, or feed the relay module from its own 5 V supply and join the grounds.
- **Grounds.** Pin 31 (GND) goes to DC- of the module. The mains neutral is not ground and never connects to the board.
- **Onboard LED.** Pin 17 / GPIO2 is on the board; nothing is wired to it.

## Wiring Order

Do this with the USB cable unplugged and with nothing connected to the screw terminals of the relays.

1. Set the four trigger jumpers of the relay module to H.
2. Connect DC+ of the module to NanoKit Pin 32 (5 V) and DC- to NanoKit Pin 31 (GND).
3. Connect IN1 to NanoKit Pin 40 / GPIO16, IN2 to Pin 39 / GPIO17, IN3 to Pin 38 / GPIO18 and IN4 to Pin 37 / GPIO26.
4. Tape four coins to the table, a few centimetres apart, and number them 1 to 4.
5. Connect coin 1 to NanoKit Pin 7 / GPIO32, coin 2 to Pin 10 / GPIO4, coin 3 to Pin 19 / GPIO27 and coin 4 to Pin 20 / GPIO33, one jumper wire each.
6. Plug the board into a 5 V charger (or into the computer for the first upload) and keep your hands away from the coins while it starts.
7. Check with the Serial Monitor and the tests in [Implementation_Guide.md](Implementation_Guide.md) that every coin switches its relay.

## Channel Map

| Channel | Load | Touch pad | Relay input | Switching device on the mains side |
|---:|---|---|---|---|
| 1 | Oven | Coin 1, Pin 7 / GPIO32 | IN1, Pin 40 / GPIO16 | Contactor rated for the heater; relay 1 switches its coil |
| 2 | Lamp | Coin 2, Pin 10 / GPIO4 | IN2, Pin 39 / GPIO17 | Relay 2 contact |
| 3 | TV | Coin 3, Pin 19 / GPIO27 | IN3, Pin 38 / GPIO18 | Relay 3 contact |
| 4 | Air conditioner | Coin 4, Pin 20 / GPIO33 | IN4, Pin 37 / GPIO26 | Contactor rated for motor loads; relay 4 switches its coil |
