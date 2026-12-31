# Implementation Guide - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Algorithm

### Ultrasonic ranging and the middle of five

The sensor sends a burst of ultrasound and holds its echo line high until the sound returns. Half the echo time multiplied by the speed of sound is the distance. An echo that never comes, a result under 3 cm or over 350 cm carries no information and is kept as "unknown", a third value beside a number. The firmware keeps the last five bursts and reports their middle value when at least three of them are known, which removes single wrong echoes without the delay of an average.

```text
d = t_echo * 0.0343 cm/us / 2
d unknown  if  t_echo = 0  or  d < 3 cm  or  d > 350 cm
d_filtered = median of the known values among the last 5,   unknown if fewer than 3 are known
```

### Presence against a learned empty scene

A shelf at 90 cm must not be greeted. For each of three directions the owner lets the robot measure the scene with nobody in it. Later, something counts as new when it is inside the greeting range and clearly nearer than that scene. Presence is believed only after it lasted, and withdrawn only after it was absent for a while, so a passer-by and a single missing echo do not toggle the state. A direction whose scene was never learned reports nobody.

```text
new = d known  and  d <= 120 cm  and  d < d_empty - 20 cm
present  after  new for 700 ms;     gone  after  not new for 3 s
one greeting per presence;  the next needs a departure and 60 s
```

### Head motion under limits

The state machine asks for one of three head angles. A limiter turns the request into a commanded angle that changes with bounded speed and bounded acceleration and starts to brake in time to stop at the target. The servo receives a pulse whose width is linear in the angle. The servo reports nothing back, so the firmware knows the angle it commanded and never the angle reached; the page says so.

```text
|theta| <= 45 deg,   |d theta / dt| <= 60 deg/s,   |d2 theta / dt2| <= 180 deg/s2
braking distance = v^2 / (2 * 180 deg/s2)
pulse = 1500 us + 10 us/deg * theta
time for 30 deg = 2 * (60/180) s + (30 - 2*10)/60 s = 0.83 s
```

### Lean and vibration from an inertial sensor

At rest the accelerometer measures gravity. A slow filter follows the direction of gravity; its angle to the direction learned at calibration is the lean of the base. What remains of the acceleration after gravity is removed is motion of the base, summarised as a root mean square over a quarter second. Classes follow from thresholds with hold times: a lean that lasts, a rotation rate that lasts, a vibration that keeps receiving new energy, or a single peak that dies away. Vibration during the robot's own head movement or sound must last much longer to count and is marked as its own.

```text
lean = arccos( g_now . g_calibrated )
a_linear = a - g_now,    v_rms = sqrt( mean( |a_linear|^2 ) over 250 ms )
tilt: lean >= 8 deg for 0.8 s;   severe: lean >= 25 deg for 0.5 s;   back: lean < 5 deg for 1.5 s
shaking: v_rms >= 0.035 g with new energy for 1.5 s  (4 s during the robot's own activity)
knock: one peak >= 0.25 g;    rotation: rate >= 60 deg/s for 0.15 s
```

### A state machine with time limits

The behaviour of the robot is a set of named states with explicit transitions. Every state that waits for something also has a time after which it gives up and says so, which makes the machine free of dead ends and lets each rule be tested alone. Two conditions, the shop being closed and a fault, win over every state. The microphone is permitted in exactly one state, which only the talk button can enter.

```text
listening <= 8 s,   thinking <= 10 s,   speaking <= 20 s,   waiting <= 30 s
microphone may run  iff  state = listening  and  mute switch off
```

### Answers from data, not from a model

A question is brought to a plain form (no accents, no Arabic short vowels, one shape for letters written in several ways) and compared with the reviewed questions and with the names in the list. The answer is a reviewed sentence with the name, the price and the shelf copied from the list. Because no model writes the sentence, a price cannot be invented, and because the public view of the list has no quantity column, a quantity cannot leak. What the robot receives is one of four cue words, so no text can become a movement.

```text
public view = (name, price, currency, shelf, available = quantity > 0)
cue in {alive, thinking, reply, done}
```

### Stock states and notices

A product is fine, low (at or below its reorder level) or empty. A notice is written when the state changes and not again while it stays the same, so the owner is told once per event.

```text
state = empty if q = 0;  low if 0 < q <= reorder level;  fine otherwise
4 -> 3 -> 2 -> 0 -> 5 -> 3  at reorder level 3  gives  low, empty, (restocked), low
```

## Flowchart

```mermaid
flowchart TD
A([Every 20 ms]) --> B[/Range, base motion, air, buttons, cues/]
B --> C{Closed, or a fault?}
C -- Yes --> D[No greeting, no listening]
C -- No --> E{Someone new for 700 ms?}
E -- Yes --> F[Turn to them, greet once]
E -- No --> G{Talk button or typed question?}
F --> G
G -- Button --> H[Listen, at most 8 s]
G -- Typed --> I[Thinking, at most 10 s]
H --> J{Gateway reachable?}
J -- No --> K[Say that the list cannot be reached]
J -- Yes --> I
I --> L[Show the reply, then wait]
G -- Neither --> M{Base leaning?}
M -- Yes --> N[Hold the head still, say so once]
M -- No --> O[/Head limiter, servo pulse, face, status light/]
D --> O
K --> O
L --> O
N --> O
O --> B
class A start
class C,E,G,J,M decision
class D,F,H,I,K,L,N process
class B,O io

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
setup: pins, radio on, owner secrets at the first start, I2C, display, motion sensor (calibrates at rest),
       LittleFS without formatting, Wi-Fi, web server

loop, never waiting:
    answer one web request
    debounce the talk button and the mute switch
    every 80 ms:  ultrasonic burst; echo time from an interrupt; no echo within 25 ms -> unknown
                  a reading counts only while the head stands still
                  range = median of five;  presence = range against the empty scene of this direction
    every 10 ms:  one inertial sample -> lean, rotation, vibration -> class of base motion
    every 2.5 s:  one climate reading -> ok, warm after 60 s, fault after 15 s of silence
    every 20 ms:  state = step(inputs)           # robot_logic.h, no pin access
                  commanded angle = limiter(target, dt), held while the base leans
                  servo pulse (only in a build with motion on), status light
    every 100 ms: draw the face
    every 2 s:    report on Serial

gateway, on the shop's computer:
    question -> plain form -> reviewed question? product name? budget? quantity (never told)?
             -> reviewed sentence filled from the public view of the list
    cue "thinking" before, "reply" after;  "alive" every 3 s
    owner: sale or restock -> state change -> one private notice
```

## Calibration

1. Motion sensor - the robot learns the upright position at every start while it stands still for two seconds, and refuses while it moves or leans more than 12 degrees. Repeat it from the owner's actions after the robot was placed.
2. Empty scene - with nobody in front, let the robot measure each direction. Repeat whenever the robot or the furniture was moved.
3. Head centre - centre the servo with the horn removed, then fit the bracket looking straight ahead.
4. Thresholds - every threshold in the firmware is a starting value. Change one at a time, repeat the experiment and report both values.

## Experimental Method

Run every experiment at least five times, write down the conditions (surface, lighting, supply voltage, load) and keep the raw data. The last column stays empty until you measured it.

| ID | Experiment | Procedure | Metric | Acceptance limit | Observed result |
|---|---|---|---|---|---|
| E1 | Ranging accuracy | A flat board at 20, 40, 60, 80, 100 and 120 cm by tape measure, ten readings each | Mean error and spread per distance | State them; mean error within 3 cm is the working target | to be measured |
| E2 | Unknown is not zero | Point the sensor into the open room; then unplug ECHO | Reported range | Unknown in both cases, never a number | to be measured |
| E3 | Presence and single greeting | With the empty scene learned, walk up 20 times, stay 10 s, leave | Greetings per approach; time from arrival to greeting | Exactly one per approach; state the time | to be measured |
| E4 | False greetings | Leave the robot alone for one hour with people passing beyond 120 cm | Greetings without a person in range | State the number; target 0 | to be measured |
| E5 | Head motion | Record the servo pulse and a video of the head for 20 turns | Pulse width against commanded angle; reached angle by protractor; time per turn | State all three; no contact with an end stop | to be measured |
| E6 | Supply under load | Measure the 5 V at the servo and the total current at rest, during a turn and with the head held | Lowest voltage; three currents | No restart of the board; choose the supply from these values | to be measured |
| E7 | Base motion classes | At rest; one tap; a vibrating phone on the counter for 10 s; lift one side by 10 and by 30 degrees; turn the base by hand. Ten repeats each | Confusion table of applied motion against reported class; time to the report | State the table; no class reported at rest | to be measured |
| E8 | The robot's own noise | Let the head turn 50 times and, with sound on, play a clip 20 times, on a quiet counter | Events reported as outside motion | State the number; target 0 | to be measured |
| E9 | Warm air | Warm the sensor with moving warm air beside a reference thermometer, then let it cool | Reading against reference; time until warm is reported and cleared | Warm only after 60 s above the threshold | to be measured |
| E10 | Answers from the list | Ask 30 prepared questions in each language against the demonstration list | Share of correct product, price and shelf; quantities told | State the share; quantities told must be 0 | to be measured |
| E11 | Privacy of the microphone | In a build with sound on, watch the loudness number in every state while speaking | States in which the number changes | Only while the talk button holds the listening state and the mute switch is off | to be measured |

## Troubleshooting

| Symptom | Check |
|---|---|
| Range always unknown | 5 V at the sensor, the divider, TRIG and ECHO swapped |
| Greets nobody | First setup not finished, empty scene not learned, person beyond 120 cm, or the scene was learned with someone in it |
| Greets a shelf | The robot or the shelf was moved after the scene was learned; learn it again |
| Base reported as leaning on a level table | Sensor not mounted flat, or calibrated while leaning; repeat the calibration |
| Shaking reported all the time | Measure the noise floor of the counter first (E7 at rest), then raise the threshold and report both values |
| The board restarts when the head moves | The supply - its rating, the capacitor at the servo, the wires (E6) |
| The page opens but the device section says no connection | The page was opened from a disk or from the gateway without a robot address |
| Build fails after moving the folder | The build entry reaches the sources by a relative path - keep the repository layout |

## Literature to Review

The reference implementation supplies no citations. Find, read and cite sources on these topics yourself:

- Ultrasonic time-of-flight ranging - beam width, multipath, temperature dependence of the speed of sound
- Robust filtering of sensor data - median and other order-statistic filters, hysteresis and debouncing
- Presence detection and background models in low-cost robotics
- Motion profiles for position-controlled actuators - trapezoidal and S-curve profiles
- Inertial measurement - accelerometer and gyroscope errors, tilt estimation, complementary filtering
- Vibration measurement and event detection with MEMS accelerometers, and why single-station data cannot identify an earthquake
- Finite state machines in embedded software and their verification by host-side tests
- Human-robot interaction in retail - greeting behaviour, expressiveness, acceptance
- Privacy by design and data minimisation for devices with microphones in public places, and the data protection law of your country
- Information retrieval for short multilingual queries - text normalisation for Arabic and French
- Security of local web services and of device pairing on unencrypted networks

## Limitations

- No bench result exists for this reference implementation. The robot has not been built.
- Every threshold, range and timing is a starting value chosen on paper.
- The servo gives no feedback, so the firmware cannot know whether the head reached its angle or is blocked.
- One ultrasonic cone cannot tell one person from two, a person from a trolley, or count people.
- One inertial sensor on one counter cannot tell why the base moved.
- The DHT22 measures air near the robot slowly and is no safety device.
- Web Control on the robot uses plain HTTP inside the robot's own Wi-Fi, and the board's storage is not encrypted. Physical possession of the robot is control of the robot.
- The dialogue matches words. It does not understand a sentence, and it answers only what it was built to answer.
- Several sentences of the robot were written for this edition and are not yet reviewed by a native speaker; the open-source project keeps them in a separate file.

## Future Improvements

- Build the robot, run the experiments and replace every starting value by a measured one.
- Record real inertial and range traces and feed them to the computer experiment beside the synthetic ones.
- Replace the ultrasonic sensor by a time-of-flight sensor and compare the false greetings.
- Add a current sensor so that the page can show a measured supply current and detect a blocked head.
- Design the housing of the base and measure how it changes the vibration reaching the sensor.
- Add recorded speech reviewed by native speakers, and measure the robot's own noise with sound on.
- Study a doorway sensor and a tested counting rule before any count of entries is shown.
- Serve Web Control over an encrypted link before any use outside a bench.
