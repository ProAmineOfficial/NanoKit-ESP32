// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir - every board Pin the robot uses, and the switches that keep unverified parts off.
//
// Each constant is the `symbol:` of one pin in nanokit.yaml; the Genius generator checks that the two agree.
// Nothing here was tested on hardware yet: every assignment is PROPOSED from the board registry (no flash Pin, no
// USB-serial Pin, no JTAG Pin, no strapping Pin for a part). UART2 on Pin 39 / GPIO17 and Pin 40 / GPIO16 is left
// free for an optional doorway radar.
#pragma once

#include <stdint.h>

// ---- the I2C bus of the base: face display (head) and IMU (base) ---------------------------------------------
constexpr uint8_t I2C_SDA_PIN = 21;        // NanoKit Pin 23, GPIO21. I2C0 data of the board; shared by the OLED and the MPU-6050.
constexpr uint8_t I2C_SCL_PIN = 22;        // NanoKit Pin 18, GPIO22. I2C0 clock of the board.

// ---- the moving head --------------------------------------------------------------------------------------------
constexpr uint8_t PAN_SERVO_PIN = 26;      // NanoKit Pin 37, GPIO26. Plain output with no role at boot: the servo gets no stray pulse during reset.
constexpr uint8_t RANGE_TRIG_PIN = 4;      // NanoKit Pin 10, GPIO4. Output for the 10 us trigger pulse of the HC-SR04.
constexpr uint8_t RANGE_ECHO_PIN = 34;     // NanoKit Pin 2, GPIO34. Input only, which suits ECHO; the 5 V pulse arrives through a divider.
constexpr uint8_t LED_RED_PIN = 25;        // NanoKit Pin 3, GPIO25. PWM for the red part of the status LED, through its own resistor.
constexpr uint8_t LED_GREEN_PIN = 33;      // NanoKit Pin 20, GPIO33. PWM for the green part.
constexpr uint8_t LED_BLUE_PIN = 32;       // NanoKit Pin 7, GPIO32. PWM for the blue part.

// ---- the fixed base -----------------------------------------------------------------------------------------------
constexpr uint8_t CLIMATE_DATA_PIN = 27;   // NanoKit Pin 19, GPIO27. One-wire data of the DHT22, with a 10 kOhm pull-up to 3.3 V.
constexpr uint8_t TALK_BUTTON_PIN = 36;    // NanoKit Pin 5, GPIO36. Input only: the talk button pulls it to GND, a 10 kOhm resistor pulls it up.
constexpr uint8_t MIC_MUTE_PIN = 39;       // NanoKit Pin 4, GPIO39. Input only: reads the position of the microphone mute switch (LOW = muted).
constexpr uint8_t AUDIO_BCLK_PIN = 18;     // NanoKit Pin 38, GPIO18. I2S bit clock, shared by the microphone and the amplifier.
constexpr uint8_t AUDIO_WS_PIN = 19;       // NanoKit Pin 16, GPIO19. I2S word select, shared by the microphone and the amplifier.
constexpr uint8_t AUDIO_OUT_PIN = 23;      // NanoKit Pin 24, GPIO23. I2S data to the MAX98357A amplifier.
constexpr uint8_t AUDIO_IN_PIN = 35;       // NanoKit Pin 6, GPIO35. Input only: I2S data from the INMP441 microphone.
constexpr uint8_t HEARTBEAT_LED_PIN = 2;   // NanoKit Pin 17, GPIO2. The onboard LED: one short flash per second while the firmware runs.

// ---- addresses on the I2C bus: the usual ones of these parts, to be confirmed with the I2C Scanner example ------
constexpr uint8_t OLED_I2C_ADDRESS = 0x3C;
constexpr uint8_t IMU_I2C_ADDRESS = 0x68;

// ---- bench-test switches ------------------------------------------------------------------------------------------
// Parts that only measure or show are on. Parts that move or make sound stay OFF until the supply was checked with
// the real servo, amplifier and speaker (docs/Power.md): the robot then runs its restricted bring-up mode, in which
// the head angle is calculated and reported but no pulse reaches the servo, and no sound is played.
#ifndef AL_BASHIR_BENCH_MOTION
#define AL_BASHIR_BENCH_MOTION 0           // 1: the servo is driven (after the supply and the bracket were checked)
#endif
#ifndef AL_BASHIR_BENCH_AUDIO
#define AL_BASHIR_BENCH_AUDIO 0            // 1: I2S is started; approved clips in /clips are played, the microphone level is read
#endif
#ifndef AL_BASHIR_ENABLE_DISPLAY
#define AL_BASHIR_ENABLE_DISPLAY 1
#endif
#ifndef AL_BASHIR_ENABLE_IMU
#define AL_BASHIR_ENABLE_IMU 1
#endif
#ifndef AL_BASHIR_ENABLE_RANGE
#define AL_BASHIR_ENABLE_RANGE 1
#endif
#ifndef AL_BASHIR_ENABLE_CLIMATE
#define AL_BASHIR_ENABLE_CLIMATE 1
#endif
