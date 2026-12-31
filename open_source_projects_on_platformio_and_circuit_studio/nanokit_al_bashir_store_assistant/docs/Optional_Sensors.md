# Optional Sensors - weighed, not built

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Extensions that were considered for Al-Bashir. **None is implemented, bought or tested.** Each entry says what it would add, what it would cost in Pins, power and privacy, and what stands in the way.

| Sensor | What it would add | Pins and power | Privacy | Verdict for now |
|---|---|---|---|---|
| Doorway radar, LD2450 class (24 GHz, serial) | Presence and movement in a wider area than the ultrasonic cone; a basis for counting entries | The second serial port: Pin 39 / GPIO17 and Pin 40 / GPIO16, kept free; 5 V; its serial level must be checked against 3.3 V | Sees positions, not persons. A count of entries is still data about customers | Deferred. A count needs a tested rule for two people side by side and for people who turn back; without that it would be a wrong number that looks exact |
| Time-of-flight sensor, VL53L1X class | A narrower, faster distance than ultrasound | I2C, shares the bus; 3.3 V | A distance only | A good replacement candidate for the HC-SR04 once the head works; needs its own driver and the same "unknown is not zero" rule |
| Second ultrasonic sensor at the door | A simple "someone passed" signal | Two more Pins and another divider | A passage, not a person | Deferred with the radar: the same counting problem |
| Light sensor, BH1750 class | Dim the display and the LED at night | I2C; 3.3 V | None | Small and safe; add when the housing exists |
| Current sensor, INA219 class | A real number for the robot's current | I2C; in the 5 V line | None | Useful for the power measurements of [Bring-up](Bring_Up.md); would let the page show a measured current where today it shows none |
| Camera | Recognising products or people | Many Pins; high power | **High.** Images of customers | Not planned. It contradicts the robot's promise that it knows a distance and nothing about who stands there |
| Smoke or gas sensor | An alarm | A Pin; a heated element | None | Not planned. A shop robot must not be mistaken for a certified alarm; the DHT22 reading is named "warm air" for the same reason |

## Counting entries

The brief asked about counting people who enter. The robot's own sensor cannot do that: it looks where the head looks and sees one cone. The firmware therefore counts **greetings**, says so on the page, and does not call that number customers. A true entry count needs a sensor at the door and a counting rule that was tested with real traffic. Until both exist, the honest state is "not implemented".
