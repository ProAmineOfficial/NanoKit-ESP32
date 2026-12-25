# Implementation Guide - Smart Low-Voltage Energy Monitoring

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Shunt measurement

The load current flows through a small known resistance. The sensor amplifies and digitises the voltage across it, one step being 10 microvolts, and measures the bus voltage in steps of 4 millivolts. Power is the product of both.

```text
I = V_shunt / R_shunt          (R_shunt = 0.1 ohm: 10 uV per step = 0.1 mA per step)
V_bus = (register >> 3) * 4 mV
P = V_bus * I
```

### Energy by numerical integration

Energy is the integral of power over time. With samples at known times the rectangle rule multiplies each new sample by the interval; the trapezoid rule uses the mean of two neighbouring samples and is exact for power that changes linearly between them.

```text
E_rect  = sum P_k * (t_k - t_k-1)
E_trap  = sum (P_k + P_k-1)/2 * (t_k - t_k-1)
Wh = W * ms / 3 600 000
```

### Invalid samples

A failed bus transfer or the sensor's overflow flag marks a sample invalid. It is counted, and the interval before and after it is left out of the integral instead of being filled with a guess. The dropped count tells how much of the measuring time is missing.

### Overcurrent trip

The switch opens when three samples in a row, 0.3 s, are above the limit, so a short inrush does not trip it. The trip latches; resetting it leaves the load off. The fuse remains the protection against a short circuit, because the firmware reacts in tenths of a second, not in milliseconds.

## Flowchart

```mermaid
flowchart TD
A([Power on]) --> B[Load off, configure the sensor, start Wi-Fi and web server]
B --> C[/Every 100 ms: read bus and shunt registers/]
C --> D{Transfer ok and no overflow?}
D -- No --> E[Count as dropped, break the integration]
D -- Yes --> F[Compute V, I, P; add to both integrators]
F --> G{Current above the limit?}
G -- No --> H[Clear the counter]
G -- Yes --> I{Third sample in a row?}
I -- No --> J[Count it]
I -- Yes --> K[Latch the trip]
E --> L[Switch = wanted and not tripped]
H --> L
J --> L
K --> L
L --> M[/Answer web requests/]
M --> C
class A start
class D,G,I decision
class B,E,F,H,J,K,L process
class C,M io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: load switch LOW, write the sensor configuration, mount web files, start access point and server

every 100 ms:
  read bus and shunt registers
  if a transfer failed or the overflow flag is set: dropped += 1, forget the last power value
  else: V, I, P; if a previous valid sample exists add (P + P_prev)/2 * dt and P * dt to the two sums
        count samples above the limit in a row; three -> trip latched
  load switch = requested and not tripped
web:  load on is refused while tripped; reset trip clears the latch and the request
```

## Calibration

1. Compare the voltage reading with a reference multimeter at three voltages and note the difference.
2. Compare the current reading at three known loads; a constant ratio points to the real shunt value, a constant offset to the sensor's offset.
3. Correct `SHUNT_OHMS` from the ratio and repeat the comparison.
4. Measure the energy of a constant load over a timed interval and compare it with power times time.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Voltage and current accuracy | Compare with the reference at five operating points | Error in percent of reading | Defined with the supervisor | to be measured |
| E2 | Power accuracy | Three resistive loads at two voltages | Power error against the reference | Defined with the supervisor | to be measured |
| E3 | Energy over time | Constant load for 30 minutes | Accumulated energy error | Defined with the supervisor | to be measured |
| E4 | Integration rule | Switch the load on and off with a known pattern at two sampling periods | Difference between the two integrators | Report as measured | to be measured |
| E5 | Sample loss | Disturb the bus on purpose during a run | Dropped samples and effect on the energy | Report as measured | to be measured |
| E6 | Trip | Raise the load above the limit | Time to disconnect and behaviour after reset | Disconnects within 0.5 s and stays off after reset | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Sensor does not answer | Check SDA, SCL, the 3.3 V supply and the address 0x40 (both address pads open) |
| Voltage reads zero with a source connected | Board ground and circuit ground are not joined, or the source is wired after the sensor |
| Current has the wrong sign | VIN+ and VIN- are swapped |
| Reading marked invalid | Bus voltage above the range or the current above 3.2 A; reduce the load |
| Trip opens at switch-on | Inrush current of the load lasts longer than 0.3 s; raise the limit or the sample count |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Current sensing - shunt, Hall effect and current transformer methods and their errors
- Analog-to-digital conversion, averaging and aliasing in power measurement
- Numerical integration rules and their error terms
- Measurement uncertainty and comparison against a reference instrument
- Electronic fuses and overcurrent protection

## Limitations

- No bench results exist for this reference implementation.
- The shunt value is the nominal one; its tolerance goes directly into the current reading.
- Ten samples per second cannot follow fast load changes.
- The trip is slower than a fuse and depends on a working sensor.

## Future Improvements

- Store a two-point calibration in flash.
- Add a second channel and compare source and load power.
- Log energy per hour and export it.
- Add an AC channel with an isolated current transformer and proper safety design.
