# Wiring Guide - Industrial Motor Condition Monitoring

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Industrial Motor Condition Monitoring is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 23 | GPIO21 | 0x30 | I2C bus i2c0 | SDA | Bidirectional | Proposed | I2C0 data line; open-drain, needs a pull-up to 3.3 V |
| 18 | GPIO22 | 0x31 | I2C bus i2c0 | SCL | Bidirectional | Proposed | I2C0 clock line; open-drain, needs a pull-up to 3.3 V |
| 2 | GPIO34 | 0x56 | NTC 10 kOhm temperature probe | Divider middle | Input | Proposed | ADC1_CH6 on an input-only pin; works while Wi-Fi is on |
| 37 | GPIO26 | 0x8A | Advisory LED + 220 ohm resistor | Anode via 220 ohm | Output | Confirmed | Blinks on Watch and stays on for Alarm |
| 12 or 31 | GND | 0xD0 | MPU6050 accelerometer | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | NTC 10 kOhm temperature probe | Probe bottom | Power | Proposed | The probe connects the middle point to ground |
| 12 or 31 | GND | 0xD0 | Advisory LED + 220 ohm resistor | Cathode | Power | Confirmed | Return path for the LED current |
| 13 or 14 | 3V3 | - | MPU6050 accelerometer | VCC | Power | Proposed | Sensor supply |
| 13 or 14 | 3V3 | - | NTC 10 kOhm temperature probe | Resistor top | Power | Proposed | 10 kOhm from 3.3 V to the middle point |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

The board is powered from USB. The accelerometer and the thermistor divider take 3.3 V from Pin 13 or Pin 14. The motor has its own supply and no electrical connection to the board; only the sensor is mechanically fixed to the motor housing. Keep the sensor cable short, flexible and strain-relieved so the cable itself does not add vibration.

## Electrical Notes

- Fix the accelerometer board rigidly to the motor housing with screws or hard adhesive. A sensor on foam tape or hanging on its wires measures the mounting, not the motor.
- Note which axis points along the shaft and which are radial; write it in the report.
- SDA and SCL need pull-ups to 3.3 V; most breakout boards carry them. Keep the I2C cable under 30 cm at 400 kHz.
- The thermistor divider is 3.3 V - 10 kOhm - middle point - probe - ground, with the middle point on Pin 2 / GPIO34.
- The motor's supply has no connection to the board. Do not share its ground with the sensor cable.

## Wiring Order

Wire with every supply disconnected.

1. Connect the accelerometer - VCC to Pin 13 or Pin 14, GND to Pin 12 or Pin 31, SDA to Pin 23 / GPIO21, SCL to Pin 18 / GPIO22.
2. Build the thermistor divider and connect its middle point to Pin 2 / GPIO34.
3. Connect the LED - Pin 37 / GPIO26, 220 ohm, LED, ground.
4. Mount the sensor and tape the probe to the housing, then strain-relieve both cables.
5. Wire the motor to its own supply last and keep it switched off until the page shows data.

## Safety

- Use a low-voltage motor only (24 V or less) on a base that cannot tip. Guard the shaft and any unbalance mass - a mass that comes loose is a projectile.
- The monitor is advisory. It must not be the only protection of a machine or a person.
- Keep cables, hair and sleeves away from rotating parts.
- Motors get hot under load; let the housing cool before touching the probe.
