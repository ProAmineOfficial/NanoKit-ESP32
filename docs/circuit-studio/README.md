# NanoKit Circuit Studio

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

An interactive page for the circuit views of this repository. It opens the generated picture of a project (`images/circuit-view.svg`) and lets a learner:

- select a wire to see which NanoKit Pin and which component pin it joins, and in which direction the signal travels,
- select a part to see all of its wires, or a pad to read what that Pin can do (GPIO, VR address, functions, warnings),
- step through the wiring one wire at a time with **Next wire**, **Back** and **Play**, or with the left and right arrow keys,
- zoom in, and pause the animation.

The page draws nothing itself. Every wire, card and pad comes from the picture that `tools/genius/circuit_view.py` generates from the project `nanokit.yaml`, so the studio can never disagree with the pin tables.

| File | Purpose | Written by |
|---|---|---|
| `index.html`, `studio.css`, `studio.js` | The page. No library and no build step. | hand |
| `studio-data.json` | Project list, the 40 board pins and the power figures. | `python tools/genius/generate.py` (full run) |
| `code-debug.js`, `code-debug.css` | The Code panel with Guided Debug and Live Trace. | hand |
| `code/` (not in Git) | Source, links to the circuit, scenarios and trace rules of every project. | `python tools/source_index.py`; on the site, the deploy workflow |
| `coverage.md` | What the Code panel has for each project. | `python tools/source_index.py` |

## Where the pictures come from

The page looks for a picture in three places, in this order:

1. `views/<project path>/circuit-view.svg` next to the page. The **Deploy NanoKit Documentation** workflow copies every picture there when it assembles the site.
2. `../../<project path>/images/circuit-view.svg`, which works when the repository folder itself is served.
3. The file on the `main` branch of the GitHub repository.

## Board tools

The dock under the picture talks to a NanoKit plugged into USB, in Chrome or Edge on a computer:

| Tool | What it does |
|---|---|
| **Connect** | Asks the browser for the board's port (only the CP210x bridge is listed), restarts the board once and shows *NanoKit Integrated ESP32 of UMT [Pro_Amine IC]* with its chip, flash memory and MAC address. |
| **Upload** | Writes the firmware of the open project. Each file is checked against its SHA-256 before it is sent and read back from the board afterwards. |
| **Monitor** | Shows the Serial output at 115200 baud and sends typed lines. |
| **Driver help** | What to do when the computer does not show the board; the long form is [USB Driver and Connection](../hardware/usb-driver.md). |

| File | Purpose |
|---|---|
| `board-tools.js`, `board-tools.css` | The dock, its sheets and the upload logic. Follows the open project through the `cs:project` event that `studio.js` sends. |
| `vendor/esptool-js/` | [esptool-js](https://github.com/espressif/esptool-js) 0.7.1 by Espressif (Apache-2.0), unmodified. It speaks the ESP32 bootloader protocol and is loaded only when a visitor chooses **Connect**. |
| `../firmware/` on the published site | What PlatformIO built for every project, collected by `tools/firmware_bundle.py` in the **Deploy NanoKit Documentation** workflow. `index.json` lists the projects; each `flash.json` lists the files, their flash addresses and checksums. |

A project with a web interface in `web_control/` has one more part in its bundle: the LittleFS image that
`pio run -t buildfs` built. The **Upload** sheet lists it as *Web interface files*, with a box to leave it out.
Its flash address and the size of its partition are read from the `partitions.bin` of the same build by
`tools/firmware_bundle.py`, which refuses an image that does not fit; no address is written by hand.
Circuit Studio is not the control interface of a project: the Web Control and the Web Control App are served
by the board itself ([master specification, section 11](../../PROJECT_SPECIFICATION.md#11-platformio-embedded-web-control-and-web-control-app-pwa)).

Nothing is compiled in the browser, and PlatformIO stays the build system: the site only carries the
result of `pio run`. A project whose build failed on GitHub has no firmware on the site and the
**Upload** sheet says so.

To try the upload from a local copy, build a project and collect it first:

```bash
pio run -d examples_on_platformio_and_circuit_studio/touch_sensor
python tools/firmware_bundle.py collect --all --out docs/firmware    # docs/firmware/ is ignored by Git
```

The board tools were tested in a browser against a simulated board. Behaviour on a real board
(reset through the USB bridge, upload speed, cable) is confirmed on the bench, not by that test.

## Code, Guided Debug and Live Trace

The circuit stays the stage. **Code** in the toolbar opens the firmware source of the open project beside it,
read-only, and **Debug** in the dock opens the same panel on a trace. The split is resized with the bar
between the two halves (or the arrow keys); on a narrow screen the panel shows one of circuit, code and steps
at a time and keeps the step while you switch.

| Tab | What it shows | What it never does |
|---|---|---|
| **Source** | The files PlatformIO compiles, as they are in the repository. Select a part, a wire or a pad and the lines that use it are marked; select a line with a dot and its part and wires light up. A bus pin lights every wire on that pin. | It does not edit. A change typed in a browser would not reach a board. |
| **Guided debug** | A written walk through the real source: **Next event**, **Previous event**, **Play**, **Pause**, **Restart**, *Stop at this event*. Each step explains the condition and the branch, shows the values after it, and can ask for a prediction first. | It does not run the firmware. The values are illustrative and labelled so; **Previous event** shows the earlier step again and undoes nothing. |
| **Live trace** | The lines the Serial monitor receives, read by the project's rules: what was reported, when this computer received it, and which part the report names. **Pause view** holds the list while the board keeps running; **Return to live** shows what arrived meanwhile. The trace can be exported, with passwords and tokens removed. | It does not connect, reset, upload or send anything. It opens no port of its own: the Serial monitor stays the only reader. |

Two honesty rules are built in:

- **A report is not a measurement.** `[RELAY] Lamp ON (touch)` says that the firmware wrote the pin and printed a line. It does not prove that a relay or a lamp switched. Every event carries that label, and a part lit by an event is marked as inferred from the words of the report.
- **A line of source is named only for a known build.** The page knows which program is on the board only after it uploaded that program itself in the same session, from the same commit as the source it shows. Otherwise an event is shown as a report, and its place in the source appears only on request, marked "not verified".

**Next wire** (Wiring order) steps through the assembly; **Next event** steps through the behaviour of the program. They are separate on purpose.

Breakpoints, single steps and watching variables inside the processor need a JTAG probe and PlatformIO on a computer. Circuit Studio does not offer them: [Hardware debugging with PlatformIO](../software/hardware-debugging.md).

### Where the data comes from

`python tools/source_index.py` writes one `code/<project path>/code.json` per project:

| Part | Source | Maintained by |
|---|---|---|
| Source files | The folders PlatformIO compiles (`src/`, `include/`, and the `code_roots` of a firmware target). Only files that belong to the repository (tracked by Git, or new and not ignored), with a source suffix and without a secret-looking name. | nobody: read from the repository |
| Pin links | Every `symbol:` of a pin in `nanokit.yaml`, with the line that defines the constant and the lines that use it. | nobody: found automatically, for every project |
| Places, scenarios, live rules | `nanokit.trace.yaml` in the project folder. A place is named by its text (`find:`), never by a line number. | the author of the project |

When the source changes under a trace file, the text of a place is no longer found exactly once and the tool
fails for that project, in the pre-commit hook and in the **Genius Validation** workflow. A mark is never
moved by guessing. [coverage.md](coverage.md) lists what every project has; a project without a trace file
still has its source and its pin links.

A short `nanokit.trace.yaml`:

```yaml
trace: 1
anchors:
  relay-write:
    file: src/main.cpp
    find: "digitalWrite(device.relayPin, on ? RELAY_ON_LEVEL : RELAY_OFF_LEVEL);"
    title: Write the relay input
    parts: [relay_module]
variables:
  lamp: { note: "State of the lamp the firmware remembers" }
scenarios:
  - id: lamp-on
    title: A touch switches the lamp on
    start: The lamp is off.
    parts: ["touch_pads.Pad 2 (lamp)"]
    start_values: { lamp: "OFF" }
    steps:
      - at: relay-write
        set: { lamp: "ON" }
        parts: ["relay_module.IN2 (lamp)"]
        signal: { "relay_module.IN2 (lamp)": "HIGH" }
        say: The firmware writes HIGH to Pin 39 / GPIO17.
        ask: { question: "Which level switches this relay on?", options: ["LOW", "HIGH"], answer: 1, why: "This project sets the module to high-level trigger." }
live:
  - id: relay
    title: Relay change reported
    match: '^\[RELAY\] (?<label>.+) (?<state>ON|OFF) \((?<source>touch|web|timer|none)\)$'
    text: "{label}: the firmware reports {state}, caused by {source}."
    anchor: relay-write
    evidence: Reported by the firmware. It does not prove that a relay or a load switched.
    examples: ["[RELAY] Lamp ON (touch)"]
```

Every value in a scenario is the author's illustration and must be consistent with the constants of the
firmware; the repository tests check that for the worked examples. A live rule reads output the firmware
already prints, is written in the syntax a browser reads, and must match each of its `examples`.

To try the panel from a local copy, run `python tools/source_index.py` once (it fills `code/`, which Git
ignores) and serve the repository folder as described below.

The panel was tested in a browser, with a simulated board for the live trace. Nothing in it was tested on
hardware.

## Preview on a computer

Browsers do not let a page read neighbouring files when it is opened with a double-click, so serve the repository folder:

```bash
cd NanoKit-ESP32
python -m http.server 8000
```

Then open <http://localhost:8000/docs/circuit-studio/>. To open a project directly, add its folder after `#`, for example `#examples_on_platformio_and_circuit_studio/touch_sensor`.
