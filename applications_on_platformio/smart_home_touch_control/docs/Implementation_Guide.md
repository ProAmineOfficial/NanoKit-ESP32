# Implementation Guide - Smart Home Touch and Web Control

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar**

## Algorithm

1. Drive the four relay outputs to their off level. Start the Serial Monitor.
2. Calibrate: read each touch pad 32 times and keep the average as its resting value. A pad whose resting value is below 12 is marked unusable and ignored.
3. Mount LittleFS, start Wi-Fi (join the router named in `include/secrets.h`, otherwise open the access point), start the web server.
4. Repeat forever:
   - answer one waiting web request, if any;
   - every 20 ms read the four pads and update each pad's state machine;
   - switch off any load that has reached its maximum on-time;
   - flash the onboard LED once per second.
5. Pad state machine, per pad: *released* becomes *touched* after three readings in a row below 60 % of the resting value (and at least 6 counts below it); the load is toggled at that moment. *Touched* becomes *released* after three readings in a row above 80 %. While released, the resting value follows the readings slowly, so temperature and humidity do not shift the threshold. While touched for three seconds, every load is switched off, once.
6. Every change, from a pad, from the page or from the timer, goes through one function that writes the relay, records the time and the source, and pauses pad reading for 250 ms.

## Flowchart

```mermaid
flowchart TD
  A([Start]) --> B(All relays off)
  B --> C[/Calibrate 4 touch pads/]
  C --> D(Mount LittleFS, start Wi-Fi and web server)
  D --> E{Web request waiting?}
  E -- Yes --> F[/Answer: state, switch one load, or all off/]
  E -- No --> G{20 ms since last pad reading?}
  F --> G
  G -- No --> M{Any load past its maximum on-time?}
  G -- Yes --> H[/Read 4 pads/]
  H --> I{Pad newly touched for 3 readings?}
  I -- Yes --> J(Toggle that load, source = touch)
  I -- No --> K{Pad held for 3 seconds?}
  J --> M
  K -- Yes --> L(All loads off)
  K -- No --> M
  L --> M
  M -- Yes --> N(Switch it off, source = timer)
  M -- No --> E
  N --> E

  classDef start fill:#17303b,stroke:#61cef3,stroke-width:1.8px,color:#f3fbff
  classDef process fill:#1a2631,stroke:#7b9bb0,stroke-width:1.6px,color:#f4f8fb
  classDef decision fill:#362f18,stroke:#e0c45b,stroke-width:1.8px,color:#fff9de
  classDef io fill:#15313c,stroke:#43d5ca,stroke-width:1.8px,color:#f3fffd
  class A start
  class E,G,I,K,M decision
  class B,D,J,L,N process
  class C,F,H io
  linkStyle default stroke:#7894a5,stroke-width:1.4px
```

## Pseudocode

```text
set all relay pins to OFF
for each pad: rest = average of 32 readings; usable = rest >= 12
mount filesystem; start network; start web server

repeat forever:
  handle one web request:
    GET  /api/state      -> send state
    POST /api/device     -> set_device(id, on/off/toggle, source = web); send state
    POST /api/all-off    -> set every device off (source = web); send state
    anything else        -> send the file from LittleFS

  every 20 ms, for each usable pad (skipped for 250 ms after a relay moved):
    value = read pad
    if released and value < 60 % of rest for 3 readings:
        touched; set_device(toggle, source = touch)
    if touched and value > 80 % of rest for 3 readings:
        released
    if touched for 3 s and not handled yet:
        set every device off (source = touch)
    if released: let rest follow value slowly

  for each device that is on with a time limit:
    if on longer than the limit: set_device(off, source = timer)

set_device(device, on, source):
  if state would not change: return
  write relay pin; remember time and source; pause pad reading 250 ms; print a line
```

## Components List

| Component | Role | Key values |
|---|---|---|
| NanoKit Integrated ESP32 | Controller, Wi-Fi access point or station, web server | 3.3 V logic, 10 touch channels of which 4 are used |
| 4-channel relay module (HW-280) | Isolates and switches the loads | 5 V coils, about 70 mA each, contacts marked 10 A 250 V AC, trigger jumpers on H |
| 4 coins | Touch pads | Any metal piece of similar size |
| Contactors | Switch the oven and the air conditioner | Rated for the load, coil switched by relays 1 and 4 |
| Web page in `web_control/` | Second way to switch, in English and Arabic | 3 files, no library, about 20 kB |

## Testing

Low-voltage side only, nothing on the relay terminals.

1. **Calibration.** Reset the board with your hands away from the coins. Expected: four `[TOUCH]` lines with a resting value each. A pad reported as disabled has a short, a missing wire, or a hand on it.
2. **Touch.** Touch each coin once. Expected: the matching relay clicks, its LED on the module lights, and the Serial Monitor prints `[RELAY] ... ON (touch)`. Touch again: off.
3. **No false touches.** Leave the board alone for five minutes with all relays on, then all off. Expected: no `[RELAY]` line. If one appears, shorten the wires or raise `TOUCH_CONFIRM_SAMPLES`.
4. **Relay noise.** Switch one channel on and off twenty times by touch. Expected: no other channel changes.
5. **Long hold.** Switch two loads on, then hold any coin for three seconds. Expected: `[TOUCH] Long hold: all loads off.`
6. **Reset behaviour.** Press the reset button while two relays are on. Expected: both drop out at once and stay off after the restart; no relay clicks during the restart.
7. **Page.** Join the network, open the page, tap each switch. Expected: relay, module LED and page agree. Touch a coin: the page follows within about a second.
8. **API.** `curl http://192.168.4.1/api/state` and `curl -X POST -d "id=tv&state=toggle" http://192.168.4.1/api/device`.
9. **Network loss.** Switch the phone's Wi-Fi off. Expected: the loads keep their state, the coins still work, and the page shows "Board not reachable" when it is reopened without a connection.
10. **Safety timer.** Set `OVEN_AUTO_OFF_MS` to one minute for the test, switch the oven channel on, wait. Expected: `[SAFETY] Oven reached its maximum on-time.` Put the value back.

Without a board, `python test/mock_board.py` serves the same page and API on a computer.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| A pad is reported as disabled | A finger was on the coin at start-up, or the wire touches something conductive | Reset with hands away; check the wire |
| A pad switches by itself | Wire too long or next to a relay wire; resting value drifting fast | Shorten and separate the wires; raise `TOUCH_CONFIRM_SAMPLES` or lower `TOUCH_PRESS_PERCENT` |
| A pad does not react | Coin too small or insulated by tape; threshold too strict | Touch bare metal; raise `TOUCH_PRESS_PERCENT` towards 70 |
| Relay LED glows weakly, relay does not click | 3.3 V is not enough for this module's input, or the coil supply sags | Check the jumpers are on H; power from a charger; try the module's own 5 V supply |
| A relay clicks during reset | Module is in low-level trigger mode | Move the jumpers to H, or follow the low-level note in [Wiring.md](Wiring.md) |
| Board restarts when relays switch | Supply too weak for four coils and Wi-Fi | Use a 5 V charger of 1 A or more, or a separate supply for the module |
| Page says the web files are missing | `uploadfs` was not run | `pio run --target uploadfs` |
| Page cannot be opened | Phone is on another network, or mobile data took over | Join `NanoKit-SmartHome`, switch mobile data off, open `http://192.168.4.1` |
| Page shows "Board not reachable" | Board lost power or the phone left its network | Check the heartbeat LED; rejoin the network |

## Learning Notes

- A touch pin measures how long a tiny charge takes to move; a finger adds capacitance, so the reading **falls**. The absolute number means nothing by itself, which is why the firmware compares each reading with that pad's own resting value.
- Two thresholds with a gap between them (60 % and 80 %) stop a reading that hovers near one threshold from toggling the load again and again. The same idea is called hysteresis in thermostats.
- Asking the board for the state once per second is the simplest way to keep a page in step with hardware. It costs a second of delay; a WebSocket removes the delay at the price of a library and more code.
- When two inputs can change the same thing, give the thing one owner and one function that changes it. Here the board owns the state and `setDevice()` is the only place that writes a relay.
- Safety that depends on the network is not safety. The start-up state, the timer and the long hold all work with no browser and no Wi-Fi.

## Exercises

1. Add a fifth card to the page that shows how many times each load was switched today.
2. Give the lamp a "switch off after 30 minutes" option that can be turned on and off from the page.
3. Store the names of the four loads in flash with `Preferences` and let the page rename them.
4. Replace polling with Server-Sent Events or a WebSocket, and measure how fast the page now follows a touch.
5. Add a password to the API and discuss why this is still not enough to expose the board to the internet.

## PDF Ready Notes

This guide uses plain Markdown headings, tables and one Mermaid diagram, so it exports cleanly to PDF.
