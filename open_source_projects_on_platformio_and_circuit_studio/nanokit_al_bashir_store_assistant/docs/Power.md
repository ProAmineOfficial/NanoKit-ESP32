# Power - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

**Nothing on this page was measured on the robot.** The figures of the board come from its data sheet as recorded in `registry/nanokit-esp32.yaml`. The figures of the other parts are planning values of the kind printed in their data sheets; the data sheet of the exact part you buy decides, and a measurement decides in the end.

## The one rule

The robot runs from **regulated 5 V**. The 5 V input of the board (Pin 11 or Pin 32) is not a place for a 9 V or 12 V adapter: that destroys the board.

## What the board can give and take

| Board fact (data sheet of the board) | Value |
|---|---|
| USB from a computer | 0.5 A at 5 V, about 2.5 W into the board |
| USB from a charger | 1 A at 5 V, about 5 W; the protection trips near 5.5 W and recovers by itself |
| 5 V output on Pin 11 or Pin 32 | about 1 W from a computer, about 3 W from a charger |
| 5 V input on Pin 11 or Pin 32 | an external supply runs the board with about 2.6 W |
| 3.3 V output on Pin 13 or Pin 14 | about 0.5 W from a computer, about 1 W from a charger |
| Two sources at once | USB power is disconnected automatically while an external 5 V source is present |

The firmware cannot see which source feeds the board. It does not measure a current, a voltage or the state of that switch, and no page of Web Control shows one.

## Planning values of the parts

| Part | Rail | Planning value | What makes it matter |
|---|---|---|---|
| NanoKit with Wi-Fi | 5 V in | peaks of a few hundred mA while Wi-Fi transmits | the base load of every configuration |
| SG90-class servo | 5 V | tens of mA at rest, a few hundred mA while moving, **around 0.6 to 0.8 A when blocked** | the largest peak in the robot |
| MAX98357A with a 4 Ohm speaker | 5 V | up to about 3 W on loud peaks; a few mA when silent | the second large peak |
| HC-SR04 | 5 V | about 15 mA | small |
| SSD1306 display | 3.3 V | about 10 to 25 mA, depending on how much is lit | small |
| MPU-6050 | 3.3 V | about 4 mA | small |
| DHT22 | 3.3 V | about 1.5 mA while measuring | small |
| INMP441 | 3.3 V | about 1.5 mA | small |
| Status LED | board Pins | a few mA per colour through 330 Ohm | small |

The small parts together stay well inside what the 3.3 V output gives. The servo and the amplifier do not fit: a blocked servo alone asks for more than the 5 V output of the board delivers from a computer, and about as much as it delivers from a charger. That is why they are never fed from a board Pin.

## Configuration A: USB only

For the first bring-up and for everything that neither moves nor makes sound.

- The USB cable feeds the board. The display, the motion sensor, the climate sensor, the status LED and the microphone take 3.3 V from Pin 13 or Pin 14. The ultrasonic sensor takes 5 V from Pin 11 or Pin 32.
- The servo and the amplifier are **not connected**, and the firmware is built with `AL_BASHIR_BENCH_MOTION=0` and `AL_BASHIR_BENCH_AUDIO=0`, as delivered.
- The robot then shows its face, measures, classifies the motion of its base and serves Web Control. The head angle is calculated and reported, and no pulse is sent.

## Configuration B: regulated external 5 V

For the complete robot.

```mermaid
flowchart LR
  S[Regulated 5 V supply] --> F[Fuse or current limit]
  F --> N[NanoKit: +5 V to Pin 11 or Pin 32]
  F --> V[Servo +5 V, with a capacitor next to it]
  F --> A[Amplifier Vin]
  S -. ground .-> G((One common ground: Pin 12 or Pin 31))
  N --> T[3.3 V from Pin 13 or Pin 14: display, motion sensor, climate sensor, microphone]
  N --> U[5 V from Pin 11 or Pin 32: ultrasonic sensor]
  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  class S start
  class F,N,V,A process
  class T,U,G io
```

- Positive of the supply to Pin 11 **or** Pin 32, ground to Pin 12 **or** Pin 31. These are header numbers of the board.
- The servo and the amplifier each get their own pair of wires from the supply, before the board. Only their signal wire and the common ground reach the board.
- Choose the supply for the sum of the peaks: board, a blocked servo and a loud speaker at the same moment. From the planning values above that is in the order of 2 A at 5 V. This is a planning number, not a measurement: measure with your parts and choose the next larger supply.
- A capacitor next to the servo and thick, short supply wires keep a servo start from pulling the 5 V down. A dip there resets the board: the sign is a restart, with `[BOOT]` on the Serial Monitor, at the moment the head starts to move.

## Configuration C: external 5 V with the USB cable connected

For programming and for the Serial Monitor on the complete robot. According to the board's data sheet the external input has priority and the USB power is disconnected automatically, so the cable carries data only. Do not join the positive wire of the supply and the positive of USB yourself.

## Before motion or sound is switched on

1. Measure the 5 V at the servo connector while you move the horn by hand against the servo: it must not fall below what the servo's data sheet allows, and the board must not restart.
2. Measure the current of the whole robot at rest, during a head turn and with a blocked head. Write the three numbers into the results sheet of the academic edition or into your own notes.
3. Only then build with `AL_BASHIR_BENCH_MOTION=1`, and after the same check for the amplifier with `AL_BASHIR_BENCH_AUDIO=1`.

A battery is not part of this design. The board's data sheet describes a single Li-ion cell through a charger and a 5 V boost stage into Pin 11 or Pin 32; whether such a stage can carry the peaks of the servo and the amplifier has to be shown with its own data sheet and a measurement.
