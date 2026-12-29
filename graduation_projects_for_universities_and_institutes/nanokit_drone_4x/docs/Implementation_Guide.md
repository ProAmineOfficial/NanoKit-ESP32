# Implementation Guide - NanoKit Drone 4X Quadcopter Flight Controller

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Two tasks and one queue

The flight task runs every 4 ms on core 1 with priority 4. The network task runs on core 0 with priority 1, beside the Wi-Fi stack. The only connection between them is a FreeRTOS queue that carries complete, validated pilot commands; the network task cannot call the mixer or write a motor output. The measured time step is limited to between 1 ms and 20 ms before it enters the controllers, so a late cycle cannot produce an extreme derivative.

```text
T_loop = 4 ms   (250 Hz)
dt = min(20 ms, max(1 ms, t_now - t_previous))
command fresh  if  sequence > 0  and  age <= 600 ms
```

### PID controller with limits

One controller per axis computes a correction from the error between target and measurement. The integral is limited to the output limit, which bounds wind-up during a sustained error; the derivative is skipped on the first sample because no previous error exists; the sum is limited again. All three controllers are reset when the aircraft is not armed. Roll and pitch are angle controllers, yaw is a rate controller. The gains in the code (4.2, 0.04, 0.45 with limit 180 for roll and pitch; 1.8, 0.02, 0.04 with limit 120 for yaw rate) are starting values for bench work and have not been tuned on an aircraft.

```text
e[k] = target[k] - measurement[k]
I[k] = clamp(I[k-1] + e[k] * dt, -L, +L)
D[k] = (e[k] - e[k-1]) / dt,   D = 0 on the first sample
u[k] = clamp(Kp * e[k] + Ki * I[k] + Kd * D[k], -L, +L)
```

### Quad-X mixer

Throttle 0 to 1000 is mapped to the armed pulse range from the idle pulse to the maximum pulse. The three corrections are added or subtracted according to the position and rotation of each motor: M1 front left and M3 rear right turn counter-clockwise, M2 front right and M4 rear left turn clockwise. Every result is limited to the armed range, so an armed motor never stops and never exceeds the maximum.

```text
base = 1060 + (throttle / 1000) * (2000 - 1060)   [us]
M1 = base + pitch + roll - yaw      (front left,  counter-clockwise)
M2 = base + pitch - roll + yaw      (front right, clockwise)
M3 = base - pitch - roll - yaw      (rear right,  counter-clockwise)
M4 = base - pitch + roll + yaw      (rear left,   clockwise)
Mi = clamp(Mi, 1060, 2000)
```

### ESC pulse from the LEDC timer

Each motor signal is a 50 Hz pulse train from its own LEDC channel with 16-bit resolution. One step is about 0.3 us, finer than an ESC resolves. The stop pulse of 1000 us is written at start, whenever the aircraft is not armed, and in every case while the compile-time flag for the ESC protocol is 0.

```text
duty = pulse_us * 50 * (2^16 - 1) / 1 000 000
1000 us -> duty 3276,   2000 us -> duty 6553
step = 20 000 us / 65 535 = 0.305 us
```

### Safety state machine

The states are initialising, calibration required, disarmed, armed, failsafe and fault. In every cycle the checks run in a fixed order and the first one that fails decides the state: emergency stop, lost or stale link while armed, inertial sensor health and attitude validity, calibration, ESC protocol confirmation, a fresh command link, and finally the arming request. Arming needs ARM held at zero throttle after ARM has been released once; a returning link never restores the armed state.

```text
armed  only if  not stop  and  link fresh  and  IMU healthy, valid and calibrated  and  ESC confirmed
              and  ARM requested  and  throttle = 0  and  ARM was released since the last refusal
```

## Flowchart

```mermaid
flowchart TD
A([Every 4 ms on core 1]) --> B[/Newest pilot command, link state, sensor health/]
B --> C{Emergency stop?}
C -- Yes --> F[Failsafe: controllers reset, 1000 us on M1 to M4]
C -- No --> D{Armed with a lost or stale link?}
D -- Yes --> F
D -- No --> E{IMU healthy and calibrated, ESC confirmed?}
E -- No --> G[Fault or calibration required: 1000 us on M1 to M4]
E -- Yes --> H{ARM at zero throttle after a release?}
H -- No --> I[Disarmed: 1000 us on M1 to M4]
H -- Yes --> J[Armed: PID for roll, pitch and yaw rate]
J --> K[Quad-X mixer, limit to 1060 to 2000 us]
K --> L[/Write the four ESC pulses/]
F --> B
G --> B
I --> B
L --> B
class A start
class C,D,E,H decision
class F,G,I,J,K process
class B,L io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: stop pulse on M1 to M4, start Wi-Fi access point, web server and WebSocket server,
       create the command queue, start the flight task on core 1 and the network task on core 0

network task (core 0):
    serve the Flight Deck files; for every WebSocket packet:
        reject a wrong protocol version, type or sequence; limit every numeric field
        put the complete command, with its receive time, into the queue

flight task (core 1), every 4 ms:
    dt = limited time since the last cycle
    take the newest command from the queue, if there is one
    update the sensor state; refuse a flight mode whose sensors are not valid
    state = safety.update(link, command age, sensor health, calibration, ESC flag, ARM, STOP, throttle)
    if state is armed: corrections = PID(roll), PID(pitch), PID(yaw rate); pulses = mixer(throttle, corrections)
    otherwise:         reset the controllers; pulses = 1000 us
    write the pulses (the ESC lock forces 1000 us while the ESC protocol is unconfirmed)
    every 100 ms: send telemetry with one validity field per measurement
```

## Calibration

1. Inertial sensor, after its driver exists - mount it rigidly, document its axes, keep the frame level and motionless, request calibration while disarmed, and reject it when samples move, saturate or time out.
2. Rotate the frame by known angles and compare the reported axes before any mixer test.
3. Magnetometer - separate hard-iron and soft-iron procedure after final assembly, away from high-current wires, motors and steel tools.
4. ESC end points are manufacturer-specific and can start a motor. Follow the ESC manual with the propellers removed.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Stop pulse at start | Measure the four outputs from power-on with a logic analyser | Pulse width and frequency | 1000 us at 50 Hz on all four from the first pulse | to be measured |
| E2 | Loop timing | Toggle a spare pin in the flight task or log the cycle time while a browser is connected | Cycle time and jitter | State the mean, the worst case and the number of cycles above 4 ms | to be measured |
| E3 | Stale command | Arm in a propeller-free setup, then stop the browser commands | Time from the last command to the stop pulse | Failsafe within the 600 ms limit plus one cycle | to be measured |
| E4 | Emergency stop | Send STOP in every state | State and output pulses | Failsafe latched; a new arm needs a released ARM | to be measured |
| E5 | Arming gates | Request ARM with each gate invalid in turn | Reported state and status text | No armed state while any gate is invalid | to be measured |
| E6 | Mixer signs | With the ESC verified and propellers removed, apply a small roll, pitch and yaw command in turn | Pulse change on M1 to M4 | Signs as in the mixer equations | to be measured |
| E7 | Inertial sensor | After the driver exists - rotate the frame by known angles | Reported angle against a reference | State the error and the noise | to be measured |
| E8 | Rate loop on a restrained rig | Only after E1 to E7 - step response of one axis on a purpose-built rig | Rise time, overshoot, settling | State the tuned gains with mass and hardware | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Flight Deck says the web files are missing | Run the uploadfs step; the program and the files are two uploads |
| State stays at fault | Correct for this edition - the inertial sensor driver is disabled and the ESC protocol is unconfirmed |
| ARM is refused | Release ARM once and keep the throttle at zero; read the status text of the safety state |
| No Wi-Fi network | Read the Serial Monitor at 115200 baud; check the 5 V supply while Wi-Fi transmits |
| Pulses jitter on the analyser | Measure the loop time (E2) and check that no long task runs on core 1 |
| Build fails after moving the folder | The build entries reach the sources by a relative path - keep the repository layout |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Rigid-body dynamics of a quadrotor and the Quad-X motor mixing matrix
- PID control of attitude and angular rate - cascaded loops, anti-windup and derivative filtering
- Attitude estimation from inertial sensors - complementary filter, Mahony and Madgwick filters, Kalman filtering
- Real-time scheduling on dual-core microcontrollers with FreeRTOS - priorities, queues and timing analysis
- Electronic speed controllers - analogue PWM, OneShot and DShot protocols and their timing
- Functional safety of unmanned aircraft - failsafe design, arming logic and command link loss
- Web technologies for operator interfaces - WebSocket, progressive web applications and their limits on a local network

## Limitations

- No bench or flight results exist for this reference implementation.
- The inertial sensor driver is disabled, so no attitude is measured and the firmware cannot arm.
- The ESC protocol is unconfirmed, so the motor outputs stay at the stop pulse in every build of this edition.
- The controller gains are starting values, not tuned values. They must not be copied to an aircraft.
- The Flight Deck uses plain HTTP and an unencrypted WebSocket on a local network. It is a bench link, not a secure or long-range control link.
- Propulsion, frame, battery and power distribution are not selected.

## Future Improvements

- Write and verify the inertial sensor driver and an attitude estimator, then tune the rate loop and the angle loop on a restrained rig.
- Verify one ESC and enable the motor outputs behind the existing lock.
- Add battery monitoring and a low-voltage failsafe.
- Add altitude hold with a barometer and a range sensor, each behind its feature flag.
- Log flight data on the board for analysis after each test.
- Replace the bench link with an authenticated, encrypted link before any field use.
