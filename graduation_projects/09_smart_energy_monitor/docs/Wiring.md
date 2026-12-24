# Wiring and safety

© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir

**Blocked/TODO — no physical wiring authorized.** The BOM in the README is proposed, not a verified wiring diagram. Confirm each part revision, operating voltage, logic levels, peak current, connector, physical NanoKit header and GPIO using [the registry](../../../registry/nanokit-esp32.yaml) before assigning pins. Do not use flash or boot-strapping pins, drive input-only pins, or use ADC2 analog reads during Wi-Fi. ESP32 GPIO is not 5 V tolerant. Never power motors/servos/pumps from GPIO; use rated separate supplies, common reference where appropriate, suitable protection, and physical emergency stop for motion projects. Disconnect power before changing wiring. Work with low-voltage prototypes and guarded moving parts. No direct mains, spindle or laser in this baseline.

| Component | Exact revision | Pin / GPIO | Evidence |
|---|---|---|---|
| DC voltage and current sensor | TODO | Unassigned | Pending |
| low-voltage test load | TODO | Unassigned | Pending |

Record measured rails and current limits, wiring photographs, and supervisor approval before enabling hardware. Genius diagrams must be regenerated from a validated manifest; do not treat placeholders as wiring instructions.
