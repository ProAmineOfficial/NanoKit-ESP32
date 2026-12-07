# Hardware

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

NanoKit hardware notes, board documentation, and pinout references.

## References

| Document | Purpose |
|---|---|
| [NanoKit Integrated ESP32 Pinout Reference](nanokit-integrated-esp32-pinout.md) | Official repository pinout table, GPIO restrictions, wiring template, and recommended pin choices. |
| [USB Driver and Connection](usb-driver.md) | The USB bridge of the board, installing its signed driver on Windows, which name appears where, and connecting from the browser. |

## Documentation Rule

Every example or application that uses external wiring must document:

- NanoKit pin number
- ESP32 GPIO number
- Component pin
- Signal purpose
- Electrical notes
- Warnings and restrictions

Use this mapping format:

```text
NanoKit Pin -> GPIO -> Component Pin -> Description
```
