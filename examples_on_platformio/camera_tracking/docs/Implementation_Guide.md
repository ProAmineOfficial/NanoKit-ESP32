# Implementation Guide - Camera Tracking

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

1. Configure two ESP32 LEDC channels for 50 Hz servo PWM.
2. Center pan and tilt servos at boot.
3. Read target coordinates from Serial in the format `X=160 Y=120`.
4. Calculate error between target and frame center.
5. Adjust pan and tilt angles using a small proportional gain.
6. If no Serial input is active, run a safe simulated target path.

## Flowchart

```mermaid
flowchart TD
  A([Start loop]) --> B[/Read Serial bytes/]
  B --> C{Complete coordinate line?}
  C -- Yes --> D(Parse X and Y)
  C -- No --> E(Run demo target if idle)
  D --> F(Compute target error)
  F --> G(Update pan and tilt angles)
  G --> H[/Write servo PWM/]
  E --> A
  H --> A

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  class A start
  class C decision
  class B,H io
  class D,E,F,G process
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup PWM channels
center servos
repeat forever:
  if serial coordinate received:
    parse x and y
    calculate error from center
    update servo angles gradually
  else:
    move through a slow demo path
```

## Components List

| Component | Purpose |
|---|---|
| NanoKit Integrated ESP32 | Runs tracking control firmware |
| Two hobby servos | Pan and tilt motion |
| External 5 V supply | Servo power |
| Pan/tilt bracket | Mechanical camera mount |

## Testing

Run `pio run`, upload, open Serial Monitor, and send `X=160 Y=120`. Then try `X=220 Y=80` and observe gradual servo movement.

## Troubleshooting

- Servos jitter: use a stronger external 5 V supply and common ground.
- Movement is reversed: invert the gain sign in the axis that moves incorrectly.
- Servo hits a mechanical stop: reduce the angle limits in the source code.

## Learning Notes

The firmware uses proportional control. It does not jump directly to a target angle; it moves based on how far the target is from the center.

## Exercises

1. Add deadband near the center to reduce tiny corrections.
2. Add Serial commands to tune gain.
3. Connect a real computer vision program that streams coordinates.

## PDF Ready Notes

This document contains the algorithm, flowchart, pseudocode, components, tests, and troubleshooting needed for export.
