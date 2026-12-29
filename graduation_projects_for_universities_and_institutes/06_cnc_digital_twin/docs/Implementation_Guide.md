# Implementation Guide - Three-Axis CNC Digital Twin and Motion Supervisor

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Job validation

Each line is read word by word. A word outside the supported subset, a number that cannot be read, a feed outside the limit or a target outside the envelope is an error with its line number. The job replaces the previous one only when no line has an error, so a partly valid program can never be run.

```text
accept target  if  x_min <= x <= x_max  and  y_min <= y <= y_max  and  z_min <= z <= z_max
accept feed    if  0 < F <= F_max
```

### Trapezoid speed profile

A segment of length L starts and ends at rest. The speed rises with the acceleration a to the feed v, stays there, and falls again. When the segment is too short to reach the feed the profile is a triangle with a lower peak speed.

```text
t_a = v / a,   d_a = v^2 / (2 a)
if L >= 2 d_a:  T = L / v + v / a
if L <  2 d_a:  v_peak = sqrt(a L),   T = 2 v_peak / a
```

### Position along a segment

The distance travelled after time t follows from the three phases of the profile. The planned tool point is the start point plus that share of the segment vector, so all axes move in proportion and the path is a straight line.

```text
s(t) = a t^2 / 2                      for t < t_a
s(t) = d_a + v (t - t_a)              during the cruise
s(t) = L - a (T - t)^2 / 2            during the deceleration
P(t) = P_0 + (P_1 - P_0) s(t) / L
```

### What makes a model a twin

A simulation predicts; a digital twin is kept in step with a physical machine by measurements. This baseline is the first half. It becomes a twin when the planned position is compared with a measured one (encoders or step counts with end switches) and the difference is shown and limited.

## Flowchart

```mermaid
flowchart TD
A([Power on]) --> B[Drivers disabled, start Wi-Fi and web server, state NO JOB]
B --> C[/Request from the page/]
C --> D{Job text?}
D -- Yes --> E[Check every line: words, numbers, feed, envelope]
E --> F{Any error or no move?}
F -- Yes --> G[/Answer: refused, with the reason/] --> C
F -- No --> H[Store the job, compute planned time, state READY] --> C
D -- No --> I{Run?}
I -- Yes --> J{Emergency stop pressed or no job?}
J -- Yes --> G
J -- No --> L[State RUNNING]
L --> M[Every 20 ms: advance the motion model]
M --> N{Hold, stop or emergency stop?}
N -- Hold --> O[State HOLD, position kept] --> C
N -- Stop --> P[Back to the start of the job, state READY] --> C
N -- No --> Q{Last segment finished?}
Q -- No --> M
Q -- Yes --> R[State DONE] --> C
I -- No --> C
class A start
class D,F,I,J,N,Q decision
class B,E,H,L,M,O,P,R process
class C,G io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
check(job text):
  for each line: read words G, M, X, Y, Z, F; skip comments
    unsupported word, unreadable number, feed out of range, target outside the envelope -> error with line number
    a line with X, Y or Z adds one segment (target, feed, rapid or not)
  accept only if there is no error and at least one segment

run, every 20 ms:
  time in segment += elapsed
  while the segment is finished: go to the next one; after the last one the job is DONE
  distance = trapezoid(time in segment);  position = start + (target - start) * distance / length

the page: sends the job, draws the accepted path, asks for the state five times per second
```

## Calibration

1. Set the envelope, the feed limit and the acceleration in `ENVELOPE` to the values of the machine being modelled.
2. For a later stage with motors, measure the steps per millimetre of each axis and the real acceleration, and enter them in the model.
3. Record the difference between planned and measured job time after each change.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Validator coverage | Send a set of valid and invalid jobs prepared in advance | Accepted and refused jobs against the expected result | All as expected | to be measured |
| E2 | Job time prediction | Compute the time of ten jobs by hand or with a spreadsheet from the profile equations | Difference to the firmware's planned time | Report as measured | to be measured |
| E3 | Real-time behaviour | Run a job and time it with a stopwatch | Difference between elapsed and planned time | Report as measured | to be measured |
| E4 | Web interface | Use the page on a phone and a computer during a run | Update rate, missed states, behaviour when Wi-Fi is lost | Report as observed | to be measured |
| E5 | Corner model | Compare stop-at-corner timing with a look-ahead planner in a simulation | Change of job time for jobs with many short segments | Report the difference | to be measured |
| E6 | Twin error (later stage) | Drive one real axis and measure its position | Difference between planned and measured position over time | Defined with the supervisor | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Page shows that the files are missing | Run `pio run --target uploadfs` once |
| Job refused with unsupported word | Only G0 G1 G21 G90 G91 M2 M30 with X Y Z F are accepted; remove arcs, tool and spindle words |
| Job refused outside the envelope | Compare the line's target with `ENVELOPE` in `src/main.cpp` |
| Run is refused | No job was accepted yet, or the emergency stop contact is open |
| Planned time much longer than expected | Many short segments - the model stops at every corner |
| Tool point does not move on the page | Connection lost - check the Wi-Fi network and the connection indicator |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Digital twins in manufacturing - definitions, levels of integration and the role of measured data
- Numerical control programming and the structure of G-code
- Trajectory generation - trapezoid and S-curve velocity profiles, look-ahead and corner blending
- Verification of machining programs before execution - envelope, collision and feed checks
- Embedded web servers and browser-based machine interfaces

## Limitations

- No motor, driver or machine was connected; every position shown is planned, not measured.
- The model stops at every corner, so jobs with many short segments are predicted slower than a planner with look-ahead would run them.
- Arcs, tool changes and spindle commands are refused, not simulated.
- The page was checked in a desktop browser against fixed data, not on the board.

## Future Improvements

- Generate step pulses from the same profile and drive a low-energy test frame.
- Add position feedback and show the difference between plan and measurement - the step from simulation to twin.
- Add look-ahead through corners and arc support.
- Add homing with end switches and soft limits tied to the homed position.
