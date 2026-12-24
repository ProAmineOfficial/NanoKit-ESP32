# Implementation and experimental guide

© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir

## Proposed algorithm
Calibrate moisture; apply hysteresis, maximum runtime and dry-run interlocks; log environmental measurements.

## Reference demo
Input: moisture=28, waterAvailable=true, sensorValid=true, previous=0. The starter returns a scalar decision or metric for demonstration. It does not implement the complete system. Extend the pure function with injectable inputs and unit tests before adding hardware adapters. Implement a safe state machine with startup disarmed, fault latch, timeout and local stop as appropriate.

## Test protocol
| Trial | Input / scenario | Expected behavior | Observed result |
|---|---|---|---|
| T01 | nominal synthetic input | Compare against manual calculation | Not run |
| T02 | boundary values | Document defined behavior | Not run |
| T03 | invalid or stale sensor data | Reject or enter safe state | Not run |
| T04 | physical bench test | Only after wiring approval | Not run |

Metrics: Water use, moisture stability, false activations. Define units, sample sizes, repeatability and acceptance limits with the supervisor. Never fabricate results.

Research extension: Compare hysteresis with model-based watering.
