# Registry

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Machine-readable board data used by `tools/genius/generate.py`.

- `nanokit-esp32.yaml` — NanoKit Integrated ESP32 V2020: header pin, GPIO, VR address, functions, and the electrical rules (flash pins, input-only pins, strapping pins, UART0, ADC2 with Wi-Fi) that every project `nanokit.yaml` is validated against.

Numbers come from `assets/images/nanokit-integrated-esp32-pinout-v2020-smd-tht.jpg`; the human-readable copy is `docs/hardware/nanokit-integrated-esp32-pinout.md`. Change the registry first, then the document, and run the generator so every project is re-validated.

The same file also carries two documentation blocks: `power:` holds the supply figures printed on the datasheet (what a computer port, a charger and a battery module can deliver through Pin 11 or Pin 32 and Pin 13 or Pin 14), and `artwork:` holds the top-view picture of the board with the position of all 40 header pads, which `tools/genius/circuit_view.py` uses to draw the animated circuit view of every project.
