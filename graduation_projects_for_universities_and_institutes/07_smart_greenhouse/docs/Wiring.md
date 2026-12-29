# Wiring Guide - Smart Greenhouse and Irrigation System

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Smart Greenhouse and Irrigation System is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 23 | GPIO21 | 0x30 | I2C bus i2c0 | SDA | Bidirectional | Proposed | I2C0 data line; open-drain, needs a pull-up to 3.3 V |
| 18 | GPIO22 | 0x31 | I2C bus i2c0 | SCL | Bidirectional | Proposed | I2C0 clock line; open-drain, needs a pull-up to 3.3 V |
| 2 | GPIO34 | 0x56 | Capacitive soil moisture sensor | AOUT | Input | Proposed | ADC1_CH6 on an input-only pin; works while Wi-Fi is on |
| 7 | GPIO32 | 0x54 | Tank float switch | Contact 1 | Input | Proposed | Internal pull-up; LOW = water present |
| 37 | GPIO26 | 0x8A | MOSFET switch module for the pump | SIG | Output | Proposed | HIGH runs the pump; a 10 kOhm pull-down keeps it off during reset |
| 12 or 31 | GND | 0xD0 | SHT31 temperature-humidity sensor | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | Capacitive soil moisture sensor | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | Tank float switch | Contact 2 | Power | Proposed | Return of the switch |
| 12 or 31 | GND | 0xD0 | MOSFET switch module for the pump | GND | Power | Proposed | Common ground of board and pump supply |
| 13 or 14 | 3V3 | - | SHT31 temperature-humidity sensor | VIN | Power | Proposed | Sensor supply |
| 13 or 14 | 3V3 | - | Capacitive soil moisture sensor | VCC | Power | Proposed | Sensor supply |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The board is powered from USB or from a 5 V supply on Pin 11 or Pin 32. The sensors take 3.3 V from Pin 13 or Pin 14. The pump has its own fused supply and is switched on its low side by the MOSFET module; only the module's signal input and ground go to the board. Keep the pump supply ground and the board ground joined at the module.

## Electrical Notes

- The SHT31 and the probe are powered from 3.3 V. The probe output then stays inside the 0 to 3.3 V range of Pin 2 / GPIO34.
- SDA and SCL need pull-ups to 3.3 V; most breakout boards carry them.
- The float switch is wired so that it is closed while there is water. A broken wire then looks like an empty tank and blocks the pump.
- A 10 kOhm resistor from the MOSFET input to ground keeps the pump off while the board resets.
- The pump needs a diode across its terminals if the switch module has none; without it the switch-off spike can destroy the MOSFET.
- Keep the electronics above and away from the water, and let cables form a drip loop.

## Wiring Order

Wire with every supply disconnected.

1. Connect the SHT31 - VIN to Pin 13 or Pin 14, GND to Pin 12 or Pin 31, SDA to Pin 23 / GPIO21, SCL to Pin 18 / GPIO22.
2. Connect the probe - VCC to Pin 13 or Pin 14, GND, AOUT to Pin 2 / GPIO34.
3. Connect the float switch between Pin 7 / GPIO32 and ground.
4. Connect the MOSFET module - SIG to Pin 37 / GPIO26 with the pull-down, GND to the board ground.
5. Wire the pump circuit last - supply plus through the fuse to the pump, pump minus to the module, module to supply minus.

## Safety

- Use a low-voltage pump only (12 V or less). Nothing in this project may be connected to mains voltage.
- Water and electronics - mount the board in a splash-proof box outside the wet area.
- Fuse the pump supply and size the fuse for the pump, not for the supply.
- Test every interlock by hand before leaving the system unattended, and place the bed where an overflow does no damage.
