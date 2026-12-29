# Implementation Guide - Autonomous Maze-Mapping and Navigation Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Odometry in cells

Each encoder gives a fixed number of ticks per wheel revolution. The firmware converts a distance to a tick target and drives until the mean of both counters reaches it. A proportional correction on the difference of the two counters keeps the wheels in step, so the robot drives straight and pivots on the spot.

```text
ticks_per_mm = ticks_per_revolution / (pi * wheel_diameter)
target = distance_mm * ticks_per_mm
correction = K * (ticks_left - ticks_right)
```

### Wall map

Every cell stores four wall bits and four known bits. A wall belongs to two cells, so each observation is written on both sides. The outer border is known from the start; inner sides count as open until seen.

### Flood fill

A breadth-first search starts at the target cell and labels every cell with its number of steps to the target, passing only through sides without a known wall. The robot then enters the open neighbour whose label is one smaller, preferring its current heading. New walls change the labels on the next step, so the route repairs itself while the robot explores.

```text
d(target) = 0
d(n) = d(c) + 1   for every unlabelled neighbour n of c with no known wall between c and n
next = neighbour with d = d(here) - 1
```

### Uncertain pose

The map is only useful while the robot knows its cell. No encoder tick for 0.7 s during a move, or a move longer than 6 s, means a blocked or slipping wheel; the robot stops and reports the cell where it happened instead of continuing with a wrong position.

## Flowchart

```mermaid
flowchart TD
A([Power on]) --> B[Driver asleep, empty map, state IDLE]
B --> C{Button pressed?}
C -- No --> C
C -- Yes --> D[/Ping front, left and right, two of three/]
D --> E[Write the walls of this cell into the map]
E --> F{Target cell reached?}
F -- Yes --> G[/Print the map, wait for the button/]
G --> H{Was the target the goal?}
H -- Yes --> D
H -- No --> B
F -- No --> I[Flood fill from the target]
I --> J{Open neighbour one step closer?}
J -- No --> K[Stop, state FAULT] --> C
J -- Yes --> L[Quarter turns to face it, then one cell forward]
L --> M{Stall, timeout or button?}
M -- Yes --> K
M -- No --> N[Update cell and heading] --> D
class A start
class C,F,H,J,M decision
class B,E,I,K,L,N process
class D,G io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: driver asleep, encoder interrupts on, map = border only, pose = (0,0) north

step_towards(target):
  walls = two-of-three pings front, left, right; write them into the map on both sides
  if pose is target: return reached
  distance = flood_fill(map, target)
  side = open neighbour with distance one smaller (current heading first)
  if none: FAULT "no open route"
  pivot by quarter turns until facing side      (stall or timeout -> FAULT)
  drive CELL_MM forward, wheels kept in step    (stall or timeout -> FAULT)
  pose = neighbouring cell

loop: IDLE -> button -> step_towards(goal) until reached -> print map
      button -> step_towards(start) until reached -> print map -> IDLE
```

## Calibration

1. Measure ticks per millimetre over 500 mm, three times, and use the mean.
2. Tune the quarter-turn ticks until four consecutive turns return to the starting heading within a few degrees.
3. In a cell with and without each wall, print the three distances and place `WALL_DISTANCE_CM` half way between them.
4. Raise the speed only after ten cells in a row end within the cell.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Straight odometry | Drive 5 cells in a corridor, 10 runs | End position error in millimetres | Defined with the supervisor | to be measured |
| E2 | Turn accuracy | Four quarter turns each way, 10 runs | Remaining heading error in degrees | Defined with the supervisor | to be measured |
| E3 | Wall detection | Record three readings in 20 cells with known walls | False and missed walls | No wrong wall in the recorded map | to be measured |
| E4 | Exploration | Explore three mazes from start to goal | Cells entered, time, collisions | Goal reached without a FAULT | to be measured |
| E5 | Second run | Repeat each maze with the recorded map | Path length against the shortest route | Report as measured | to be measured |
| E6 | Strategy | Repeat E4 with left-wall following | Change of cells entered and failures | Report the difference with its spread | to be measured |
| E7 | Stall | Block one wheel during a move | Time until the robot stops | Within 1 s | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Counters do not change | Encoder supply or channel A wiring; print the tick counters with the wheels turned by hand |
| Robot curves on a straight move | Channel B swapped on one encoder, or the heading gain is too small |
| Walls appear where there are none | Wall distance too large, or the side sensors see the floor |
| FAULT move failed at once | Stall timeout shorter than the start-up of your motors; raise the speed slightly |
| Robot drifts out of the cell grid after many cells | No position correction exists in this version; recalibrate the tick constants |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Maze-solving algorithms - wall following, flood fill, A-star, and their use in micromouse contests
- Odometry of differential-drive robots and its systematic and random errors
- Occupancy grids and mapping with sparse range sensors
- Planning under incomplete information (optimistic planning, replanning)

## Limitations

- No bench or maze results exist for this reference implementation.
- The tick constants in the source are starting values, not measurements.
- Position errors add up because nothing corrects the pose from the walls.
- Ultrasonic sensors have a wide beam; in narrow cells they may see a neighbouring wall.

## Future Improvements

- Centre the robot between side walls and square it against a front wall.
- Add a gyroscope for turns.
- Save the map in flash and run the known shortest route at higher speed.
- Replace the sensors with time-of-flight modules and compare the maps.
