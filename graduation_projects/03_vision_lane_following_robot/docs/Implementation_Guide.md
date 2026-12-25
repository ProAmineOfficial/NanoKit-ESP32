# Implementation Guide - Camera-Based Autonomous Lane-Following Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Row scan

In each of eight rows of the lower picture the darkest and brightest pixel define a threshold half way between them. From the middle column the row is searched outwards for the first pixel above the threshold on each side; these are the inner edges of the two lane lines. A row with too little contrast, with a line under the middle column, or with only one line is rejected.

```text
threshold = (min + max) / 2          row valid only if max - min >= contrast
centre_row = (x_left + x_right) / 2
```

### Offset and confidence

The lane centre is the mean of the valid row centres. It is reported relative to the picture centre in thousandths of half the picture width. The confidence is the share of rows that were valid.

```text
offset = (mean(centre_row) - W/2) * 1000 / (W/2)
confidence = 100 * valid_rows / scanned_rows
```

### Checked frame

Each result travels as one text line. The checksum is the XOR of all characters between the dollar sign and the star. The controller accepts a line only when the checksum matches and every value is inside its range, and it counts everything else as rejected.

### Steering and trust

The controller steers once per accepted frame with a PD law on the offset. It trusts the vision node only while the last accepted frame is younger than 250 ms and fewer than five frames in a row were below 50 percent confidence. Without trust the driver is put to sleep and a person must restart the robot.

```text
u = Kp * offset + Kd * (offset - offset_prev)
left = clamp(base + u)      right = clamp(base - u)
```

## Flowchart

```mermaid
flowchart TD
A([Camera node: power on]) --> B[/Take a 160 x 120 grayscale picture/]
B --> C[Scan eight rows, compute offset and confidence]
C --> D[/Send one checked frame/]
D --> B
E([NanoKit: power on]) --> F[Driver asleep, state IDLE]
F --> G{Button and trusted frames?}
G -- No --> G
G -- Yes --> H[State RUNNING]
H --> I[/Read the serial link/]
I --> J{Frame valid?}
J -- No --> K[Count as rejected]
J -- Yes --> L[Update the watch]
K --> M{Fresh and confident?}
L --> M
M -- No --> N[Stop, state STOPPED] --> G
M -- Yes --> O[PD steering on the new frame]
O --> P{Button pressed?}
P -- No --> I
P -- Yes --> F
class A,E start
class G,J,M,P decision
class C,F,H,K,L,N,O process
class B,D,I io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
camera node, forever:
  picture = newest grayscale frame
  for 8 rows between row 70 and row 110: find both lane lines or reject the row
  offset, confidence = mean of valid rows
  send "$L,sequence,offset,confidence*checksum"

NanoKit, every loop:
  read characters from UART2; on a full line: parse, check, accept or count as rejected
  trusted = a frame was accepted within 250 ms and fewer than 5 weak frames in a row
  IDLE or STOPPED: button -> RUNNING only if trusted
  RUNNING: button -> IDLE; not trusted -> STOPPED
           on each accepted frame: left, right = PD(offset); drive
```

## Calibration

1. Print the darkest and brightest pixel of one row on your track and set `MINIMUM_CONTRAST` to about half their difference.
2. Choose `FIRST_ROW` and `LAST_ROW` so that both lane lines are visible in all eight rows on a straight.
3. Measure the frames per second of the camera node; the stale limit must be at least three frame periods.
4. Tune Kp with Kd at zero at low speed, then add Kd; raise the speed only after that.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Detection on stills | Hold the camera over the lane at ten known offsets | Reported offset against measured offset | Defined with the supervisor | to be measured |
| E2 | Frame latency | Toggle an LED in view and time the report | Delay from event to frame in milliseconds | Report as measured | to be measured |
| E3 | Link integrity | Run for ten minutes with the motors on | Rejected frames per thousand | Defined with the supervisor | to be measured |
| E4 | Tracking | Follow a straight and a curve at three speeds, five runs each | Mean and largest cross-track error | Defined with the supervisor | to be measured |
| E5 | Safe stop | Cover the camera and unplug the link while driving | Time until the wheels stop | Within 0.3 s in every run | to be measured |
| E6 | Lighting | Repeat E1 under three lighting levels | Missed-lane rate | Report as measured | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Camera init failed | Ribbon cable not seated, or the supply dips when the camera starts; add the capacitor |
| Confidence stays at zero | Contrast below the limit, a lane line under the middle column, or the rows look above the road |
| Many rejected frames | Ground missing between the boards, or the link wire runs next to the motor wires |
| Robot refuses to start | No trusted frame - read `trusted`, `confidence` and `rejected` on the NanoKit monitor |
| Robot steers away from the lane | Camera mounted mirrored, or the two motors are swapped |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Lane detection - thresholding, edge detection, Hough transform, perspective mapping
- Embedded vision on microcontrollers - frame rate, memory and resolution trade-offs
- Vision-based lateral control of vehicles - look-ahead distance and delay
- Serial protocols with checksums and the design of safety watchdogs
- Compact segmentation models for small processors

## Limitations

- No bench or track results exist for this reference implementation.
- The row scan assumes two bright lines on a dark road and a lane that contains the picture centre.
- Frame rate and latency of the camera node are not measured yet, so the gains are starting values.
- The camera board is a proposed part; its pin map is not checked by the Genius generator.

## Future Improvements

- Estimate the lane with one visible line and a known lane width.
- Add a perspective transform and a look-ahead point.
- Compare the threshold scan with a compact segmentation model.
- Send a heartbeat back to the camera node and log both sides.
