# Smart Conveyor and Object Sorting System

**© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench-development / synthetic-input demonstration; no hardware validated.**

## Problem and objective
Sort objects on a low-energy miniature conveyor using color or distance sensing.

## Proposed hardware (BOM)
- Low-voltage conveyor
- TCS34725-class color sensor
- optical presence sensor
- servo diverter
- motor driver
- guarded mechanism
- emergency stop

All external hardware is Blocked/TODO until exact module revisions, voltage levels, current budget, physical header and GPIO assignments are reviewed. Do not connect or energize the actuators using this starter.

## Architecture and algorithm
Detect item, classify color after calibration, assign destination, enforce separation and stop on jam.

```mermaid
flowchart LR
 A[Proposed sensors] --> B[NanoKit ESP32 controller]
 B --> C[Safety gate]
 C --> D[Proposed actuators]
 B --> E[Local web dashboard]
```

The included firmware exercises one small decision function with synthetic input, not the full algorithm or physical control. Wi-Fi AP and read-only web dashboard show the demo result. Camera processing, mapping, trajectory planning and other advanced features must be implemented and verified where applicable.

## Build and inspect
From this directory: `pio run`, `pio run -t upload`, `pio device monitor`. Upload only to a bare NanoKit board without connected actuator hardware. Join the AP printed in Serial Monitor, then open http://192.168.4.1/. The AP password in source is a public demo credential: change it for your own isolated lab. Dashboard is not a machine-control interface.

## Experimental work
- Record baseline input: present=true, jam=false, confidence=0.9, red=0.8, blue=0.2.
- Test normal, invalid, boundary and fault inputs; document expected and observed outputs separately.
- On a supervised bench, verify power and wiring before enabling any actuator.
- Collect repeated measurements of Sorting accuracy, throughput, jam detection.
- Research extension: Compare color thresholds and calibrated classifiers.

## Academic package
Use [the unified standard](../PROJECT_STANDARD.md) and [editable report/presentation generator](../templates/README.md). Supply your actual institution, team, supervisor, contributions, measurements, references and conclusions. The reference project is not a completed thesis or evidence of original student work.

[Wiring and safety](docs/Wiring.md) · [Implementation and experiment plan](docs/Implementation_Guide.md)
