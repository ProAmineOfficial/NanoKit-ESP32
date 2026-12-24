# Ultrasonic Obstacle-Avoidance Robot

**© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench-development / synthetic-input demonstration; no hardware validated.**

## Problem and objective
Navigate an indoor course by scanning left and right before choosing a clear path.

## Proposed hardware (BOM)
- HC-SR04 or 3.3 V compatible ultrasonic module
- 5 V echo level shifter if required
- SG90-class servo
- TB6612FNG
- 2WD chassis
- motors
- fused battery
- separate servo supply

All external hardware is Blocked/TODO until exact module revisions, voltage levels, current budget, physical header and GPIO assignments are reviewed. Do not connect or energize the actuators using this starter.

## Architecture and algorithm
Stop on close or invalid front reading; scan left and right; select the clearer direction only when safe; otherwise remain stopped.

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
- Record baseline input: front=15, left=60, right=25.
- Test normal, invalid, boundary and fault inputs; document expected and observed outputs separately.
- On a supervised bench, verify power and wiring before enabling any actuator.
- Collect repeated measurements of Collision count, minimum clearance, completion time.
- Research extension: Compare fixed and adaptive clearance thresholds.

## Academic package
Use [the unified standard](../PROJECT_STANDARD.md) and [editable report/presentation generator](../templates/README.md). Supply your actual institution, team, supervisor, contributions, measurements, references and conclusions. The reference project is not a completed thesis or evidence of original student work.

[Wiring and safety](docs/Wiring.md) · [Implementation and experiment plan](docs/Implementation_Guide.md)
