# Bring-Up and First Physical Tests - Al-Bashir

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

The order in which a new robot is brought to life, one part at a time, with what you must see before the next step. **None of these steps has been done yet: this page is the plan for the first bench session, and its result column is yours to fill in.**

Work with the supply and the USB cable disconnected whenever a wire changes. Keep the servo and the amplifier unplugged until their step.

## Before any part is connected

| # | Test | You must see |
|---|---|---|
| 0.1 | Upload the firmware and the Web Control files to the bare board, as delivered (`AL_BASHIR_BENCH_MOTION=0`, `AL_BASHIR_BENCH_AUDIO=0`) | `[BOOT]` on the Serial Monitor; the three `[OWNER]` lines once; `[HEAD] restricted bring-up mode`; `[WEB] LittleFS mounted.` |
| 0.2 | Join the robot's Wi-Fi and open `http://192.168.4.1/` | The demonstration; under "الجهاز" the label "مباشر · ما أرسلته اللوحة" |
| 0.3 | Read the device page with nothing connected | Range "غير معروفة"; air sensor "الحسّاس لا يجيب" after 15 s; motion sensor "غير متاح". Nothing shows a made-up value |

## Restricted bring-up mode (USB only)

In this mode the head angle is calculated and shown, and no pulse leaves the board.

| # | Part | Test | You must see |
|---|---|---|---|
| 1 | I2C bus | Run the repository's I2C Scanner example with the display and the motion sensor connected | Two addresses. Write them down; the firmware expects 0x3C and 0x68 |
| 2 | Display | Start the firmware | `[FACE] display answered at 0x3C`; two eyes; a blink every few seconds |
| 3 | Motion sensor | Leave the robot untouched for 2 s after start, then read "الجهاز" | "القاعدة مستقرة"; lean near 0. Then lift one side by about 10 degrees for a second: "القاعدة مائلة" and `[EVENT] base motion: tilt` on Serial |
| 4 | Climate sensor | Compare with a room thermometer | A temperature within what the sensor's data sheet promises; an age that counts up between readings |
| 5 | Owner | Sign in under "صاحب المحل" with the pairing code and press "إنهاء الإعداد" | `[STATE] idle`. Before this the robot stays in `owner-setup`: it greets nobody, says nothing and ignores the talk button |
| 6 | Buttons | Press the talk button; move the mute switch | `[STATE] listening`, then back; with mute: LED red, `mic muted`, and the button no longer starts listening |
| 7 | Status LED and sentences | Watch the states of step 6; lean the base again | The colours and rhythms of the [Implementation guide](Implementation_Guide.md); `[SAY] tilt-mild` once, and `[SAY] recovered` once when it stands again |
| 8 | Ultrasonic sensor | **First measure the divider: under 3.4 V at Pin 2 / GPIO34 with ECHO high.** Then hold a flat board at 30, 60 and 100 cm | The three distances within a few centimetres; "غير معروفة" when pointing into the open room |
| 9 | Empty scene and greeting | "تعلّم المشهد الفارغ" with nobody there; then step in front at about 80 cm | One `[EVENT] greeting 1 | sector 1`; no second greeting while you stay; a new one after you left for a minute |

## Supply check, then motion

| # | Test | You must see |
|---|---|---|
| 10 | Connect the regulated 5 V supply ([Power](Power.md), configuration B) with the servo plugged in and **its horn removed**. Measure the 5 V at the servo connector | A steady 5 V; the board does not restart |
| 11 | Build with `AL_BASHIR_BENCH_MOTION=1`, horn still removed | `[HEAD] servo output on, centred`; with a scope or logic analyser on Pin 37 / GPIO26: 50 Hz, 1.5 ms |
| 12 | "توسيط الرأس", then fit the horn and the bracket at the centre | The head looks straight ahead |
| 13 | Let the robot look around (it does so about every 25 s when alone) | A slow turn to about 30 degrees each side; no knock at the ends; no restart; the cable is not pulled |
| 14 | Block the head gently by hand during a turn while watching the 5 V | No restart; note the current |
| 15 | Lean the base by more than 8 degrees | The head stops turning until the base stands again |

## Sound, last

| # | Test | You must see |
|---|---|---|
| 16 | Connect the amplifier, the speaker and the microphone. Build with `AL_BASHIR_BENCH_AUDIO=1` | `[AUDIO] I2S started` |
| 17 | Hold the talk button and speak | `microphoneLevel` in `http://192.168.4.1/api/state` rises and falls with your voice. That number is all the firmware does with the microphone |
| 18 | Store one approved clip as `web_control/clips/welcome.wav` (16 kHz, mono, 16 bit), upload the files, trigger a greeting | The clip is played; during it the base vibration is marked as the robot's own |

## With the shop's computer

| # | Test | You must see |
|---|---|---|
| 19 | Link the gateway ([Pairing and recovery](Pairing_and_Recovery.md)) | "حاسوب المتجر يجيب" on the device page |
| 20 | Type a question on the gateway's page | The robot shows the thinking face, then the talking face; `[STATE] thinking`, `speaking` |
| 21 | Stop the gateway and press the talk button | After the button is released: the offline sentence, an amber blinking LED |
| 22 | Shake the counter for a few seconds | A private notice on the owner's page of the gateway: vibration, cause unknown |

## What counts as passed

A step is passed when you saw what its row names, on your robot, and wrote down the date and the values. Change a part's `status:` in `nanokit.yaml` from `proposed` to `confirmed` only then, and run the generator. Until every row is passed the project stays **bench development**.
