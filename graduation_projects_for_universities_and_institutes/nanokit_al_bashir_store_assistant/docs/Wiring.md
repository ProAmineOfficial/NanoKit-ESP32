# Wiring Guide - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Connection Table

<!-- GENIUS:CONNECTION_TABLE:START -->
![Circuit view: how Al-Bashir Store Assistant Robot - Academic Edition is wired to NanoKit Integrated ESP32](../images/circuit-view.svg)

*Animated circuit view generated from [`nanokit.yaml`](../nanokit.yaml): every wire runs from a NanoKit Pin to a component pin. [Open it full size](../images/circuit-view.svg).*

| NanoKit Pin | GPIO | VR Address | Component | Component Pin | Direction | Status | Description |
|---:|---|---|---|---|---|---|---|
| 23 | GPIO21 | 0x30 | I2C bus i2c0 | SDA | Bidirectional | Proposed | I2C0 data; shared by the face display in the head and the IMU in the base |
| 18 | GPIO22 | 0x31 | I2C bus i2c0 | SCL | Bidirectional | Proposed | I2C0 clock; the cable to the head must stay short and flexible |
| 38 | GPIO18 | 0x16 | I2S bus i2s0 | BCLK | Output | Proposed | Bit clock, shared by the microphone and the amplifier |
| 16 | GPIO19 | 0x15 | I2S bus i2s0 | WS | Output | Proposed | Word select, shared by the microphone and the amplifier |
| 37 | GPIO26 | 0x8A | SG90-class pan servo (head) | Signal | Output | Proposed | 50 Hz pulse; 1.5 ms is the centre |
| 3 | GPIO25 | 0x71 | RGB status LED + resistors (head) | Red | Output | Proposed | Red part through its resistor |
| 20 | GPIO33 | 0x83 | RGB status LED + resistors (head) | Green | Output | Proposed | Green part through its resistor |
| 7 | GPIO32 | 0x54 | RGB status LED + resistors (head) | Blue | Output | Proposed | Blue part through its resistor |
| 10 | GPIO4 | 0x81 | HC-SR04 + ECHO divider (head) | TRIG | Output | Proposed | A 10 microsecond pulse starts one measurement |
| 2 | GPIO34 | 0x56 | HC-SR04 + ECHO divider (head) | ECHO | Input | Proposed | 5 V echo pulse reduced by a 1 kOhm / 2 kOhm divider |
| 19 | GPIO27 | 0x82 | DHT22 climate + pull-up (base) | DATA | Bidirectional | Proposed | One-wire data with a 10 kOhm pull-up to 3.3 V |
| 6 | GPIO35 | 0x80 | INMP441 I2S microphone (base) | SD | Input | Proposed | Serial data from the microphone |
| 24 | GPIO23 | 0x14 | MAX98357A amp + speaker (base) | DIN | Output | Proposed | Serial data to the amplifier |
| 5 | GPIO36 | 0x50 | Talk button + pull-up (base) | Leg 1 | Input | Proposed | 10 kOhm to 3.3 V keeps it HIGH; pressing reads LOW |
| 4 | GPIO39 | 0x53 | Mic mute switch + pull-up (base) | Middle leg | Input | Proposed | 10 kOhm to 3.3 V keeps it HIGH; the muted position reads LOW |
| 17 | GPIO2 | 0xC0 | Onboard LED | LED | Output | Proposed | The LED soldered on the board |
| 12 or 31 | GND | 0xD0 | SG90-class pan servo (head) | GND | Power | Proposed | Servo ground joins the common ground at the supply |
| 12 or 31 | GND | 0xD0 | RGB status LED + resistors (head) | Cathode | Power | Proposed | Common cathode to ground |
| 12 or 31 | GND | 0xD0 | HC-SR04 + ECHO divider (head) | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | DHT22 climate + pull-up (base) | GND | Power | Proposed | Sensor ground |
| 12 or 31 | GND | 0xD0 | INMP441 I2S microphone (base) | L/R | Power | Proposed | Selects the left channel |
| 12 or 31 | GND | 0xD0 | MAX98357A amp + speaker (base) | GND | Power | Proposed | Amplifier ground |
| 12 or 31 | GND | 0xD0 | Talk button + pull-up (base) | Leg 2 | Power | Proposed | Other side of the button |
| 12 or 31 | GND | 0xD0 | Mic mute switch + pull-up (base) | Outer leg | Power | Proposed | The muted position connects the Pin to ground |
| 12 or 31 | GND | 0xD0 | Regulated 5 V supply (external) | GND | Power | Proposed | Common ground of the board and of every part |
| 13 or 14 | 3V3 | - | DHT22 climate + pull-up (base) | VCC | Power | Proposed | Sensor supply |
| 11 or 32 | 5V | - | HC-SR04 + ECHO divider (head) | VCC | Power | Proposed | Sensor supply |
| 11 or 32 | 5V | - | MAX98357A amp + speaker (base) | Vin | Power | Proposed | Amplifier supply |
| 11 or 32 | 5V | - | Regulated 5 V supply (external) | 5V out | Power | Proposed | Into NanoKit +5V_IN/OUT |
<!-- GENIUS:CONNECTION_TABLE:END -->

## Power

For the first tests the board is powered from USB and neither the servo nor the amplifier is connected: the delivered firmware sends no servo pulse and plays no sound. The complete robot runs from a regulated 5 V supply on Pin 11 or Pin 32 with ground on Pin 12 or Pin 31. The servo and the amplifier take their current from that supply with their own wires, never from a board Pin, and all grounds meet at one point. Never connect 9 V or 12 V to the 5 V input. The supply is selected from measured current; the open-source project gives planning values only.

## Electrical Notes

- Every connection is proposed. The pin table below is validated against the board registry, not against a built robot.
- The ultrasonic sensor runs from 5 V and answers with 5 V. ECHO reaches Pin 2 / GPIO34 only through the 1 kOhm / 2 kOhm divider. Measure the divider first.
- The servo and the amplifier are fed from the regulated 5 V supply with their own wires. Only their signal wire and the common ground reach the board.
- The display on the head and the motion sensor on the base share I2C on Pin 23 / GPIO21 (SDA) and Pin 18 / GPIO22 (SCL). Give the head's cable a slack loop at the axis.
- The talk button (Pin 5 / GPIO36) and the mute switch (Pin 4 / GPIO39) are on input-only Pins without internal pull-ups. Each needs its 10 kOhm resistor to 3.3 V.
- The motion sensor is screwed to the rigid base, never to the head.

## Wiring Order

Wire with every supply disconnected.

1. Ground first, then the motion sensor and the display on I2C, then the climate sensor with its pull-up.
2. The talk button and the mute switch with their pull-ups, then the status LED with its three resistors.
3. The ultrasonic sensor last of the small parts, after its divider was measured below 3.4 V.
4. Stop and run the restricted bring-up on USB power alone.
5. Connect the servo, with its horn removed, only after the regulated supply was measured under load; then the amplifier, the speaker and the microphone.

## Safety

- The robot runs from regulated 5 V only. Never connect 9 V or 12 V to the 5 V input.
- Disconnect the supply and the USB cable before every change of wiring.
- Keep motion switched off in the firmware until the supply was measured with the real servo, and fit the head only after the servo was centred.
- The head moves slowly and inside 45 degrees each side. Leave no gap between head and base that closes on a finger, and do not widen the limits before the free travel was measured.
- The robot is not a fire detector, an earthquake sensor or an alarm. Do not present it as one in a report or a demonstration.
- Tell people that a microphone is present, show them the mute switch, and record nothing of them for an experiment without their consent and the approval your institution requires.
- Use invented products for every demonstration and every published figure. A real shop's list, notices and passwords do not belong in a thesis or in a repository.
