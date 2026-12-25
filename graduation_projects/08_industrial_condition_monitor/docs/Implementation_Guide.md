# Implementation Guide - Industrial Motor Condition Monitoring

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Sampling

The accelerometer is read every millisecond, so frequencies up to 500 Hz could be represented; its internal low-pass filter at about 184 Hz limits the useful band and prevents aliasing. A window of 256 samples lasts 0.256 s and gives one spectral line every 3.9 Hz.

```text
f_Nyquist = f_s / 2 = 500 Hz
bin width = f_s / N = 1000 / 256 = 3.906 Hz
```

### Overall level

The mean of each axis is gravity plus sensor offset and is subtracted. The RMS of what remains is the vibration level of that axis, and the three axes are combined as a vector. The crest factor relates the peak to the RMS and rises when the signal contains impacts.

```text
rms = sqrt( (1/N) * sum x_i^2 )
rms_total = sqrt( rms_x^2 + rms_y^2 + rms_z^2 )
crest = peak / rms            (1.41 for a pure sine)
```

### Spectrum

The strongest axis is multiplied by a Hann window and transformed with a radix-2 FFT. The magnitude of each bin is scaled so that a sine of amplitude A shows as A at its frequency. Rotation frequency and its multiples, and frequencies of a bearing or of the supply, appear as separate lines.

```text
w_i = 0.5 * (1 - cos(2*pi*i / (N-1)))
A_k = 4 * |X_k| / N           (2/N for a one-sided spectrum, times 2 for the Hann window)
```

### Baseline rule

The baseline is the mean total RMS of eight windows taken in a known good state. Each new window gives a ratio to the baseline. Watch is reported when the ratio is at least 1.5 in three windows in a row, Alarm at 2.5. The ratios are starting values to be set from the experiments, not limits from a standard.

```text
ratio = rms_total / rms_baseline
Watch if ratio >= 1.5 three times in a row,  Alarm if ratio >= 2.5 three times in a row
```

### Thermistor

The probe forms the lower leg of a divider. Its resistance follows from the ADC ratio and the temperature from the B-parameter equation.

```text
R = R_series * raw / (4095 - raw)
1/T = 1/298.15 + ln(R / R_25) / B        (T in kelvin)
```

## Flowchart

```mermaid
flowchart TD
A([Power on]) --> B[Configure the accelerometer, load the baseline, start Wi-Fi and web server]
B --> C[/Every second: read 256 samples of three axes at 1 kHz/]
C --> D{All reads ok?}
D -- No --> E[Status unknown, report the sensor fault]
D -- Yes --> F[Remove the mean, RMS per axis, total RMS, crest factor]
F --> G[Hann window and FFT of the strongest axis]
G --> H{Learning a baseline?}
H -- Yes --> I[Add to the sum; after 8 windows store the mean]
H -- No --> J{Ratio to baseline high three times in a row?}
J -- at least 2.5 --> K[Status ALARM]
J -- at least 1.5 --> L[Status WATCH]
J -- No --> M[Status NORMAL]
E --> N[/Serve the page and the JSON state/]
I --> N
K --> N
L --> N
M --> N
N --> C
class A start
class D,H,J decision
class B,E,F,G,I,K,L,M process
class C,N io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: wake the accelerometer, set +-4 g and the 184 Hz filter, load the baseline, start the web server

every second:
  for 256 samples, one per millisecond: read X, Y, Z in g           (any failed read -> sensor fault)
  read the thermistor (16 samples averaged) and convert to degrees
  for each axis: subtract the mean, compute the RMS
  total = vector sum of the three RMS values; crest = peak / RMS of the strongest axis
  spectrum = |FFT(Hann * strongest axis)| scaled to amplitude; strongest bin -> frequency
  if learning: sum += total; after 8 windows baseline = sum / 8, store it
  else: ratio = total / baseline; count windows in a row above 1.5 and above 2.5; three -> WATCH / ALARM
```

## Calibration

1. With the board lying flat and still, the mean of the vertical axis must be close to 1 g and the RMS close to zero; note both as the noise floor.
2. Turn the board onto each side to check the sign and scale of every axis against gravity.
3. Compare the thermistor reading with a thermometer at room temperature and on the warm motor.
4. Learn the baseline at each speed you will test; a baseline is valid only for the speed and load it was learned at.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Noise floor | Motor off, 60 windows | Mean and spread of the total RMS | Report as measured | to be measured |
| E2 | Repeatability | Healthy motor at three speeds, 60 windows each, on three days | Spread of the RMS per speed | Defined with the supervisor | to be measured |
| E3 | Unbalance | Add three masses of rising size at one speed | RMS ratio and amplitude at the rotation frequency | Report the trend | to be measured |
| E4 | Looseness | Loosen one mounting screw in steps | RMS ratio, crest factor, spectrum lines | Report the trend | to be measured |
| E5 | Detection latency | Apply a fault while monitoring | Time from the fault to Watch and to Alarm | Defined with the supervisor | to be measured |
| E6 | False alarms | Run healthy for two hours with normal bench activity | Number of Watch and Alarm reports | Defined with the supervisor | to be measured |
| E7 | RMS against spectrum | Repeat E3 and E4 using a band amplitude instead of the total RMS | Earliest detection of each fault | Report the comparison | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Accelerometer does not answer | Check SDA, SCL, the 3.3 V supply and the address 0x68 (AD0 low) |
| RMS large with the motor off | Sensor not fixed rigidly, or the cable pulls on it |
| Spectrum shows one line at the supply frequency | Electrical pickup - move the cable away from the motor wires |
| Status never leaves Normal | Baseline learned with the fault already present; learn it again in the healthy state |
| Temperature shows -- | Probe open or shorted, or the divider resistor is on the wrong side |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Machine condition monitoring and vibration severity evaluation in the ISO 10816 and ISO 20816 series
- Vibration signatures of unbalance, misalignment, looseness and rolling-bearing defects
- Discrete Fourier transform, windowing and spectral leakage
- MEMS accelerometers - noise density, bandwidth and mounting effects
- Threshold and trend rules against learned anomaly detectors

## Limitations

- No bench results exist for this reference implementation.
- The accelerometer's filter limits the band to under 200 Hz, below most bearing defect frequencies.
- Acceleration in g is reported, not vibration velocity, so the numbers are not comparable with standard severity tables.
- The window capture blocks the web server for a quarter of a second each second.
- The Watch and Alarm ratios are starting values without experimental support.

## Future Improvements

- Measure the speed and track the amplitude at the rotation frequency and its multiples.
- Integrate to velocity and report millimetres per second RMS.
- Use a wide-band accelerometer and envelope analysis for bearings.
- Compare the ratio rule with a learned anomaly score on the same recordings.
