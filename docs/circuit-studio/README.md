# NanoKit Circuit Studio

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

An interactive page for the circuit views of this repository. It opens the generated picture of a project (`images/circuit-view.svg`) and lets a learner:

- select a wire to see which NanoKit Pin and which component pin it joins, and in which direction the signal travels,
- select a part to see all of its wires, or a pad to read what that Pin can do (GPIO, VR address, functions, warnings),
- step through the wiring one wire at a time with **Next wire**, **Back** and **Play**, or with the left and right arrow keys,
- zoom in, and pause the animation.

The page draws nothing itself. Every wire, card and pad comes from the picture that `tools/genius/circuit_view.py` generates from the project `nanokit.yaml`, so the studio can never disagree with the pin tables.

| File | Purpose | Written by |
|---|---|---|
| `index.html`, `studio.css`, `studio.js` | The page. No library and no build step. | hand |
| `studio-data.json` | Project list, the 40 board pins and the power figures. | `python tools/genius/generate.py` (full run) |

## Where the pictures come from

The page looks for a picture in three places, in this order:

1. `views/<project path>/circuit-view.svg` next to the page. The **Deploy NanoKit Documentation** workflow copies every picture there when it assembles the site.
2. `../../<project path>/images/circuit-view.svg`, which works when the repository folder itself is served.
3. The file on the `main` branch of the GitHub repository.

## Board tools

The dock under the picture talks to a NanoKit plugged into USB, in Chrome or Edge on a computer:

| Tool | What it does |
|---|---|
| **Connect** | Asks the browser for the board's port (only the CP210x bridge is listed), restarts the board once and shows *NanoKit Integrated ESP32 of UMT [Pro_Amine IC]* with its chip, flash memory and MAC address. |
| **Upload** | Writes the firmware of the open project. Each file is checked against its SHA-256 before it is sent and read back from the board afterwards. |
| **Monitor** | Shows the Serial output at 115200 baud and sends typed lines. |
| **Driver help** | What to do when the computer does not show the board; the long form is [USB Driver and Connection](../hardware/usb-driver.md). |

| File | Purpose |
|---|---|
| `board-tools.js`, `board-tools.css` | The dock, its sheets and the upload logic. Follows the open project through the `cs:project` event that `studio.js` sends. |
| `vendor/esptool-js/` | [esptool-js](https://github.com/espressif/esptool-js) 0.7.1 by Espressif (Apache-2.0), unmodified. It speaks the ESP32 bootloader protocol and is loaded only when a visitor chooses **Connect**. |
| `../firmware/` on the published site | What PlatformIO built for every project, collected by `tools/firmware_bundle.py` in the **Deploy NanoKit Documentation** workflow. `index.json` lists the projects; each `flash.json` lists the files, their flash addresses and checksums. |

A project with a web interface in `web_control/` has one more part in its bundle: the LittleFS image that
`pio run -t buildfs` built. The **Upload** sheet lists it as *Web interface files*, with a box to leave it out.
Its flash address and the size of its partition are read from the `partitions.bin` of the same build by
`tools/firmware_bundle.py`, which refuses an image that does not fit; no address is written by hand.
Circuit Studio is not the control interface of a project: the Web Control and the Web Control App are served
by the board itself ([master specification, section 11](../../PROJECT_SPECIFICATION.md#11-platformio-embedded-web-control-and-web-control-app-pwa)).

Nothing is compiled in the browser, and PlatformIO stays the build system: the site only carries the
result of `pio run`. A project whose build failed on GitHub has no firmware on the site and the
**Upload** sheet says so.

To try the upload from a local copy, build a project and collect it first:

```bash
pio run -d examples_on_platformio/touch_sensor
python tools/firmware_bundle.py collect --all --out docs/firmware    # docs/firmware/ is ignored by Git
```

The board tools were tested in a browser against a simulated board. Behaviour on a real board
(reset through the USB bridge, upload speed, cable) is confirmed on the bench, not by that test.

## Preview on a computer

Browsers do not let a page read neighbouring files when it is opened with a double-click, so serve the repository folder:

```bash
cd NanoKit-ESP32
python -m http.server 8000
```

Then open <http://localhost:8000/docs/circuit-studio/>. To open a project directly, add its folder after `#`, for example `#examples_on_platformio/touch_sensor`.
