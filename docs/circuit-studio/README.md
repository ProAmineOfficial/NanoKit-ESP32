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

## Preview on a computer

Browsers do not let a page read neighbouring files when it is opened with a double-click, so serve the repository folder:

```bash
cd NanoKit-ESP32
python -m http.server 8000
```

Then open <http://localhost:8000/docs/circuit-studio/>. To open a project directly, add its folder after `#`, for example `#examples_on_platformio/touch_sensor`.
