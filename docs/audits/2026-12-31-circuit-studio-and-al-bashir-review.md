# Review of 2026-12-31: Circuit Studio (catalog, parts, editor, debug controls) and Al-Bashir

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

An engineering review of one delivery, written before it was handed over. It says what was kept, what was changed, what was deferred, and for every claim what it rests on. Nothing in this delivery ran on a board, and nothing was pushed, merged or published by the author of the change.

## Part 1 - Circuit Studio

### Keep

| What | Why | Evidence |
|---|---|---|
| The board picture, the dark look, the animated wires and the pad numbering | They are the identity of the page and were not the problem | `docs/circuit-studio/studio.css`, generated `images/circuit-view.svg` unchanged in form |
| The Code panel, Guided Debug and Live Trace of 2026-12-29 | They work; the new controls reuse them | `code-debug.js`: one timer, `control(action)`; skill test `code_debug_test.py`, 125 checks |
| Board tools (Connect, Upload, Monitor, Driver help) | Confirmed on a real board on 2026-12-08 | `board-tools.js` untouched in behaviour; `board_tools_test.py` passes |
| Four catalogs and every official project as read-only | The owner's rule | `registry/catalog.yaml`; editor refuses to change an official project |

### Change

| Finding | Change | Evidence |
|---|---|---|
| The project list was empty for visitors with a cached page: the page chose projects by folder name, the folders had been renamed, and old scripts met new data | Stable category ids in `registry/catalog.yaml` and `studio-data.json` schema 2; one release folder per commit so page, scripts and data always match; former folder names still open | `catalog.js`, `release.js`, `tools/site_release.py`; browser test A, 28 checks |
| No picture of a part | 57 part types with 55 original models, shown as a rotatable preview when the pointer rests on a card | `registry/parts.yaml`, `tools/parts3d/`, `parts.js`; browser test B, 51 checks |
| No way to make or keep a project | Editor with New, Open, Save, Save as, Copy, undo, redo, checks, export and import | `design.js`, `editor.js`; browser tests C and D, 58 checks |
| Guided Debug had no visible controls outside the panel | Six controls above the dock that share the panel's state | `debug-dock.js`; browser test E, 51 checks, with a recording |
| The canvas ran under the dock | The canvas reserves the height of the dock; on a phone the dock is part of the page | `studio.js` `reserve()` |
| Lessons existed for 5 of 27 projects | Lessons for all thirteen examples and for Al-Bashir | `docs/circuit-studio/coverage.md` |

### Coverage before and after

| Section | Projects | With a Guided Debug lesson before | After |
|---|---:|---:|---:|
| Examples | 13 | 1 | 13 |
| Applications | 2 | 1 | 1 |
| Open Source Projects | 2 (was 1) | 1 | 2 |
| Graduation Projects | 12 (was 11) | 2 | 3 |
| **All** | **29 (was 27)** | **5** | **19** |

Every component card names a shared part: 139 of 141 (the two others say `part: none` with a reason).

### Defer

| What | Why it waits | What is needed |
|---|---|---|
| Lessons for `face_rotation_tracking_camera` and graduation projects 02 to 10 | A lesson must agree with the firmware line by line; each takes a careful reading | Time; no input from the owner |
| Models with real dimensions | All 55 are illustrative. A nominal model needs the data sheet of one exact product | The owner's choice of products, or his own design files |
| The place of the GPIO2 LED on the board picture | Unknown from the picture alone | The owner says which LED it is: `artwork.onboard.builtin_led: [x, y]` in `registry/nanokit-esp32.yaml` |
| A 3D view of a whole assembly | Outside what the page can do honestly today | A decision about publishing the board's own 3D design |
| Free dragging of cards | Cards move by side and order; wires are routed by the generator's rules | A router for arbitrary positions |
| The root README still names only the drone under open-source projects | A change of its hand-written text needs the same text in 22 translations | The owner's word to do it |

### Limits of what was tested

Everything above was tested in desktop Chrome on one computer against local servers and a simulated board. It was not tested on the published site, on a phone, in Safari or Firefox, or with a real board in this delivery.

## Part 2 - Al-Bashir

### Keep from the brief, as asked

| Requirement | Where it is | How it is checked |
|---|---|---|
| One NanoKit, a fixed base, one moving head carrying display, LED and ultrasonic sensor; motion sensor on the base | `nanokit.yaml`, `mechanical/head_bracket.scad` | Repository test on the manifest |
| I2C on Pin 23 / GPIO21 and Pin 18 / GPIO22 | `al_bashir_pins.h`, manifest | Genius validation, repository test |
| A missing echo is unknown, never zero | `presence_logic.h` | Host test; browser test C |
| No blind sweep; conservative limits | `motion_limiter.h`, `main.cpp` | Host test of speed and acceleration |
| The owner's sentences for leaning, rotation, recovery and the owner's vibration notice | `resources/reviewed/robot_phrases.json`, `robot_logic.h` | Repository test compares the exact sentences; host test of when each is said |
| Never "earthquake", never an evacuation, never an accusation | Sentences and `watch.py` | Repository and gateway tests search every sentence |
| No always-on microphone; push-to-talk; visible mute | `robot_logic.h` `wantCapture` | Host test over every state |
| Creator profile that an owner or a product cannot change | `resources/reviewed/creator_profile.json`, `dialogue.py` | Gateway test with hostile product names; 24 reviewed questions |
| Stock schema, the four fixtures, low, empty, low again for 4, 3, 2, 0, 5, 3 | `catalog.py`, `alerts.py` | Gateway test of exactly that sequence |
| A customer never hears a quantity | `catalog.public_items()`, `dialogue.py` | Gateway and browser tests |
| Atomic import, one step back, the same file twice changes nothing | `catalog.replace_all`, `importer.py` | Gateway tests |
| No key in firmware, page or repository; `.env.example` with empty secrets | `gateway/.env.example`, `config.py` | Repository and gateway tests |
| One Web Control, `data_dir = web_control`, `LittleFS.begin(false)`, Arabic and right-to-left | `firmware/web_control/` | `tools/web_control.py`; Web Control App test, 24 checks; own browser test, 52 checks |
| Presentation mode "اكتشف البشير" with the visible label "عرض تجريبي" and "العودة للمتجر" | The owner's demonstration, kept as Part 1 of `app.js` | Browser test A |
| Academic edition without copied sources | `graduation_projects_for_universities_and_institutes/nanokit_al_bashir_store_assistant/` | Repository tests for editions; package check |

### Change against the brief, with the reason

| Brief | What was built instead | Reason |
|---|---|---|
| Excel import | A restricted reader for one sheet of plain values written with the standard library, the same rules as the owner's demonstration | No dependency, and a file is never interpreted |
| Voice | The provider turns speech into text and text into speech only; the answer is still made from the list | A model then cannot invent a price or leak a quantity |
| The robot's microphone as the source of a question | Voice, when enabled, uses the microphone of the shop's computer | Sending sound from the robot was not implemented; said plainly in every status table |
| Display and motion sensor "as available" | Small drivers written for this project | No library download during the build; original code |
| Motion sensor calibration by the owner only | Also at every start, under the same refusal rules | A robot that is switched on each morning should not need the owner |

Corrections made to the author's own work during this delivery, found by tests: the state names were read by a test in a way that found none (the test passed while checking nothing); the robot never said the owner's sentences about its base although the brief asked for them; a build without motion attributed readings to directions the head never looked at; a fast tip said "I lean" and never asked for a level place; vibration of the speaker during a greeting was not marked as the robot's own; a presentation dropped the result rows of experiments nine to eleven.

### Defer

| What | Status | Missing input |
|---|---|---|
| Everything on hardware | Not done: the robot was not built | The parts; `docs/Bring_Up.md` is the plan |
| `pio run` and `pio run -t buildfs` | Not run here: the PlatformIO registry is not reachable from the author's environment. A compile pre-check with the same Arduino core passed in both switch settings | GitHub Actions on the owner's pull request |
| The OpenAI voice adapter | Written, not run | The owner's key and his decision to pay |
| Sound from the robot's microphone to the gateway | Not implemented | A decision that it is wanted, then the supply and audio measurements |
| Recorded speech | Not included | Recordings |
| Counting entries | Not implemented | A door sensor and a tested counting rule |
| Housing of the base | Not designed | Dimensions of the real parts |
| The head bracket | Source only; not rendered, not printed | OpenSCAD and a calliper |
| Sentences in `resources/pending_review/` | In use, not reviewed | The owner's reading, above all for Algerian Darija |
| Encrypted Web Control on the robot | Not implemented | A decision about certificates on a local device |

### First physical tests

`open_source_projects_on_platformio_and_circuit_studio/nanokit_al_bashir_store_assistant/docs/Bring_Up.md`, in its order: the bare board, then each small part on USB power, then the supply measurement, then motion, then sound, then the shop's computer.
