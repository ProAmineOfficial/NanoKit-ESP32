# esptool-js (vendored)

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

This folder holds third-party code. It is not part of the NanoKit work and is not covered by the
repository's AGPL-3.0 license: each file keeps the license of its authors.

| File | What it is | License |
|---|---|---|
| `bundle.js` | [esptool-js](https://github.com/espressif/esptool-js) 0.7.1 by Espressif Systems, the browser build exactly as published on npm, unmodified | Apache-2.0, see `LICENSE` |
| inside `bundle.js` | [pako](https://github.com/nodeca/pako) 2.1.0, the compression library esptool-js is built with | MIT and Zlib, see `LICENSE-pako.txt` |
| inside `bundle.js` | [atob-lite](https://github.com/hughsk/atob-lite) 2.0.0 | MIT, see `LICENSE-atob-lite.md` |

## Why it is here

Circuit Studio's board tools (`../../board-tools.js`) talk to the ESP32 bootloader through this
library. It is loaded only when a visitor chooses **Connect**. Keeping a copy in the repository means
the published site does not depend on another server, and the exact version that was tested is the
version that runs.

## Where it came from

| | |
|---|---|
| Package | `esptool-js@0.7.1` from `https://registry.npmjs.org/esptool-js/-/esptool-js-0.7.1.tgz` |
| SHA-256 of the package | `2fec38259eaeb65aacfac87806625c2da6d2296da59c6dfaee7debba9f63f6b9` |
| SHA-256 of `bundle.js` | `d6a4b0b7c9b747a7370cfa976164a962f56332d5faa7c3b45cdb95a2a8b1d456` |

## Updating it

Download the new package from npm, replace `bundle.js` and `LICENSE` with the files from the package,
update the versions and checksums in this table and in `NOTICE`, then test the board tools on a real
board before publishing. Do not edit `bundle.js` by hand.
