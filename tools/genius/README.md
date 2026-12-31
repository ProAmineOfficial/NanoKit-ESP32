# NanoKit Genius Generator

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

`generate.py` turns one small file per project, `nanokit.yaml`, into validated hardware documentation. It is the automation that the `.genius/` directories reserve space for.

```text
registry/nanokit-esp32.yaml   the board as data (header pin <-> GPIO <-> VR address <-> rules)
<project>/nanokit.yaml        the project hardware as data (components, buses, pins, status)
<project>/src/**              firmware constants, read as evidence
            |
            v  python tools/genius/generate.py
<project>/images/circuit-view.svg           animated wiring picture on the real board artwork, Pin 1-40 numbered
<project>/images/connection-diagram.md      physical wiring, labels "Pin 36 / GPIO5 · TRIG"
<project>/images/system-diagram.md          every component grouped by node and bus
<project>/README.md            (block)      circuit view + NanoKit Pin Mapping table
<project>/docs/Wiring.md       (block)      circuit view + connection table with VR addresses and status
<project>/.genius/VALIDATION_REPORT.md      generator, command, inputs, rules, findings, evidence
<project>/.genius/project.json              the same for machines
docs/circuit-studio/studio-data.json        project list and the 40 board pins for the interactive page (full run only)
```

## Run

```bash
pip install pyyaml
python tools/genius/generate.py              # validate + generate every project
python tools/genius/generate.py --check      # validate only (what CI runs on pull requests)
python tools/genius/generate.py --project examples_on_platformio_and_circuit_studio/ultrasonic_distance
python tools/genius/generate.py --render     # also write SVG next to each diagram when mmdc exists
python -m pytest tools/genius/tests -q       # rule self-tests
```

Exit status 1 when any project has an error, so the pre-commit hook and the GitHub workflow stop.

## Manifest reference (`nanokit.yaml`, schema 1)

```yaml
genius: 1                       # schema version (required)
name: Ultrasonic Distance       # human name (required)
co_developers: [Second Name]    # optional: people who built the project with the author; added to every credit line
category: example               # example | application | open_source | graduation (must match the folder area)
status: complete                # complete | bench-development | in-progress | planned (free text, shown in catalogs)
board: nanokit-esp32            # registry id (required)
summary: One sentence.

firmware:                       # one entry per PlatformIO target; default is a single "main" at "."
  - id: main
    name: NanoKit flight controller      # optional label for diagrams
    role: sole motor authority           # optional, appended to the label
    path: .                              # folder that holds platformio.ini
    code_roots: [src, include]           # scanned for pin constants (relative to path)
    sources: ../other_project/firmware   # optional: folder that holds the sources when `path` only holds a platformio.ini pointing at them
    wifi: false                          # true enables the ADC2-with-Wi-Fi rule

hardware_from: ../other_project # optional: read buses, components, externals and links from that project's manifest;
                                # this manifest must then not declare them (tools/genius/manifest_reference.py)

docs:                           # optional; these are the defaults
  readme: README.md             # must contain the GENIUS:PIN_MAP markers
  wiring: docs/Wiring.md        # must contain the GENIUS:CONNECTION_TABLE markers
  images: images                # where the two diagrams are written

buses:                          # shared buses, declared once, devices attach by id
  - id: i2c0
    type: i2c                   # i2c | spi | uart | i2s | onewire | can
    firmware: main              # optional, defaults to the first firmware
    status: confirmed           # confirmed | proposed | blocked
    speed: 400 kHz              # optional label
    pins:
      - { role: SDA, gpio: 21, symbol: I2C_SDA_PIN, note: "..." }
      - { role: SCL, gpio: 22, symbol: I2C_SCL_PIN }

components:
  - id: hcsr04                  # unique, used in links
    name: HC-SR04 ultrasonic sensor
    kind: sensor                # sensor | actuator | driver | display | storage | comm | power | node | other
    status: confirmed           # confirmed | proposed | blocked
    firmware: main              # optional
    bus: i2c0                   # optional: attach to a declared bus
    address: "0x68"             # optional, I2C address (collisions are detected)
    power: { rail: 3V3 }        # 3V3 | 5V | GND | external | none
    note: Free text shown in the report.
    pins:
      - { pin: TRIG, gpio: 5,  dir: out, symbol: TRIGGER_PIN, note: "..." }
      - { pin: ECHO, gpio: 34, dir: in,  symbol: ECHO_PIN, level: 5V, level_shift: required }
      - { pin: CS,   gpio: null, dir: out }        # allowed only when status is proposed/blocked
      - { pin: VCC,  rail: 3V3 }
      - { pin: GND,  rail: GND }

externals:                      # actors that are not hardware on the board
  - { id: deck, name: Flight Deck browser }

links:                          # logical links drawn in both diagrams
  - { from: deck, to: main, label: "Wi-Fi WebSocket v3", kind: both }   # one | both | dashed | line
```

Pin keys: `pin`, `gpio`, `dir` (`out` | `in` | `bidir`), `type` (`gpio` default | `pwm` | `adc` | `dac` | `touch` | `uart` | `spi` | `i2s` | `i2c`), `symbol`, `note`, `level`, `level_shift` (`required` | `present` | `divider` | `shifter`), `rail`, `header` (optional cross-check of the NanoKit header number).

**YAML note:** a comma inside a flow-style `{ ... }` value starts a new key. Quote notes that contain commas; the generator reports unknown keys so the mistake cannot pass silently.

## Rules

| Rule | Level | Meaning |
|---|---|---|
| `flash-pin` | error | GPIO6-11 (Pin 21, Pin 22, Pin 27-Pin 30) are the internal SPI flash. |
| `input-only` | error | GPIO34/35/36/39 (Pin 2, Pin 6, Pin 5, Pin 4) cannot be `out`, `bidir`, or `pwm`. |
| `uart0-shared` | error | GPIO1/GPIO3 (Pin 25/Pin 26) are the USB-serial console. |
| `strapping` | error / warning / info | GPIO0 is an error; GPIO12 and GPIO15 warn; GPIO2 and GPIO5 are informational. |
| `adc2-wifi` | error / warning | `type: adc` on an ADC2 pin while `wifi: true` is an error; without Wi-Fi it warns. |
| `dac-capable`, `touch-capable`, `adc-capable` | error | The pin lacks that peripheral. |
| `5v-input` | error / warning | A 5 V signal into a GPIO needs `level_shift`; declared shifting still warns so the reader sees it. |
| `double-assigned` | error | Two signals on one GPIO within the same firmware. |
| `header-mismatch` | error | A declared `header:` does not carry that GPIO on NanoKit. |
| `i2c-collision` | error / warning | Same address on one I2C bus (error when both confirmed). |
| `confirmed-needs-gpio` | error | Confirmed hardware without a pin. |
| `blocked-has-gpio` | warning | Blocked hardware that names a pin. |
| `evidence` | error / warning | Manifest GPIO differs from the firmware constant (error) or the symbol is missing (warning). |
| `markers` | warning | README/Wiring lacks the generated-block markers. |

## Circuit view

`images/circuit-view.svg` is drawn by [`circuit_view.py`](circuit_view.py) from the same manifest. It shows the top view of NanoKit Integrated ESP32 with all 40 header pads numbered (Pin 1 top-left, Pin 20 bottom-left, Pin 21 bottom-right, Pin 40 top-right), one card per component beside the pads it uses, and one wire per connection:

| Colour | Meaning | Animation |
|---|---|---|
| cyan | signal from the board (`dir: out`) | dots move from the pad to the component |
| amber | signal to the board (`dir: in`) | dots move from the component to the pad |
| violet | both directions (`dir: bidir`, I2C, one-wire) | dots move back and forth |
| orange / red | 3V3 / 5 V supply (`rail: 3V3`, `rail: 5V`) | dots move from the rail to the component |
| silver | ground (`rail: GND`) | dots move back to the board |
| dashed | `proposed` hardware; short dashes for `blocked` | blocked wires do not move |

How the picture is built, so a manifest can be written with the result in mind:

- A component sits on the side of the header where most of its pins are; rows keep the order of `pins:` in the manifest, so write them in the order they have on the real part.
- `rail:` pins go to the nearest rail pad: GND to Pin 12 or Pin 31, 5 V to Pin 11 or Pin 32, 3V3 to Pin 13 or Pin 14. A wire whose pad is on the other side of the board is routed around the bottom of the board.
- A component attached to a bus (`bus: i2c0`) gets one row per bus pin; a pin with `gpio: null` appears as "not assigned yet" without a wire.
- `externals:` linked to a firmware node (a browser, a PC) are drawn beside the antenna; externals linked to a component (a load behind a relay) are drawn inside that component's card; a link between two components is written on both cards.
- `level_shift:` on a 5 V signal adds a warning mark to the row.
- Firmware with `wifi: true` shows animated waves at the antenna. Projects with several firmware nodes get one board per node.
- `co_developers: [Name]` at the top of the manifest adds the name to the credit line of every generated file.

The artwork and the pad coordinates are data in `registry/nanokit-esp32.yaml` (`artwork:`); the 640 px copy in `tools/genius/assets/` is embedded in each SVG, so GitHub shows the picture inside a README without loading anything else. The file is deterministic: the same manifest gives the same bytes.

### Circuit Studio

[`docs/circuit-studio/`](../../docs/circuit-studio/) is the interactive page of the documentation site. It loads a project's `circuit-view.svg` and lets the reader select a wire, a part or a pad and step through the wiring. The page draws nothing itself; it reads what the generator writes into the picture, so keep these attributes when `circuit_view.py` changes:

| Element | Attributes | Used for |
|---|---|---|
| `<g class="section" data-node>` | firmware node | one board per node |
| `<g class="wire s-<status>">` | `data-pin`, `data-gpio`, `data-component`, `data-label`, `data-signal` (`out`, `in`, `bi`, `gnd`, `v5`, `v33`), `data-order` | the wiring steps and their sentences |
| `<g class="card s-<status>">` | `data-component`, `data-name` | selecting a part |
| `<circle class="hit">` | `data-pin` | selecting one of the 40 pads |

A full run of the generator (no `--project`, no `--check`) also writes `docs/circuit-studio/studio-data.json` with the project list, the pin data of the registry and its `power:` figures. The pre-commit hook and the Repository Index workflow stage it with the other generated files, and the documentation workflow copies every picture into the published site.

## Markers

```markdown
<!-- GENIUS:PIN_MAP:START -->
<!-- GENIUS:PIN_MAP:END -->
```

in `README.md`, and

```markdown
<!-- GENIUS:CONNECTION_TABLE:START -->
<!-- GENIUS:CONNECTION_TABLE:END -->
```

in `docs/Wiring.md`. Everything between the markers is replaced; everything outside is left alone, so prose, wiring order, and electrical notes stay hand-written. The block starts with the circuit view image, followed by the table.

## Code panel of Circuit Studio

The `symbol:` fields of this manifest are also what links code and circuit in Circuit Studio. `python tools/source_index.py` reads every manifest (through `manifest_reference.py`, so a `hardware_from:` project is resolved the same way as here), finds the definition and the uses of each constant in the firmware targets, and adds the places, scenarios and live rules of the project's `nanokit.trace.yaml`. It is a separate tool with its own check (`--check`); the format and the rules are in [`docs/circuit-studio/README.md`](../../docs/circuit-studio/README.md#code-guided-debug-and-live-trace).

## What stays hand-authored

Flowcharts, control loops, and motor layouts describe algorithms rather than pins. They live in `docs/Implementation_Guide.md` and the other `images/*.md` files and are not touched by the generator.

## Parts, catalogs and the design description

- `registry/catalog.yaml` gives the four catalogs their stable identities (`id`, `title`, `folder`, `former_folders`). The generator, the index tools and Circuit Studio read it; no tool carries a directory name of its own. `studio-data.json` has `schema: 2`, the categories, and for every project its identity `<category id>/<folder>` and its parts.
- A component may carry `part: <id>` (a type from `registry/parts.yaml`), `quantity: <n>` and `also: [<id>, ...]`. A missing `part` is a warning, an id that is not in the library an error, `part: none` a deliberate "no picture". An edition with `hardware_from:` inherits them.
- `<project>/.genius/design.json` is the wiring of the project as data, in the order of the circuit view: one entry per component card with its part and, per terminal, the board Pin the picture draws it to. Circuit Studio copies it when a visitor makes an editable copy. A project with more than one board is described in full and marked `editable: false` with the reason, so that a copy never drops a board without saying so. The deploy workflow publishes the file beside the picture as `views/<project>/design.json`.
