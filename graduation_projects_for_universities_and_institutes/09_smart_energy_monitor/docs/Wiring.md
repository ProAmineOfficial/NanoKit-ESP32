# Wiring Guide - Smart Low-Voltage Energy Monitoring

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Smart Low-Voltage Energy Monitoring is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 23 | GPIO21 | 0x30 | I2C bus i2c0 | SDA | Bidirectional | Proposed | I2C0 data line; open-drain, needs a pull-up to 3.3 V |
| 18 | GPIO22 | 0x31 | I2C bus i2c0 | SCL | Bidirectional | Proposed | I2C0 clock line; open-drain, needs a pull-up to 3.3 V |
| 37 | GPIO26 | 0x8A | MOSFET switch module for the load | SIG | Output | Proposed | HIGH connects the load; a 10 kOhm pull-down keeps it off during reset |
| 12 or 31 | GND | 0xD0 | INA219 current and voltage sensor | GND | Power | Proposed | Ground, shared with the measured circuit |
| 12 or 31 | GND | 0xD0 | MOSFET switch module for the load | GND | Power | Proposed | Common ground of board and measured circuit |
| 13 or 14 | 3V3 | - | INA219 current and voltage sensor | VCC | Power | Proposed | Logic supply of the sensor |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The board is powered from USB. The sensor's logic takes 3.3 V from Pin 13 or Pin 14. The measured circuit is separate - source plus, fuse, sensor VIN+, sensor VIN-, load, MOSFET switch, source minus - and shares only its ground with the board. The sensor measures on the high side, so the bus voltage is the voltage at the load. Stay below 26 V and 3.2 A, the limits of the sensor with a 0.1 ohm shunt.

## Electrical Notes

- The sensor sits in the positive wire of the measured circuit - source plus to VIN+, VIN- to the load.
- The measured circuit and the board must share ground, otherwise the bus voltage reading is meaningless and the sensor can be damaged.
- SDA and SCL need pull-ups to 3.3 V; most breakout boards carry them. Power the breakout from 3.3 V so its bus levels match the board.
- The fuse goes directly after the source's positive terminal, before the sensor.
- A 10 kOhm resistor from the MOSFET input to ground keeps the load off while the board resets.
- Use wire thick enough for the load current in the measured circuit; thin jumper wires add resistance and heat.

## Wiring Order

Wire with every supply disconnected.

1. Connect the sensor logic - VCC to Pin 13 or Pin 14, GND to Pin 12 or Pin 31, SDA to Pin 23 / GPIO21, SCL to Pin 18 / GPIO22.
2. Connect the MOSFET module - SIG to Pin 37 / GPIO26 with the pull-down, GND to the board ground.
3. With the source off, wire the measured circuit - source plus, fuse, VIN+, VIN-, load, switch, source minus.
4. Join the source minus with the board ground at the switch module.
5. Check the polarity and the voltage of the source with a multimeter before switching it on.

## Safety

- Low-voltage DC only, 26 V or less. This project must never be connected to mains voltage.
- Always keep the fuse in the measured circuit; the firmware trip does not replace it.
- Power resistors and lamps get hot. Mount test loads on a non-flammable surface.
- Use a current-limited bench supply for the first tests.
