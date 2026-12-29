# Example Template

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Template for new focused PlatformIO examples. Copy `examples_on_platformio_and_circuit_studio/ultrasonic_distance/` and replace its content; the layout below is what the generator and the catalogs expect.

```text
example_name/
├── README.md            # keep the GENIUS:PIN_MAP markers under "## NanoKit Pin Mapping"
├── nanokit.yaml         # describe the hardware here (schema: tools/genius/README.md)
├── nanokit.trace.yaml   # optional: a guided walk through the code for Circuit Studio (see below)
├── platformio.ini
├── src/main.cpp         # name pin constants exactly as the manifest `symbol:` fields
├── docs/Wiring.md       # keep the GENIUS:CONNECTION_TABLE markers under "## Connection Table"
├── docs/Implementation_Guide.md
├── images/              # circuit-view.svg, connection-diagram.md and system-diagram.md are generated
├── .genius/             # generated validation report
├── include/ lib/ test/ assets/   # README.md in each until real content exists
```

Minimal `nanokit.yaml`:

```yaml
genius: 1
name: Example Name
category: example
status: complete
board: nanokit-esp32
summary: One sentence.
components:
  - id: led
    name: External LED
    kind: display
    status: confirmed
    power: { rail: none }
    pins:
      - { pin: Anode, gpio: 2, dir: out, symbol: LED_PIN, note: "Onboard LED pin, safe first output" }
      - { pin: Cathode, rail: GND }
```

Then run `python tools/genius/generate.py --project examples_on_platformio_and_circuit_studio/example_name` and `python tools/update_repository_index.py`.

## Code panel of Circuit Studio

The `symbol:` of each pin is enough for Circuit Studio to show the source beside the circuit and to link the constant to its part. When the example has a decision worth walking through, add `nanokit.trace.yaml`:

```yaml
trace: 1
anchors:
  led-on:
    file: src/main.cpp
    find: "digitalWrite(LED_PIN, HIGH);"     # one line of the source, exactly as written; never a line number
    title: Switch the LED on
    parts: ["led.Anode"]
variables:
  led: { note: "Level the firmware wrote to the pin" }
scenarios:
  - id: first-blink
    title: The first blink
    start: The board has just started and the LED is off.
    start_values: { led: "LOW" }
    steps:
      - at: led-on
        set: { led: "HIGH" }
        signal: { "led.Anode": "HIGH" }
        say: The firmware writes HIGH to Pin 17 / GPIO2 and the LED lights.
```

Run `python tools/source_index.py --project examples_on_platformio_and_circuit_studio/example_name`. It fails when a `find:` text is not found exactly once, so the walkthrough can never point at the wrong line. Values in a scenario are illustrations that must agree with the firmware; they are not measurements. The full format is in [`docs/circuit-studio/README.md`](../../docs/circuit-studio/README.md#code-guided-debug-and-live-trace).
