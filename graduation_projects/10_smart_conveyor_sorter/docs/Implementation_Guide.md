# Implementation Guide - Smart Conveyor and Automatic Object Sorting System

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Colour shares

The sensor returns red, green, blue and clear counts that all rise with the amount of light. Dividing each colour by their sum gives three shares that describe the colour and change little with brightness or with the height of the object. A reading with too little light is not classified.

```text
r = R / (R + G + B),   g = G / (R + G + B),   b = B / (R + G + B)
```

### Nearest reference with rejection

Each learned colour is one point in the space of the three shares. A new object belongs to the nearest reference only if that distance is small and clearly smaller than the distance to the second nearest. Otherwise it is rejected, because a wrong bin is worse than the reject bin.

```text
d_k = sqrt( (r - r_k)^2 + (g - g_k)^2 + (b - b_k)^2 )
class = argmin d_k   if  d_min <= d_max  and  d_second - d_min >= margin,   else reject
```

### Gate timing

The object is classified at the sensor and reaches the gate after the distance divided by the belt speed. The gate must start moving earlier by its own travel time. Each object is put in a queue with its due time, so several objects can be on the belt between sensor and gate.

```text
t_due = t_detect + L / v - t_gate
minimum spacing in time >= t_gate + t_object_pass
```

### Jam and spacing

The beam is normally blocked only while one object passes. A beam blocked for four seconds means a jam and stops the belt. An object that arrives sooner after the previous one than the minimum gap cannot be gated separately and is sent to the reject bin and counted.

## Flowchart

```mermaid
flowchart TD
A([Power on]) --> B[Belt off, gate straight, load references, state IDLE]
B --> C{Start, sensor ok and beam free?}
C -- No --> C
C -- Yes --> D[Belt on, state RUNNING]
D --> E[/Read the break-beam/]
E --> F{Beam blocked longer than 4 s?}
F -- Yes --> G[Belt off, state FAULT] --> C
F -- No --> H{New object?}
H -- Yes --> I[/Wait 60 ms, read the colour/]
I --> J[Classify; reject if uncertain or too close]
J --> L[Queue the bin with its due time; a full queue is a FAULT]
H -- No --> M{Oldest object due at the gate?}
L --> M
M -- Yes --> N[Set the gate, count the bin]
M -- No --> O{Stop requested?}
N --> O
O -- No --> E
O -- Yes --> B
class A start
class C,F,H,M,O decision
class B,D,G,J,L,N process
class E,I io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: driver asleep, gate to the reject position, start the colour sensor, load references

RUNNING, every loop:
  event = presence watch(beam)
  jam: belt off, FAULT
  new object: wait 60 ms; read clear, red, green, blue; shares = colour / sum
              bin = nearest reference if close enough and clearly nearest, else reject
              if it followed too closely: reject and count it
              queue (bin, now + distance / speed - gate time); a full queue is a FAULT
  if the oldest queued object is due: set the gate angle of its bin, count it
stop or FAULT: belt off, queue cleared, gate to the reject position
```

## Calibration

1. Measure the belt speed with a mark and a stopwatch over at least one metre of travel and set `BELT_MM_PER_S`.
2. Learn each reference with five different objects of that colour and compare the printed shares; their spread sets `MAXIMUM_DISTANCE`.
3. Check that the smallest distance between two references is several times that spread.
4. Tune `SETTLE_MS` so the colour is read with the object centred, and `GATE_MOVE_MS` from the measured servo time.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Colour repeatability | Read each of 20 objects ten times at rest | Spread of the three shares per colour | Report as measured | to be measured |
| E2 | Lighting | Repeat E1 with room light on, off and with a lamp | Shift of the shares | Report as measured | to be measured |
| E3 | Sorting accuracy | Run 100 objects in random order at one speed | Correct, wrong and rejected per colour (confusion matrix) | Defined with the supervisor | to be measured |
| E4 | Throughput | Raise the belt speed and reduce the spacing | Objects per minute at the agreed accuracy | Report as measured | to be measured |
| E5 | Classifier rule | Repeat E3 with fixed thresholds per channel | Change of wrong and rejected objects | Report the difference | to be measured |
| E6 | Jam and stop | Hold an object in the beam; press the emergency stop | Time until the belt stops | Within 4.5 s for the jam and at once for the switch | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Sensor does not answer | Check SDA, SCL, the 3.3 V supply and the address 0x29 |
| Everything is rejected | References not learned, or the readings are too dark - lower the sensor or raise the gain |
| Two colours are confused | References too close - improve the shade, or learn them again with clean objects |
| Gate moves too early or too late | Belt speed or distance constant wrong; measure both again |
| FAULT too many objects | Spacing too small for the distance between sensor and gate |
| One object counted twice | Beam flickers at the object's edge - align the sensor pair |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Colour measurement with RGB sensors - spectral response, illumination and normalisation
- Minimum-distance and nearest-centroid classifiers, reject options and confusion matrices
- Conveyor tracking and the timing of diverters in automated sorting
- Throughput, spacing and accuracy trade-offs in sorting machines
- Machine safety - emergency stop, guarding and jam handling

## Limitations

- No bench or machine results exist for this reference implementation.
- The gate timing assumes a constant belt speed that is set by hand, not measured.
- Colour shares still shift with the lamp and with glossy surfaces.
- The colour is read once per object, at one moment.

## Future Improvements

- Measure the belt speed with an encoder and time the gate from the real travel.
- Average several colour readings while the object passes.
- Add a web dashboard with the counters and the confusion matrix.
- Compare the reference rule with a small trained classifier.
