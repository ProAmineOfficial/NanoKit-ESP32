# Vision Node - Camera-Based Lane-Following Robot

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

A second PlatformIO project for an **ESP32-CAM board (AI-Thinker pin map, OV2640 camera)**. It is not a NanoKit: its pins are listed in `include/camera_pins.h` and are not validated by the Genius generator.

- Takes 160 x 120 grayscale pictures, scans eight rows of the lower part for the two lane lines and sends `$L,<sequence>,<offset>,<confidence>*<checksum>` on its GPIO14 at 115200 baud.
- Shares `../include/lane_logic.h` with the motor controller through `build_flags = -I../include`, so both boards use one definition of the frame.
- Has no connection to the motor driver. When the camera fails it stays silent, and the motor controller stops on the stale link.

```bash
cd camera_node
pio run
pio run --target upload      # through a USB-serial adapter, GPIO0 held LOW while the board resets
pio device monitor -b 115200
```

Status: compiles; not yet tested with a camera.
