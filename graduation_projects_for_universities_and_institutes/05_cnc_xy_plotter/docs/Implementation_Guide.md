# Implementation Guide - Two-Axis CNC Pen Plotter

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Steps per millimetre

A stepper with 200 full steps per revolution and a driver set to 16 microsteps makes 3200 microsteps per revolution. With a GT2 belt and a 20-tooth pulley one revolution moves 40 mm, which gives 80 steps per millimetre. Measure the real value by drawing a long line and correcting the constant.

```text
steps_per_mm = motor_steps * microsteps / (belt_pitch * pulley_teeth)
             = 200 * 16 / (2 mm * 20) = 80
```

### Straight-line interpolation

In step space the segment has dx and dy steps. The longer axis steps on every tick; an integer error term decides when the shorter axis steps too. Only additions and comparisons are needed, and both axes end exactly on the target.

```text
error = total / 2;  each tick:  error -= short;  if error < 0: step short axis, error += total
```

### Feed along the path

The feed is a speed along the real path. For a diagonal segment each axis moves slower than the path, so the step rate of the longer axis is scaled by the ratio of its steps to the path length.

```text
rate_long = F/60 * steps_per_mm * total / sqrt(dx^2 + dy^2)
```

### Trapezoid ramp

A stepper cannot jump to full speed. Each segment starts at a low step rate, accelerates with constant acceleration until the cruise rate, and decelerates the same way before its end.

```text
rate(n) = min( cruise, sqrt(start^2 + 2 * a * n) ),   n = steps from the nearer end
interval = 1 / rate(n)
```

## Flowchart

```mermaid
flowchart TD
A([Power on]) --> B[Motors released, pen up, not homed]
B --> C[/Read one line from the serial port/]
C --> D{Line valid and supported?}
D -- No --> E[/Answer error with its number/] --> C
D -- Yes --> F{Command}
F -- G28 --> G[Home X then Y, back off, position = 0]
F -- Move --> H{Homed and target inside the limits?}
F -- Pen or motors --> I[Set pen or motors]
H -- No --> E
H -- Yes --> J[Plan the line, run the steps with the ramp]
J --> K{Stop character or end switch?}
K -- Yes --> L[Alarm: pen up, motors released, not homed]
K -- No --> M[/Answer ok/]
G --> M
I --> M
L --> C
M --> C
class A start
class D,F,H,K decision
class B,G,I,J,L process
class C,E,M io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: ENABLE high (motors released), pen up, homed = false

on each complete line:
  parse words; unknown word, missing number or feed outside limits -> error
  G28:   pen up; for X then Y: step towards the switch until it opens, back off 2 mm; position = 0; homed
  move:  refuse if not homed; target = absolute or current + relative; refuse outside 0..max
         G0 lifts the pen first
         plan = Bresenham(current steps, target steps)
         for each step: wait interval(ramp), pulse the long axis, pulse the short axis when the error says so
                        every 64 steps: '!' received or a switch open -> alarm
  alarm: pen up, motors released, homed = false
  answer ok or error:<n>
```

## Calibration

1. Draw a 150 mm line, measure it, and correct `stepsPerMm` by the ratio of commanded to measured length.
2. Draw a square and both diagonals; equal diagonals mean the axes are perpendicular.
3. Find the highest feed and acceleration at which ten rectangles in a row end on their start point, then use about half of it.
4. Set `PEN_UP_DEG` and `PEN_DOWN_DEG` so the pen clears the paper by 2 mm and presses lightly when down.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Position accuracy | Draw lines of 10 to 150 mm along X, Y and the diagonal | Length error per commanded length | Defined with the supervisor | to be measured |
| E2 | Repeatability | Home, mark a point, repeat 20 times | Spread of the marks in millimetres | Defined with the supervisor | to be measured |
| E3 | Straightness | Draw 150 mm lines at five angles | Largest deviation from a ruler line | Defined with the supervisor | to be measured |
| E4 | Lost steps | Draw 50 rectangles and return to the start at rising feed | Feed at which the end point drifts | Report as measured | to be measured |
| E5 | Speed profile | Repeat E4 with the ramp and with a constant step rate | Change of the highest usable feed | Report the difference | to be measured |
| E6 | Fault reaction | Send '!', press a switch and open a switch wire during a move | Reaction and stop distance | Motors released in every case | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Motor hums but does not turn | Coil pairs mixed up, or the current limit is too low |
| Axis runs away from its switch when homing | Change the DIR polarity constant of that axis |
| Homing fails at once | The switch reads pressed - it must be closed to ground when not pressed |
| Lines are stepped or too short | Microstep setting does not match `stepsPerMm` |
| Position drifts after fast moves | Lost steps - lower feed or acceleration, or raise the current limit |
| Board resets when the servo moves | Servo supply taken from a board pin; feed it from the regulator |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Stepper motors and chopper drivers - torque against speed, microstepping, resonance
- Digital differential analysers and Bresenham interpolation in machine tools
- Motion profiles - trapezoid, S-curve, jerk limitation and look-ahead
- G-code (ISO 6983 / RS-274) and the structure of open CNC controllers
- Kinematics of Cartesian and CoreXY machines

## Limitations

- No bench or machine results exist for this reference implementation.
- Every segment starts and ends at the start rate, so drawings with many short segments are slow.
- The step timing is a busy loop; it blocks the controller during a move.
- Steps per millimetre, travel and angles in the source are starting values for one common frame.

## Future Improvements

- Add look-ahead so the speed is kept through shallow corners.
- Generate the steps from a hardware timer interrupt.
- Add arcs (G2, G3) and a small file sender with flow control.
- Compare trapezoid and S-curve profiles on the same drawing.
