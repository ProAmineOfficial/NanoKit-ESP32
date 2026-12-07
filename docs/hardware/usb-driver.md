# USB Driver and Connection

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

The USB port of the NanoKit Integrated ESP32 is a Silicon Labs CP210x USB-to-UART bridge. It carries
power, firmware uploads and the Serial Monitor. A computer needs the driver of that bridge once; after
that the board appears as a serial port (`COM3` on Windows, `/dev/ttyUSB0` on Linux).

| | |
|---|---|
| USB bridge | Silicon Labs CP210x |
| USB identity | `10C4:EA60` (vendor `10C4`, product `EA60`) |
| Upload speed used by the projects | 921600 baud |
| Serial Monitor speed used by the projects | 115200 baud |

## Windows

1. Plug the board in and open **Device Manager**.
2. If the board is listed under **Ports (COM & LPT)**, the driver is already there. Note the COM number
   and stop here.
3. If it is listed under **Other devices** with a yellow mark, and its properties say
   *"The drivers for this device are not installed. (Code 28)"*, Windows has no driver for the bridge yet.
4. Download the **CP210x Universal Windows Driver** from the
   [Silicon Labs VCP driver page](https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers)
   (tab *Downloads*) and unpack the archive.
5. In Device Manager, right-click the board, choose **Update driver**, then **Browse my computer for
   drivers**, and select the unpacked folder.
6. The board moves to **Ports (COM & LPT)** as *Silicon Labs CP210x USB to UART Bridge (COMx)*.

This driver is signed by Microsoft for Silicon Labs, so Windows installs it without a warning and
without any change to the security settings of the computer.

### Do not switch off driver signature enforcement

Windows checks the signature of every driver package to make sure nobody changed it. A package whose
`.inf` file was edited, for example to show another device name, no longer matches its signature, and
Windows refuses it. Starting Windows with *Disable driver signature enforcement* gets around the
check, but it switches the protection off for every driver on the computer, so no step in this
repository asks for it.

## macOS and Linux

Current versions of both systems usually recognise the bridge without extra software.

- **macOS:** look for a port such as `/dev/cu.usbserial-0001` or `/dev/cu.SLAB_USBtoUART`. If none
  appears, install the macOS VCP driver from the same Silicon Labs page.
- **Linux:** the `cp210x` kernel driver creates `/dev/ttyUSB0`. Your user must be allowed to open
  serial ports: on Debian and Ubuntu, `sudo usermod -aG dialout $USER`, then log out and in again.

## Which name appears where

| Where you look | Name shown | Where the name comes from |
|---|---|---|
| Windows Device Manager, before the driver is installed | the text programmed into the bridge of your board | the board itself |
| Windows Device Manager, under **Ports**, after the driver is installed | *Silicon Labs CP210x USB to UART Bridge* | the `.inf` file of the installed driver |
| Circuit Studio, after **Connect** | *NanoKit Integrated ESP32 of UMT [Pro_Amine IC]* | Circuit Studio |

The name under **Ports** belongs to the driver package, not to the board. Showing the board's own name
there needs a driver package made for the NanoKit: its own USB product ID, assigned by Silicon Labs,
and a Microsoft signature for the package. That package is planned in the board's driver repository,
[Driver-NanoKit-ESP32-of-T.U.M-Pro_Amine-IC](https://github.com/ProAmineOfficial/Driver-NanoKit-ESP32-of-T.U.M-Pro_Amine-IC).
Until a signed release is published there, install the Silicon Labs driver described above: the board
works the same, only the name in Device Manager differs.

## Connect from the browser

[Circuit Studio](https://proamineofficial.github.io/NanoKit-ESP32/circuit-studio/) can talk to the
board directly, in Chrome or Edge on a Windows, macOS or Linux computer. The dock under the board
picture has four tools:

| Tool | What it does |
|---|---|
| **Connect** | Asks the browser for the board's port, restarts the board once and shows its chip, flash memory and MAC address. |
| **Upload** | Writes the open project to the board. The firmware is the one GitHub Actions built with PlatformIO from this repository; every file is checked against its published SHA-256 before it is sent, and read back from the board after it is written. |
| **Monitor** | Shows what the board prints on its serial port at 115200 baud, and sends typed lines to it. |
| **Driver help** | The short form of this page. |

Nothing is installed and nothing leaves the computer: the page reads the firmware from its own site
and talks to the USB port through the browser.

Firmware uploaded this way is built with the repository's default settings. A project that needs your
own Wi-Fi name and password in a `secrets.h` file must be built and uploaded with PlatformIO on your
computer.

## When it does not work

| What you see | What to do |
|---|---|
| The browser's list after **Connect** is empty | The driver is missing (Windows, steps above), or the cable only charges. Use a data cable, plugged straight into the computer. |
| *The port is busy* | Only one program can use the port. Close the Serial Monitor of PlatformIO or Arduino, and any other tab of Circuit Studio. |
| *The board did not answer* | Hold **BOOT**, press and release **RST**, release **BOOT**, then try again. |
| Circuit Studio says the browser cannot reach USB serial devices | The board tools need the Web Serial API, which Safari does not offer. Use Chrome or Edge on a computer. |
| The upload fails in the middle | Try a shorter cable or another USB port. The bootloader of the ESP32 is in ROM and cannot be erased, so the board can always be uploaded again. |
