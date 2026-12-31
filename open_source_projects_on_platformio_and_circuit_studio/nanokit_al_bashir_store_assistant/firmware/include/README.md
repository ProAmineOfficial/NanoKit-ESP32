# include/

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Headers of the Al-Bashir firmware. `al_bashir_pins.h` is the only place where a board Pin is named. `robot_logic.h`, `presence_logic.h`, `motion_limiter.h`, `motion_classifier.h` and `climate_logic.h` hold decisions only and compile on a computer. `drivers.h` holds the code that talks to the parts.

An optional `secrets.h` with `SHOP_WIFI_SSID` and `SHOP_WIFI_PASSWORD` lets the robot join the shop's own network. It is listed in `.gitignore` and must never be committed. Without it the robot opens its own access point.
