# Software

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Software architecture and tooling documentation for NanoKit-ESP32.

## Standards

| Document | Purpose |
|---|---|
| [PlatformIO Example Standard](platformio-example-standard.md) | Required structure, documentation, GPIO mapping, code quality, and Definition of Done for every official PlatformIO example. |
| [Hardware Debugging with PlatformIO](hardware-debugging.md) | What breakpoints and single steps need on the NanoKit (a JTAG probe, four pins, PlatformIO), which projects occupy those pins, and why Circuit Studio offers Guided Debug and Live Trace instead. Not tested on hardware. |

## Firmware Baseline

Official examples use:

- PlatformIO
- Arduino framework for ESP32
- C++
- Markdown documentation
- Normal ESP32 GPIO numbers in source code

Do not use UMT SDK code or Virtual Register API code in official PlatformIO examples.
