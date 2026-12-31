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
| `release.js`, `catalog.js` | Which release this page belongs to, how it follows a newer one, and the project list by stable category id. | hand |
| `parts.json`, `board.json`, `board-top.webp`, `parts/` | The shared parts library: one entry, one original 3D model (`.glb`) and one transparent still picture (`.webp`) per part type; the board's pins and pad positions. | `python tools/parts_library.py` |
| `parts.js`, `parts-viewer.js`, `parts.css` | The part preview and its small WebGL viewer. No library. | hand |
| `parts-coverage.md` | Which parts have a model, which are on the board, which have no picture, and where each is used. | `python tools/parts_library.py` |
| `design.js`, `editor.js`, `editor.css` | Your own projects: the design logic (also run under Node by the tests) and the project bar with its dialogs. | hand |
| `debug-dock.js`, `debug-dock.css` | The six controls of a guided lesson above the board dock. | hand |
| `views/<project>/design.json` (not in Git) | The wiring of each project as data, copied from its `.genius/design.json`. | the deploy workflow; `python tools/site_release.py local` |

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

## What a part looks like

Rest the pointer anywhere on a component card (its header, a pin row or the empty space), tap it, or focus it and press Enter. The model of the part comes out of the card and floats beside it without a backdrop, and the wires and pads of that part light up; the circuit underneath neither moves nor disappears. Move onto the model to keep it, or pin it: then it can be turned (drag, the buttons, or the arrow keys), zoomed (`+` and `-`), shown moving where the part has a motion, and closed with its button or Escape. Opening another project removes the preview.

- The models are **original drawings** made for this repository from simple shapes (`tools/parts3d/`). Each says whether it is *illustrative* (what such a part commonly looks like; nothing was measured on a specific unit, and it is not the exact model of any product) or *nominal* (dimensions from a datasheet named in the library). Today every model is illustrative. A motion of a model is an illustration too, never a measurement.
- A part on the NanoKit board itself has no model of its own: the preview shows the board and marks the place. The place of the onboard LED on the board picture is not recorded in the registry yet, so the preview marks Pin 17 / GPIO2 and says so.
- Without WebGL, or when a model does not load, the still picture of the part is shown. One preview is open at a time, a model is fetched when first needed, and nothing is drawn while nothing changes.
- [`parts-coverage.md`](parts-coverage.md) lists real 3D models, illustrative 3D models, onboard highlights, parts without a picture and missing assets separately.

To add a part: one entry in [`registry/parts.yaml`](../../registry/parts.yaml), one function in `tools/parts3d/models.py`, then `python tools/parts_library.py`.

## Your own projects

The projects of the repository are read-only here. The project bar above the picture works on designs of your own:

| Tool | What it does |
|---|---|
| New project | A blank design on the NanoKit Integrated ESP32 board. |
| Open or import | Your designs in this browser (*My projects*, a list of its own beside the official ones), and import of a `.nanokit.json` file. |
| Make a copy | An editable copy of the open official project, with its own identity; it remembers the project and release it came from. A project with more than one board opens for reading only, and the page says why. |
| Save, Save as | A design saves itself a moment after every change; the bar shows *Saved in this browser at ...*, *Unsaved changes* or *Not saved* with the reason and **Try again**. |
| Undo, Redo | Every edit, also with Ctrl+Z and Ctrl+Shift+Z. |
| Add a part | The searchable parts library. |
| Wiring table | Every terminal with an ordinary select for its board Pin, and the choice of a divider or level shifter for a 5 V line. It does everything the picture does, for the keyboard and for screen readers. |
| Check the design | Things to fix and things to read (below). |
| Name, notes and files | Name, a sentence, your name, notes, and optional source files that travel with the design as text. |
| Export | **Project file (.nanokit.json)**, or **PlatformIO & Circuit Studio (.zip)**. |

On the picture, press a terminal row of a card and then a lit pad on the board, or drag from the row to the pad. Pads that the terminal cannot use are not lit, and choosing one says why. Select a card to move it up, down or to the other side of the board, or to remove it.

**Where a design lives.** In this browser only (IndexedDB), with a recovery copy of the last change. There is no account and no server, and saving never writes to GitHub. Clearing the browser's site data, or a private window that closes, removes your designs: export the ones you want to keep. A newer release of the page never clears them and never reloads over an unsaved change.

**The project file.** `format: nanokit-design`, `schema: 1`: board revision, components with their part ids and quantities, the wiring, the side and order of the cards, notes, authorship and optional source files. A file you import is treated as data from somewhere else: it is checked field by field, fields the format does not know are dropped, text stays text, nothing in it is ever run, values that look like stored passwords or keys are not imported, a malformed or oversized file is refused with the reason, and a design that is already in the browser is only replaced after you agree.

**Check the design** compares the design with the board registry and the parts library: two outputs on one line, an output on an input-only Pin, Pins of the board's own flash, boot and USB-serial Pins, a 5 V line into a 3.3 V Pin (a thing to fix until a divider of 1 kOhm and 2 kOhm, the pair this repository's robots document, or a level shifter is put in the line), supply and ground of every part, shared bus lines and I2C addresses. It lists what it does not check (currents and the power budget, pull-ups, the real pinout of your module, anything on mains) and says plainly that a software check cannot certify that a circuit is electrically safe.

**Export for PlatformIO & Circuit Studio** writes a standard project: `nanokit.yaml`, `platformio.ini` (`espressif32 @ 8.0.0`), `src/main.cpp`, `include/`, `lib/`, `test/`, `docs/Wiring.md` with the wiring table, `README.md` with the parts list, the check results, licence and attribution, and the design file. The starter program is marked as generated, names every pin and leaves each one an input, so nothing is switched until you write that code. Copied into the examples folder of a clone, the project passes `python tools/genius/generate.py`. No `web_control/` is written for a design without a web interface.

**No Upload for a design.** No firmware was built for it, and the published firmware of the project it was copied from does not fit a wiring that may have changed, so it is never offered, not even for an unchanged copy. Upload works as before for the official projects. The Code panel says of a copy either that its wiring is still that of the original, or that the source links and lessons of the original are stale for it.

## The six controls of Guided Debug

**Debug** in the board dock opens Guided Debug and unfolds six controls just above the dock: **Restart, Previous, Play, Pause, Next, Stop**, always in this order from left to right.

- Restart returns to the first event and plays from the beginning. Previous and Next pause and move one lesson event (not one wire). Pause freezes the lesson and keeps what is lit. Stop ends the replay, clears what the lesson lit and returns to *Ready* without closing the strip.
- The strip shows the progress, *Event 2 of 9*, and *Ready*, *Playing*, *Paused* or *Finished*. All six are always visible; one that cannot act now is dimmed. The control under the pointer grows and lifts, its neighbours a little, and its name appears above it; the buttons themselves do not move. Tab, the arrow keys, Enter and Space work, Escape closes Debug, and a single tap is enough on a touch screen.
- The strip and the lesson panel are the same lesson: one state and one timer (`code-debug.js`). Closing Debug pauses the lesson and keeps its event; opening it again shows that event in the strip, the panel, the code and the circuit. *Stop at this event* stays an option of the panel.
- The six are there for Guided Debug only, not for Live Trace. A project without a lesson gets a short explanation instead of controls that would play nothing.
- A lesson is a written replay with illustrative values. None of these controls can reset a board, write to the Serial port, start an upload or operate hardware; the strip's script has no way to a port. Stepping the real processor needs a debug probe and PlatformIO ([Hardware debugging](../software/hardware-debugging.md)).

The circuit ends above the dock and above this strip: the picture scrolls inside its own frame, so neither lies over a wire. On a phone the dock follows the canvas instead of floating over it.

## Releases: why the page and its data always fit together

Every deployment publishes the scripts, styles, project list, circuit views, parts and source index of one commit together in `circuit-studio/r/<release>/`, and `index.html` names that folder (`python tools/site_release.py`, run by the deploy workflow). A page therefore never combines the scripts of one revision with the data of another, which is what once left the project list empty in a browser that still held an older script.

- The catalogs have stable ids (`registry/catalog.yaml`), so a renamed directory changes no address. Addresses with a former directory name, with the current one, with the stable id (`#application/smart_home_touch_control`) and with the folder alone all open the project.
- The list says which of four things happened when it is short: nothing matches the search, the repository has no projects, the list did not load (Retry, with the last list it had marked as saved), or the data is of a version this page cannot read.
- When a newer release is published, an open page notices on its next look and moves to it: one reload at most, never during an upload or while the Serial monitor reads, never over an unsaved design (it offers the reload instead), and never in a loop. Nobody has to press F5.
- **The first visit after this change.** A browser that still holds a script of the release before it gets a small stand-in script under the old name, which reloads the page once onto the new layout. The data files of the old layout stay published for one release for the same reason.

## Preview on a computer

Browsers do not let a page read neighbouring files when it is opened with a double-click, so serve the repository folder:

```bash
cd NanoKit-ESP32
python -m http.server 8000
```

Then open <http://localhost:8000/docs/circuit-studio/>. Served this way the page reads the pictures from the project folders. To try the site exactly as it is deployed (one release folder, design descriptions, source index), build it with `python tools/site_release.py local --out /tmp/site` and serve that folder instead. To open a project directly, add its folder after `#`, for example `#examples_on_platformio_and_circuit_studio/touch_sensor`.
