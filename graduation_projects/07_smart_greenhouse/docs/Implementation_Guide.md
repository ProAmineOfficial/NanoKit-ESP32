# Implementation Guide - Smart Greenhouse and Irrigation System

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Soil moisture from a capacitive probe

The probe's output voltage falls as the water content of the soil around it rises. Two reference readings, one in dry air and one in water, define a linear scale from 0 to 100 percent. The scale is a relative measure for this probe in this soil, not a volumetric water content.

```text
m [%] = 100 * (raw_dry - raw) / (raw_dry - raw_wet),   clamped to 0..100
plausible if raw_wet - span/4 <= raw <= raw_dry + span/4
```

### Hysteresis control

Two thresholds replace one. The pump starts below the lower threshold and stops above the upper one, so noise around a single value cannot switch the pump on and off rapidly.

```text
pump on   if m < m_start
pump off  if m >= m_stop,   with m_stop >= m_start + 2
```

### Time limits

Water needs time to reach the probe. The longest run stops the pump even when the reading has not risen, and the shortest rest keeps it off afterwards. Together they bound the water delivered per hour whatever the sensor says.

```text
largest duty = t_run / (t_run + t_rest)
```

### Interlocks

Interlocks are checked before any request. An open float switch (empty tank, broken wire) blocks the pump in both modes. An implausible probe reading blocks automatic watering. The control step runs four times per second in the firmware and does not depend on a browser.

## Flowchart

```mermaid
flowchart TD
A([Power on]) --> B[Pump off, load settings, start Wi-Fi and web server]
B --> C[/Every 2 s: read air sensor and soil probe/]
C --> D[/Every 0.25 s: read float switch/]
D --> E{Water in the tank?}
E -- No --> F[Pump off, block: tank empty]
E -- Yes --> G{Automatic and probe implausible?}
G -- Yes --> H[Pump off, block: probe fault]
G -- No --> I{Pump running?}
I -- Yes --> J{Longest run, wet enough or released?}
J -- Yes --> K[Pump off, start the rest time]
J -- No --> L[Keep running]
I -- No --> M{Rest time over?}
M -- No --> N[Stay off, block: resting]
M -- Yes --> O{Dry in automatic, or manual request?}
O -- Yes --> P[Pump on]
O -- No --> Q[Stay off]
F --> C
H --> C
K --> C
L --> C
N --> C
P --> C
Q --> C
class A start
class E,G,I,J,M,O decision
class B,F,H,K,L,N,P,Q process
class C,D io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: pump LOW, load checked settings from flash, mount web files, start access point and server

every 2 s:    read SHT31 (verify both checksums), average 16 probe samples, compute moisture and plausibility
every 0.25 s: water = float switch closed
              if not water: pump off, block = tank empty
              else if automatic and probe not plausible: pump off, block = probe fault
              else if pump on: stop after the longest run, or when wet enough (auto), or when released (manual)
              else if resting: stay off
              else: start when moisture < start (auto) or on a manual request
              a manual request is cleared whenever the pump stops or is blocked
always:       serve files from LittleFS and the JSON API
```

## Calibration

1. Save the dry point with the probe in air and the wet point with the probe in water up to its marked line.
2. Insert the probe in the soil of the bed and note the reading one hour after a thorough watering; choose the stop threshold slightly below it.
3. Choose the start threshold from the reading at which the plants should be watered.
4. Measure the pump flow in millilitres per second and set the longest run from the water one watering should deliver.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Probe curve | Weigh a soil sample while it dries and record the reading | Reading against water mass | Report the curve and its repeatability | to be measured |
| E2 | Air sensor check | Compare with a reference thermometer and hygrometer at three conditions | Difference to the reference | Defined with the supervisor | to be measured |
| E3 | Control behaviour | Run automatic mode for several days and log the moisture | Moisture band, waterings per day | Moisture stays between the thresholds | to be measured |
| E4 | Water use | Compare a fixed timer and the hysteresis rule on two equal beds | Water volume per day | Report the difference | to be measured |
| E5 | Interlocks | Empty the tank, unplug the probe and the float switch during a run | Reaction time and pump state | Pump off within 1 s in every case | to be measured |
| E6 | False activations | Disturb the probe and switch the Wi-Fi off and on | Number of unwanted starts | None | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Page says the web files are missing | Run `pio run --target uploadfs`; the program and the files are two uploads |
| Air sensor does not answer | Check SDA and SCL, the 3.3 V supply and the address 0x44 (ADDR pin low) |
| Moisture stays at 0 or 100 | Calibrate both points; the dry reading must be the higher one |
| Probe fault although it is connected | Reading far outside the calibrated span - recalibrate in this soil |
| Pump never starts | Tank reported empty, rest time running, or the module does not switch at 3.3 V |
| Board resets when the pump switches | Flyback diode missing or grounds joined far from the module |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Soil water content measurement - capacitive, resistive and tensiometric methods and their calibration
- Irrigation scheduling from soil moisture and from evapotranspiration models
- On-off control with hysteresis and its limit cycle
- Safety interlocks and fail-safe design in automation
- Embedded web servers and local-first IoT devices

## Limitations

- No bench or field results exist for this reference implementation.
- The moisture scale is relative to one probe and one soil.
- One probe represents the whole bed.
- The access point has a fixed default password in the source and no user management.

## Future Improvements

- Add ventilation and shading from temperature and light.
- Log data and show daily water use.
- Compare the hysteresis rule with a model-based rule that predicts drying.
- Support several beds with one pump and valves.
