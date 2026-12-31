# Mechanical design

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

`head_bracket.scad` is the editable source of two printed parts, written for [OpenSCAD](https://openscad.org/):

| Part | What it does |
|---|---|
| `head_bracket()` | Sits on the horn of the pan servo and carries the face display, the HC-SR04 and the status LED, so the three always turn together |
| `base_servo_mount()` | Holds the servo body in the fixed base |

**Status: proposed.** The dimensions are starting values from the usual drawings of an SG90-class servo, a 0.96 inch SSD1306 module and an HC-SR04. None was measured on a real part, nothing was printed, and the file was not rendered when it was written, because OpenSCAD was not available. Treat it as a first draft to open, check and correct.

## Before printing

1. Measure your own servo, horn, display module and ultrasonic sensor with a calliper and replace the values in the first block of the file. Modules with the same name differ by a millimetre or two between makers.
2. Render each part (`part = "head"` or `"base"`) and look at it.
3. Print the horn pocket and one transducer opening alone first, and adjust `clearance` for your printer.
4. Fit the bracket on the horn with the servo at its centre position (1.5 ms pulse), so that -45 and +45 degrees are equally far from the cable and from the base.

## What the firmware assumes

- The head turns by no more than 45 degrees to each side until the real free travel was measured. The firmware never sweeps to find the end stops.
- The cable to the head (I2C, TRIG, ECHO, three LED lines, 5 V, 3.3 V, ground) leaves near the axis with a slack loop, so it is not pulled at either end of the travel.
- The motion sensor is screwed to the base, never to the bracket.

The base itself (the housing for the board, the speaker and the switches) is not designed yet.
