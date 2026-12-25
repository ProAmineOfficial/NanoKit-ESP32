# Implementation Guide - Ultrasonic Obstacle-Avoidance Robot with Servo Scanning

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Distance from echo time

The sensor sends a short burst of ultrasound and raises its ECHO output until the reflection returns. Sound travels to the obstacle and back, so the distance is half of the echo time multiplied by the speed of sound, which itself depends on air temperature.

```text
d [cm] = t_echo [us] * 0.0343 / 2
c [m/s] = 331.3 + 0.606 * T [deg C]   (speed of sound, for the temperature correction exercise)
```

### Median filter

Soft or slanted surfaces sometimes return no echo or a late one. The firmware keeps the last three readings and uses their middle value, which discards one wrong reading completely.

### Decision rule

The robot stops when the filtered front distance is below the stop distance. It then compares the left and right distances: both below the clear distance means blocked, otherwise it turns to the larger one. A side without an echo counts as open. Eight silent pings in a row while driving stop the robot.

```text
stop    if d_front < d_stop  or  missing >= 8
blocked if d_left < d_clear and d_right < d_clear
turn    left if d_left >= d_right, else right
```

### Servo pulse

A hobby servo reads the width of a pulse repeated every 20 ms. The firmware maps 0 to 180 degrees linearly to the pulse range of the servo and converts the pulse to a 16-bit LEDC duty value.

```text
pulse [us] = min + (max - min) * angle / 180
duty = pulse / 20000 * 65535
```

## Flowchart

```mermaid
flowchart TD
A([Power on]) --> B[Driver asleep, servo to front, state IDLE]
B --> C{Button and one valid echo seen?}
C -- No --> C
C -- Yes --> D[Drive forward]
D --> E[/Ping every 60 ms, median of three/]
E --> F{Sensor silent for 8 pings?}
F -- Yes --> K[Stop, state BLOCKED]
F -- No --> G{Front closer than 25 cm?}
G -- No --> D
G -- Yes --> H[/Stop, measure left, then right/]
H --> I{Both sides closer than 35 cm, or 5th turn in a row?}
I -- Yes --> K
I -- No --> J[Pivot to the clearer side for 450 ms]
J --> D
K --> L{Button pressed?}
L -- No --> L
L -- Yes --> B
class A start
class C,F,G,I,L decision
class B,D,J,K process
class E,H io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: driver asleep, servo to 90 degrees, state = IDLE

every loop:
  button pressed and state != IDLE -> stop, servo front, state = IDLE
  IDLE or DRIVING: every 60 ms ping, update the silent-ping counter, front = median of last three
  IDLE:     button -> DRIVING if one valid echo was seen, else refuse
  DRIVING:  silent >= 8 -> BLOCKED
            front < 25 cm -> stop, servo left, LOOK_LEFT
  LOOK_LEFT / LOOK_RIGHT: wait for the servo, take the median of three pings
  LOOK_FRONT: both sides < 35 cm, or more than 4 turns without progress -> BLOCKED
              else pivot towards the larger side, TURNING
  TURNING:  after 450 ms -> DRIVING
  BLOCKED:  motors off, wait for the button
```

## Calibration

1. Compare the printed distance with a ruler at 10, 20, 50 and 100 cm against a flat wall and note the error.
2. Measure the pulse widths at which your servo reaches its two ends and set `SERVO_MINIMUM_US` and `SERVO_MAXIMUM_US`.
3. Tune `TURN_TIME_MS` until one pivot is about 90 degrees on the floor of the course.
4. Choose the stop distance from the measured stopping distance at cruise speed, with a margin.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Ranging accuracy | Measure a flat wall at 10 to 150 cm in steps, 20 pings each | Mean error and spread per distance | Defined with the supervisor | to be measured |
| E2 | Surface and angle | Repeat E1 at 50 cm with cardboard, fabric and a 45 degree plate | Rate of missing echoes | Report as measured | to be measured |
| E3 | Stopping distance | Drive at cruise speed towards a wall, 10 runs | Remaining clearance after the stop | No contact in any run | to be measured |
| E4 | Course run | Complete a fixed course with at least six obstacles, 10 runs | Collisions, completion time, number of scans | Defined with the supervisor | to be measured |
| E5 | Thresholds | Repeat E4 with a fixed and with a speed-dependent stop distance | Change of collisions and time | Report the difference with its spread | to be measured |
| E6 | Silent sensor | Unplug ECHO while driving | Time until the robot stops | Stops within 1 s | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Robot refuses to start | No valid echo yet: check the divider, the 5 V supply of the sensor and TRIG |
| Distance always 0 or missing | ECHO not reaching Pin 2, or the divider resistors are swapped |
| Servo jitters or the board resets when it moves | Servo supply too weak or taken from a board pin; feed it from the regulator |
| Robot turns the wrong way | Swap the two motors or the wires of one motor; check the servo is mounted with 90 degrees facing forward |
| Stops in open space | Many missing echoes: the sensor points at the floor or the ceiling, or the course is larger than its range |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Ultrasonic time-of-flight ranging - beam width, specular reflection, temperature dependence
- Reactive navigation and obstacle avoidance for mobile robots (bug algorithms, potential fields, vector field histogram)
- Filtering of range measurements - median, moving average, outlier rejection
- Finite state machines as controllers in embedded systems

## Limitations

- No bench or course results exist for this reference implementation.
- The pivot is timed, so the turning angle changes with battery voltage and floor friction.
- One narrow beam sees only what is directly ahead; low, thin or sound-absorbing objects are missed.
- Ranging blocks the loop for up to 25 ms per ping.

## Future Improvements

- Add wheel encoders or an IMU and turn by a measured angle.
- Make the stop distance depend on the speed.
- Sweep the servo continuously and build a polar distance map.
- Add bumper switches as a last line of defence.
