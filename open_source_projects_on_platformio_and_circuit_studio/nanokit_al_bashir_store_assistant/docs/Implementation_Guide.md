# Implementation Guide - Al-Bashir Store Assistant Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

How the robot is put together in software, why each part is where it is, and what happens when something fails. The firmware was compiled in a pre-check and its decisions were tested on a computer. **It was not run on hardware.**

## Three programs

```mermaid
flowchart LR
  C([Customer]) --> R[Robot: NanoKit Integrated ESP32]
  C --> W[/Web Control in a browser/]
  W -- typed question --> G[Gateway on the shop's computer]
  G -- "name, price, shelf, available" --> W
  G -- "cue: alive, thinking, reply, done" --> R
  R -- "its own report" --> G
  O([Owner]) -- "password, on that computer" --> G
  O -- "pairing code" --> R
  G --> D[(The shop's list and notices)]
  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
  class C,O start
  class R,G process
  class W,D io
```

| Program | Runs on | Knows | Never knows |
|---|---|---|---|
| Firmware | The robot | Its sensors, its state, the names of its phrases | A product, a price, a quantity, a question's text |
| Gateway | The shop's computer | The list, the notices, the sentences | An angle, a pin, the owner's pairing code |
| Web Control | A browser | What the page it came from tells it | Anything it was not sent |

The line between them is the design: the robot can be left on a counter without holding anything of the shop, and a mistake in a sentence cannot move a motor.

## Inside the firmware

`src/main.cpp` reads the parts and writes the outputs. Every decision is in a header that touches no pin:

| Header | Decision | Tested on a computer |
|---|---|---|
| `presence_logic.h` | Echo time to distance; the median of five; the empty scene; someone present for 700 ms, gone after 3 s | yes |
| `robot_logic.h` | The states, the timeouts, one greeting per approach, what the face and the LED show, what is said about the base | yes |
| `motion_limiter.h` | The commanded head angle under limits of travel, speed and acceleration | yes |
| `motion_classifier.h` | Calibration and the classes of base motion | yes |
| `climate_logic.h` | Warm for a minute; a sensor silent for 15 s | yes |

`loop()` never waits. Each task runs when its time has come:

| Task | Period | What it does |
|---|---|---|
| Web server | every pass | Answers one request |
| Buttons | every pass | Debounces the talk button and the mute switch over 40 ms |
| Ultrasonic sensor | 80 ms | Sends a burst; an interrupt times the echo; no echo within 25 ms is "unknown" |
| Motion sensor | 10 ms | One sample to the classifier, with the note whether the robot itself moves or sounds |
| Climate sensor | 2.5 s | One reading |
| Decisions | 20 ms | The state machine, then the head limiter, the servo pulse and the LED |
| Face | 100 ms | Draws the eyes; the picture is sent to the display one page per pass |
| Report | 2 s | Three lines on Serial for Live Trace |

## The states

```mermaid
flowchart TD
  B([Boot]) --> S{First setup finished?}
  S -- No --> OS[Owner setup: greets nobody]
  S -- Yes --> I[Idle]
  I -- "nobody for 25 s" --> SC[Scan: a slow look left and right]
  SC --> I
  I -- "someone steady for 700 ms" --> A[Approach: turn to them]
  A -- "left since the last greeting, 60 s passed" --> GR[Greet once]
  A -- otherwise --> WT[Waiting]
  GR --> WT
  WT -- "talk button" --> L[Listening: at most 8 s]
  WT -- "typed question" --> T[Thinking: at most 10 s]
  L -- "button released, gateway there" --> T
  L -- "gateway silent" --> OF[Offline: says so]
  L -- "mute switched on" --> MU[Muted: says so]
  T -- "cue reply" --> SP[Speaking]
  T -- "10 s" --> SP
  SP -- "cue done, or 20 s" --> WT
  WT -- "they left, or 30 s" --> I
  OF --> WT
  MU --> WT
  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  linkStyle default stroke:#7894a5,stroke-width:1.4px
  class B start
  class S decision
  class OS,I,SC,A,GR,WT,L,T,SP,OF,MU process
```

Two conditions win over every state: **after hours** (no greeting, no listening; the talk button is answered with "closed") and **fault**.

| State | Face | Status LED |
|---|---|---|
| boot, after hours | sleepy | off |
| owner setup | attentive | slow amber |
| idle, waiting | happy, attentive | slow breathing teal |
| scan | curious | slow breathing teal |
| approach, greet | curious, happy | steady green |
| listening | attentive | quick blue blink |
| thinking | thinking | slow amber |
| speaking | talking | steady white |
| offline | concerned | quick amber blink |
| muted | microphone off | steady red |
| fault | fault | quick magenta blink |

When the robot is not busy with a person, its own condition shows through: a leaning base gives a concerned face and quick amber, a turned base a dizzy face, warm air a warm face and a red-orange light. A muted microphone turns the LED red in every state. In quiet mode the LED is dimmed to a quarter.

## Algorithms in short

```text
range:
    every 80 ms: TRIG high for 10 us; the interrupt notes rise and fall of ECHO
    no fall within 25 ms, or a result outside 3 to 350 cm  ->  unknown
    filtered range = middle value of the last five; fewer than three known  ->  unknown
    a reading counts only while the head stands still and 250 ms after it stopped

presence (per direction: left, centre, right):
    something new = range known AND range <= 120 cm AND range < empty scene - 20 cm
    present  when something new lasted 700 ms;  gone  when nothing new for 3 s
    a direction whose empty scene was not learned never reports anyone

head:
    target from the state machine: +30, 0 or -30 degrees
    each 20 ms the commanded angle moves towards it with speed <= 60 deg/s, acceleration <= 180 deg/s2, inside +-45 degrees
    held still while the base leans or the owner stopped motion
    pulse = 1500 us + 10 us per degree, sent only in a build with motion on

base motion (100 samples per second):
    lean = angle between gravity now and gravity at calibration
    vibration = root mean square of acceleration without gravity over 250 ms
    tilt >= 8 deg for 0.8 s; severe >= 25 deg for 0.5 s; rotation >= 60 deg/s for 0.15 s
    shaking = vibration >= 0.035 g with new energy for 1.5 s (4 s while the robot itself moves or sounds)
    one peak >= 0.25 g that dies away = knock

air:
    reading every 2.5 s; warm when >= 40 C for 60 s; clear below 38 C; no valid reading for 15 s = sensor fault
```

Every number above is a constant in the named header and a starting value. None was tuned on a robot.

## What the robot answers on the network

| Request | Who | Answer |
|---|---|---|
| `GET /` and the files of `web_control/` | anyone on its Wi-Fi | Web Control, from LittleFS |
| `GET /api/state` | anyone on its Wi-Fi | Its state as JSON: state, face, light, greetings, head (commanded angle, driven or not), range (or unknown), air, base motion, microphone, network, shop flags. No value without a source |
| `POST /api/help` | anyone on its Wi-Fi | Marks "staff called" for 20 s: the LED blinks amber |
| `POST /api/owner/login` with `code` | the owner | A session token for 15 minutes without use; five wrong codes lock for a minute |
| `POST /api/owner/action` with `do` and the token | the owner | One of the named actions of [Pairing and recovery](Pairing_and_Recovery.md) |
| `POST /api/cue` with `cue` and the device token | the gateway | `alive`, `thinking`, `reply` or `done` |

## What the gateway answers

| Request | Who | Answer |
|---|---|---|
| `GET /` and the same Web Control files | the shop's computer; other devices with `--lan` | The page |
| `GET /api/state` | the same | Number of products, age of the list, voice on or off, the robot's last report |
| `POST /api/ask` with `text`, `lang`, `session` | the same | `reply`, `intent`, and the public facts of the products named. Never a quantity |
| `POST /api/session/end` | the same | Forgets that customer's last question |
| `POST /api/voice` | the shop's computer only, when voice is configured | The text heard, the reply and its sound |
| `/api/owner/...` | the shop's computer only, signed in | Stock, a sale or restock, notices, import preview, commit, one step back |

## When something fails

| What fails | What the robot does |
|---|---|
| No echo, a loose ECHO wire | Range is unknown. Nobody is greeted. Never "0 cm" |
| Display missing | Goes on without eyes; says so on Serial |
| Motion sensor missing or silent for 0.5 s | Base motion "unavailable"; says nothing about the base; the head still works |
| Motion sensor not calibrated (it was moved at start) | "Uncalibrated" until the owner repeats the calibration |
| Climate sensor silent for 15 s | "Sensor fault"; never a temperature, never "warm" |
| Web files not on the board | The API still works; the page says how to upload the files. The filesystem is never formatted by the firmware |
| Gateway not reachable | After a question by button: "offline" and a pointer to the staff. Typed questions on the robot's own page get the reviewed sentences and the demonstration only |
| No reply cue within 10 s | The timeout sentence |
| Wi-Fi of the shop not reachable at start | Opens its own access point after 8 s |
| A leaning base | The head holds still |
| Power dip when the servo starts | The board restarts and starts centred. The fix is the supply, not the code: [Power](Power.md) |

## Troubleshooting

| You see | Look at |
|---|---|
| `[WEB] LittleFS could not be mounted` | Run `pio run -t uploadfs`; the program and the files are two uploads |
| The page opens, "الجهاز" says no connection | You opened the files from a disk or from the gateway without a robot address. Open `http://192.168.4.1/` on the robot's Wi-Fi |
| Range always unknown | 5 V at the sensor; the divider; TRIG and ECHO swapped |
| Greets nobody | First setup not finished, or the empty scene not learned, or the person stands beyond 120 cm, or the scene was learned with someone in it |
| Greets a shelf | The robot or the shelf was moved after the scene was learned: learn it again |
| "القاعدة مائلة" on a level table | The sensor is not mounted flat, or it was calibrated while leaning: repeat the calibration |
| Shaking reported all the time | The threshold is too low for your counter, or the speaker or a fan shakes the base: measure the noise floor first ([Local vibration monitoring](Local_Vibration_Monitoring.md)) |
| The robot restarts when the head moves | The supply: its rating, the capacitor, the wires |
| The owner's sign-in is refused | Five wrong codes lock it for a minute. A lost code needs the recovery by hand |
| Build error about `ledcAttach` or `ESP_I2S.h` | The platform is not `espressif32 @ 8.0.0`: the code uses the core 3.x functions |
