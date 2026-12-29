# Safety - Smart Home Touch and Web Control

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar**

This project switches mains voltage. Read this page before anything is connected to 220 V.

## Mains rules

- **Mains wiring is work for a qualified person.** If you are a student, do the low-voltage side yourself and have the mains side made and checked by someone who is qualified. Local electrical regulations apply.
- Disconnect the supply before touching anything, and check that it is disconnected.
- Never build the mains side on a breadboard or with jumper wires. Use wire of the right cross-section, terminal blocks and strain relief.
- Put the relay module in a closed, non-conductive enclosure. The underside of a relay module carries mains on bare solder joints.
- Fit a fuse or circuit breaker rated for the load in the live conductor, before the relay.
- Switch the **live** conductor. Neutral and protective earth go straight to the load.
- Keep mains wires away from the NanoKit, the touch wires and the USB cable. The only link between the two sides is the relay.
- A coin is a touch pad because it is connected to nothing but one low-voltage wire. Never mount the pads on or near mains parts.

## What a relay module can switch

The relays on the module used in the original build are marked 10 A 250 V AC. That figure is for a resistive load and for the relay contact alone; the tracks and terminals of a module are the weaker part.

| Load | How to connect it |
|---|---|
| Lamp, TV | Through the relay contact (COM and NO), within the rating of the module |
| Oven, heater | Through a **contactor** or power relay rated for the heating current. The module switches only the coil of the contactor |
| Air conditioner | Through a **contactor** rated for motor loads, or leave the unit on its own controller. A compressor draws several times its running current when it starts, and it must not be switched on and off quickly |

Switching off the supply of a TV or an air conditioner is not the same as pressing its remote control. Check that the appliance accepts it.

## What the firmware does for safety

- Every relay output is set to off first thing at start-up, so all loads are off after a reset or a power cut. They stay off until someone switches them on again.
- The relay module is used in high-level trigger mode, so a relay needs a HIGH from the board. While the ESP32 resets or is being programmed its pins drive nothing, and the relays stay off.
- The oven channel switches itself off after 60 minutes. Change `OVEN_AUTO_OFF_MS` in `src/main.cpp` to suit the appliance; do not remove it.
- Holding any pad for three seconds, or the "All off" button on the page, switches everything off.
- Only `POST` requests can switch a load.

## What the firmware cannot do

- It cannot know whether a load is safe to switch on. Nobody should be able to start an oven that has something on or in it from another room; that is a question of where the appliance is and who has the Wi-Fi password, not of code.
- It has no login. Change the access-point password before real use, and never expose the board to the internet.
- A relay can weld its contacts shut. The firmware would then report "off" while the load is on. For a heating load, an independent thermal cut-out on the appliance is the real protection.
- If the board loses power, the loads switch off; if only Wi-Fi is lost, the loads keep their state and the touch pads keep working.

## Order of work

1. Low-voltage side only: board, pads, relay module. Run the tests in [Implementation_Guide.md](Implementation_Guide.md).
2. Mains side with a single lamp on one channel, built and checked by a qualified person.
3. Other loads, each through the right switching device.
