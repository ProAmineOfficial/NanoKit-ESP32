# Safety - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

The robot is a low-voltage device on a counter, in reach of customers and children. This page says what can go wrong, what the firmware does about it, and what only the person who builds it can do. **None of the protections below was tested on hardware.**

## Who may build it

Anyone who can wire a breadboard at 5 V. No part of the robot touches mains voltage: the 5 V supply is a finished, certified adapter, and it is never opened.

## Electricity

| Risk | What to do |
|---|---|
| 9 V or 12 V on the 5 V input | Never. It destroys the board. Use a regulated 5 V supply only |
| 5 V on a board Pin | The ultrasonic sensor's ECHO goes through the 1 kOhm / 2 kOhm divider. Measure the divider before connecting it |
| A servo or amplifier fed from a board Pin | Never. They take their current from the supply with their own wires |
| A short circuit while wiring | Disconnect the supply and the USB cable before every change. Use a fused or current-limited supply |
| A supply that is too small | The board restarts when the head starts to move. Measure as [Power](Power.md) describes before motion is switched on |

## The moving head

| Risk | What the firmware does | What you do |
|---|---|---|
| A finger between head and base, a pulled cable | Speed is limited to 60 degrees per second and acceleration to 180 degrees per second squared; the travel is limited to 45 degrees each side | Leave no gap that closes on a finger; give the cable a slack loop |
| The head driven into an end stop | It never sweeps to find the ends, and starts centred | Mount the bracket at the centre position; measure the free travel before widening the limits in the code |
| The head moving on a leaning base | The head holds still while the base leans; after a lean of more than 25 degrees it waits for the owner's confirmation | Stand the robot on a level, non-slip surface |
| Motion with an unchecked supply | The delivered build sends no pulse at all (`AL_BASHIR_BENCH_MOTION=0`) | Switch it on only after the measurements in [Bring-up](Bring_Up.md) |
| A robot that tries to balance itself | It never moves the servo to compensate a lean | - |

The owner can stop all motion at any time from the device page ("إيقاف الحركة"). That switch is software: unplug the servo for mechanical work.

## What the robot says and does not say

The robot has one sensor of each kind on one counter. It reports what that sensor measured, and nothing beyond it.

| It measures | It may say | It never says |
|---|---|---|
| A distance in front of the head | Someone is near | Who it is; how they feel; what they intend |
| Lean and rotation of its base | "I am leaning", "I am being turned", "I stand well again" | Why |
| Lasting vibration of its base | To the owner only: "vibration at the base, cause unknown, please check" | "Earthquake", "leave the building", anything to the public |
| Air temperature near it | Shows a warm face; tells the owner that the air stayed warm | "Fire". A DHT22 is not a fire detector and this robot is not an alarm |
| Presence while the shop is closed | To the owner only: "movement in front of the robot after closing, please check" | "Thief", "intruder", a description of a person. It calls nobody |

It never orders stock, never calls an emergency service and never unlocks or switches anything.

## Sound

The delivered build plays nothing. With sound switched on, keep the amplifier's gain low at first: a small speaker in a closed box is loud at close range, and it shakes the base, which is why the firmware marks vibration during its own speech as its own.

## Children

Small parts, a moving head and a cable. Do not leave the open robot unattended where children can reach it.

## What software cannot protect

A wrong wire, a missing divider, a supply of the wrong voltage, a bracket that jams, a housing that pinches. Check these by eye and with a meter. A passing test on a computer says nothing about them.
