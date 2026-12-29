# Implementation Guide - Line-Following Mobile Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Sensor normalisation

Each sensor has its own offset and gain, so raw readings cannot be compared directly. During calibration the firmware records the smallest and largest raw value of every sensor and afterwards scales each reading to the range 0 (floor) to 1000 (line).

```text
n_i = 1000 * (raw_i - min_i) / (max_i - min_i),   clamped to 0..1000
```

### Line position

The position is the weighted average of the sensor indices, shifted so that zero means the line is under the centre sensor. When no sensor sees the line, the estimate saturates to the side where the line was seen last.

```text
p = (sum_i n_i * 1000 * i) / (sum_i n_i) - 2000,   i = 0..4,   p in -2000..+2000
```

### PD steering

The error is the position itself, because the target is zero. The derivative term uses the change of the error between two control steps of 5 ms. The correction is added to one wheel and subtracted from the other, and both results are clamped.

```text
u = Kp * e + Kd * (e - e_prev)
left = clamp(base + u, 0, max)      right = clamp(base - u, 0, max)
```

## Flowchart

```mermaid
flowchart TD
A([Power on]) --> B[Driver in standby, state IDLE]
B --> C{Button pressed?}
C -- No --> C
C -- Yes --> D[/Record min and max of each sensor for 5 s/]
D --> E{Every sensor span large enough?}
E -- No --> F[State FAULT] --> C
E -- Yes --> G[State READY]
G --> H{Button pressed?}
H -- No --> H
H -- Yes --> I[Wake driver, state RUNNING]
I --> J[/Read and normalise five sensors/]
J --> K{Line seen?}
K -- Yes --> L[PD steering, set both speeds]
K -- No --> M{Lost longer than 0.8 s?}
M -- No --> N[Pivot slowly towards the last side]
M -- Yes --> F
L --> O{Button pressed?}
N --> O
O -- No --> J
O -- Yes --> B
class A start
class C,E,H,K,M,O decision
class B,F,G,I,L,N process
class D,J io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: driver standby LOW, PWM 20 kHz, state = IDLE

every loop:
  read serial commands, update LED, read button
  IDLE or FAULT: button -> reset calibration, state = CALIBRATING
  CALIBRATING:   update min/max; after 5 s -> READY if every span >= 400, else FAULT
  READY:         button -> wake driver, state = RUNNING
  RUNNING:       button -> stop, state = IDLE
                 every 5 ms:
                   normalise readings; position = weighted average - 2000
                   if line seen: left, right = PD(position)
                   else if lost > 0.8 s: stop, state = FAULT
                   else: pivot towards the last side at search speed
```

## Calibration

1. Print the raw readings with the robot on the floor and on the line; the two values of each sensor must differ by at least 400 counts.
2. Adjust the sensor height until all five spans are similar.
3. Run the built-in calibration and repeat it whenever the floor or the lighting changes.
4. Tune Kp with Kd at zero until the robot follows a straight line with a small steady oscillation, then raise Kd until the oscillation dies out.
5. Raise the base speed in small steps and repeat the tuning.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Sensor span | Record raw values of each sensor on floor and on line, 20 samples each | Span and noise in ADC counts | Span of at least 400 counts on every sensor | to be measured |
| E2 | Straight tracking | Follow a 2 m straight line at three base speeds | Mean absolute position error | Defined with the supervisor | to be measured |
| E3 | Curve tracking | Follow curves of three radii at one base speed | Largest position error and whether the line is kept | Defined with the supervisor | to be measured |
| E4 | P against PD | Repeat E2 and E3 with Kd at zero and with the tuned Kd | Change of mean error and of lap time | Report the difference with its spread | to be measured |
| E5 | Lost-line recovery | Interrupt the line with gaps of increasing length | Recovery rate and stop time | Robot stops within 1 s when the gap is too long | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| FAULT right after calibration | One sensor did not see both floor and line; lower the array or sweep wider |
| Robot turns away from the line | Swap the wires of one motor, or the order of the sensor outputs is reversed |
| One wheel never turns | Check STBY is HIGH while RUNNING and that VM has battery voltage |
| Strong oscillation on a straight line | Lower Kp or raise Kd; check that the array is centred |
| Readings jump when the motors start | Common ground missing or motor wires too close to the sensor cable |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Reflective optical sensors and how surface, distance and ambient light change their reading
- PID control of differential-drive mobile robots and methods for tuning the gains
- Line-following strategies in robot competitions - sensor count, geometry and look-ahead
- Sampling period, derivative noise and filtering in digital controllers

## Limitations

- No bench or track results exist for this reference implementation.
- Speed is set by PWM duty only, so it changes with battery voltage and floor friction.
- The position estimate assumes one line; junctions and crossings confuse it.
- The motor driver, sensor array and regulator are proposed parts until measured.

## Future Improvements

- Add wheel encoders and close a speed loop under the steering loop.
- Log position error over Wi-Fi and plot it live.
- Adapt the base speed to the curvature seen by the outer sensors.
- Handle junctions with a rule set or a small state machine.
