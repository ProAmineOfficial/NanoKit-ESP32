# Hardware Debugging with PlatformIO

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Stopping the processor at a line, stepping through the code and watching variables is called hardware
debugging. This page says what it needs on the NanoKit Integrated ESP32, which pins it takes, and why Circuit
Studio does not offer it.

**Status: not tested.** No debug probe was connected to a NanoKit for this page. The pin numbers come from the
board registry of this repository and from the PlatformIO documentation; the steps describe how PlatformIO is
set up for an ESP32 and still have to be confirmed on a bench before anyone relies on them.

## Three different things

| | What it shows | What it needs | Where |
|---|---|---|---|
| **Guided Debug** | A written walkthrough of the real source, with values chosen to show each decision. The firmware is not running. | Nothing. | [Circuit Studio](../circuit-studio/README.md), Debug in the dock |
| **Live Trace** | What the running firmware reports on Serial, with the time the computer received it. A report is not a measurement. | The USB cable and the Serial monitor. | Circuit Studio, Live trace |
| **Hardware debugging** | The processor itself: breakpoints, single steps, variables, the call stack. | A JTAG probe, four pins, PlatformIO on a computer. | PlatformIO, described here |

## Why the USB port is not enough

The USB port of the board is a Silicon Labs CP210x USB-to-UART bridge
([USB Driver and Connection](../hardware/usb-driver.md)). It carries Serial data and the two reset lines.
It cannot halt the processor or read its memory, so neither a browser nor the Serial monitor can set a
breakpoint. The ESP32-D0WD of the NanoKit has no USB debug interface of its own. Hardware debugging goes
through the JTAG pins of the chip and a separate probe.

## The four JTAG pins

| JTAG signal | ESP32 name | GPIO | NanoKit Pin | Note from the board registry |
|---|---|---|---|---|
| TDI | MTDI | GPIO12 | Pin 33 | Must not be pulled high at reset (selects 1.8 V flash and prevents boot). |
| TCK | MTCK | GPIO13 | Pin 8 | |
| TMS | MTMS | GPIO14 | Pin 15 | |
| TDO | MTDO | GPIO15 | Pin 9 | Must not be pulled low at boot (disables boot log); keep free of pull-downs. |

The probe also needs GND and the 3.3 V of the board as its voltage reference. Two of the four pins are
strapping pins: check with the probe's documentation that it leaves Pin 33 / GPIO12 low and Pin 9 / GPIO15
high while the board resets.

A project that uses one of these pins cannot be debugged with a probe as it is wired. The Code panel of
Circuit Studio names the pins a project occupies, and the
[coverage table](../circuit-studio/coverage.md) lists it for every project. Moving a signal to another pin
changes the manifest, the firmware and the wiring of that project, and is a design change of its own.

## Setting PlatformIO up

1. Choose a probe that PlatformIO supports for the `esp32dev` board, for example Espressif's ESP-Prog. The
   PlatformIO documentation lists the supported probes on the page of the board and has one page per probe
   with its wiring and its driver.
2. Wire TDI, TCK, TMS, TDO, GND and the voltage reference as that page says. Disconnect everything else
   from Pin 8, Pin 9, Pin 15 and Pin 33.
3. Install the driver the probe's manufacturer provides for your system. Do not switch off the driver
   signature check of Windows and do not install a driver that is not signed.
4. Name the probe in the project's `platformio.ini`. Keep the change local; the repository's environments
   stay as they are.

   ```ini
   [env:nanokit_esp32]
   ; ... the lines of the project ...
   debug_tool = esp-prog
   ```

5. Start a debug session from PlatformIO (in VS Code: **Run and Debug**, *PIO Debug*). PlatformIO builds a
   debug version, starts OpenOCD and GDB, loads the program and stops at the first breakpoint.

## Safety

Halting the processor stops every control loop at once and leaves each output at its last level. A motor
keeps the last PWM value, a heater stays on, a relay stays where it is.

- Never halt a drone that is armed, a robot that is moving or a load that heats. Remove the propellers,
  lift the wheels, disconnect the load.
- NanoKit Drone 4X drives its motor outputs from pins that are not JTAG pins; a halted flight controller
  would keep sending the last pulse to the ESC. This repository's firmware keeps the motor outputs locked at
  the stop pulse, and that lock is not a reason to debug with propellers on.
- A breakpoint inside a Wi-Fi or timing-critical section can make the board restart through its watchdog.

## Why Circuit Studio shows no breakpoint

A control that looks like a breakpoint but only moves a mark in a text would teach something false about
what the board is doing. Circuit Studio therefore offers **Previous event** and **Next event** for the
written walkthrough and shows the reports of the board as reports. If a later version connects to a real
debug backend, the controls appear only where that backend works, and this page will say how it was tested.
