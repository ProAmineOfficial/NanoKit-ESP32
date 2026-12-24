# Line-Following Mobile Robot

**© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir**

**Status: bench-development / synthetic-input demonstration; no hardware validated.**

## Problem and objective
Follow a black line using reflectance sensors and proportional steering.

## Proposed hardware (BOM)
- 3-channel 3.3 V reflectance sensor array
- TB6612FNG dual motor driver
- two geared DC motors
- 2WD chassis
- regulated logic supply
- fused motor battery
- switch

All external hardware is Blocked/TODO until exact module revisions, voltage levels, current budget, physical header and GPIO assignments are reviewed. Do not connect or energize the actuators using this starter.

## Architecture and algorithm
Normalize reflectance readings; calculate weighted line error; use proportional steering; stop when line is lost.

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
- Record baseline input: left=0.2, center=0.8, right=0.5.
- Test normal, invalid, boundary and fault inputs; document expected and observed outputs separately.
- On a supervised bench, verify power and wiring before enabling any actuator.
- Collect repeated measurements of Mean absolute lateral error, lap completion rate, recovery behavior.
- Research extension: Compare P and PID control at different speeds.

## Academic package
Use [the unified standard](../PROJECT_STANDARD.md) and [editable report/presentation generator](../templates/README.md). Supply your actual institution, team, supervisor, contributions, measurements, references and conclusions. The reference project is not a completed thesis or evidence of original student work.

[Wiring and safety](docs/Wiring.md) · [Implementation and experiment plan](docs/Implementation_Guide.md)
