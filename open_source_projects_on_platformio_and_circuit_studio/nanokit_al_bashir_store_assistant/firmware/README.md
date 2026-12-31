# Al-Bashir - Firmware

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

One PlatformIO project for one NanoKit Integrated ESP32. Status: **bench development**. It was compiled in a pre-check with the same Arduino-ESP32 core; `pio run` runs in GitHub Actions. It was never run on the robot.

| Folder | What it holds |
|---|---|
| `src/main.cpp` | Connects the parts to the decisions: pins, interrupts, timing, Wi-Fi, the web server and its API, the report on Serial |
| `include/al_bashir_pins.h` | Every board Pin as a named constant (the `symbol:` of `nanokit.yaml`), the I2C addresses and the bench switches |
| `include/robot_logic.h` | The state machine: one greeting per approach, the talk button, every timeout, what the face and the LED show |
| `include/presence_logic.h` | Echo time to distance, the median of five, the empty scene, when someone counts as present |
| `include/motion_limiter.h` | Angle, speed and acceleration limits of the head |
| `include/motion_classifier.h` | Calibration and classes of the base motion from the MPU-6050 |
| `include/climate_logic.h` | Warm air that lasts, and a sensor that stopped answering |
| `include/drivers.h` | Small drivers written for this project: MPU-6050, SSD1306 face, DHT22, and the bench-only I2S audio |
| `web_control/` | Web Control and Web Control App, stored on LittleFS |
| `test/test_logic.cpp` | Tests of the five logic headers on a computer |

The five logic headers touch no pin and include no Arduino header. That is why the same files that run on the board are tested on a computer.

## Build and upload

```bash
pio run                      # the program
pio run -t buildfs           # the Web Control files
pio run -t upload            # write the program
pio run -t uploadfs          # write the Web Control files; again after every change in web_control/
pio device monitor -b 115200
```

The first start prints the owner's pairing code, the Wi-Fi password of the robot and the token for the shop's computer on the Serial Monitor, once. Read [Pairing and recovery](../docs/Pairing_and_Recovery.md) before the first start.

## The two bench switches

`platformio.ini` builds with `AL_BASHIR_BENCH_MOTION=0` and `AL_BASHIR_BENCH_AUDIO=0`. In that state the head angle is calculated and reported but no pulse reaches the servo, and no sound is played. Change a switch to `1` only after the step of [Bring-up](../docs/Bring_Up.md) that allows it.

## Tests on a computer

```bash
cd test
g++ -std=c++17 -Wall -Wextra -Werror -I ../include test_logic.cpp -o test_logic && ./test_logic
```

The last line names the number of checks and must end with `0 failed`. These tests prove the decisions. They say nothing about a sensor, a servo or a supply.
