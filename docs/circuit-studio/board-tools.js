// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Board tools of Circuit Studio: connect to the NanoKit over USB, upload the open project and read
// its Serial output, straight from the browser.
//
// How it works
//   * The browser reaches the board through the Web Serial API (tested in Chrome on a computer;
//     any browser without navigator.serial gets an explanation instead of the tools).
//   * The firmware is not compiled here. GitHub Actions builds every project with PlatformIO and
//     publishes the result next to the site (../firmware/, see tools/firmware_bundle.py). This file
//     downloads those files, checks their SHA-256, and writes each one to the address listed in the
//     project's flash.json.
//   * Talking to the ESP32 bootloader is the job of esptool-js by Espressif (vendor/esptool-js/,
//     Apache-2.0). It is loaded only when a visitor chooses Connect.
//
// Nothing leaves the computer: the page reads files from its own site and talks to the USB port.

const BOARD_NAME = "NanoKit Integrated ESP32 of UMT [Pro_Amine IC]";
const BOARD_CHIP = "ESP32";                 // chip family of the NanoKit Integrated ESP32 (ESP32-D0WD)
// USB identities of the board's Silicon Labs CP210x bridge. The browser lists only these ports.
const USB_BRIDGES = [
  { usbVendorId: 0x10c4, usbProductId: 0xea60 },   // default identity
  { usbVendorId: 0x10c4, usbProductId: 0xea63 },   // alternate identity that Windows Update serves
];
const ROM_BAUD = 115200;                    // speed the ESP32 bootloader starts at
const UPLOAD_BAUD = 921600;                 // upload_speed of every project in the repository
const MONITOR_BAUD = 115200;                // monitor_speed of every project in the repository
// The firmware lives beside the releases of the page (release.js): one folder per site, with the commit it was
// built from in its list. Every file is compared with its published checksum before it is written to a board.
const release = window.nanokitRelease;
const FIRMWARE_ROOT = new URL(release ? release.site("../firmware/") : "../firmware/", document.baseURI);
const ESPTOOL = new URL("vendor/esptool-js/bundle.js", import.meta.url);
const DRIVER_GUIDE = "https://github.com/ProAmineOfficial/NanoKit-ESP32/blob/main/docs/hardware/usb-driver.md";
const DRIVER_DOWNLOAD = "https://www.silabs.com/developer-tools/usb-to-uart-bridge-vcp-drivers";
const MONITOR_LINES = 1500;                 // lines kept in the Serial monitor

const ICONS = {
  connect: '<path d="M9 3v4M15 3v4"/><path d="M6.5 7h11v4.5a5.5 5.5 0 0 1-11 0z"/><path d="M12 17v4"/>',
  upload: '<rect x="6" y="9" width="12" height="11" rx="2"/><path d="M9 9V7M15 9V7M9 22v-2M15 22v-2M4 13h2M4 17h2M18 13h2M18 17h2"/><path d="M12 1.5v9M9.2 8l2.8 2.8L14.8 8"/>',
  monitor: '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><path d="M7 10l3 2.5L7 15M12.5 15.5H17"/>',
  debug: '<path d="M5 5.5h9M5 10h6M5 14.5h9M5 19h6"/><path d="M15.5 9.2 20.5 12l-5 2.8z"/>',
  help: '<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.6 2.3c-.8.5-1.2 1-1.2 2"/><path d="M12 16.9v.1"/>',
};

const state = {
  project: null,        // { path, name } of the project open in the Studio
  view: null,           // its <svg>, to light the USB cable in the picture
  index: undefined,     // firmware list of the site: undefined while loading, null when the site has none
  targets: [],          // firmware of the open project (one per PlatformIO environment)
  target: null,
  port: null,           // the SerialPort the visitor granted
  board: null,          // { chip, description, mac, flash, usb } read from the connected board
  busy: null,           // "connect" | "upload" while the bootloader is in use
  sheet: null,          // which sheet is open
  unplugged: false,     // the cable was pulled since the last Connect
  note: null,           // { kind: "error" | "ok", text, sheet } last result worth showing
  upload: { phase: "", fraction: 0, parts: [] },
  monitor: { open: false, reader: null, lines: [""], dirty: false, follow: true },
};

const ui = {};
let esptoolModule = null;

// ---------------------------------------------------------------------------------------------- helpers

function h(tag, attributes = {}, ...children) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value === false || value === null || value === undefined) continue;
    if (name === "class") element.className = value;
    else if (name === "text") element.textContent = value;
    else if (name.startsWith("on")) element.addEventListener(name.slice(2), value);
    else element.setAttribute(name, value === true ? "" : value);
  }
  element.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
  return element;
}

function icon(name) {
  const holder = h("span", { class: "bt-icon", "aria-hidden": "true" });
  // The icon markup is a constant of this file, never page or board data.
  holder.innerHTML = `<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${ICONS[name]}</svg>`;
  return holder;
}

// What the Code panel and Live Trace (code-debug.js) are told. They never touch the port themselves: the one
// reader of the Serial monitor stays here, and they receive complete lines and the state of the monitor.
const tell = (name, detail) => document.dispatchEvent(new CustomEvent(name, { detail }));
const TRACE_LINE_LIMIT = 2000;              // a line longer than this is passed on in pieces, marked as partial

const sleep = (milliseconds) => new Promise((resolve) => setTimeout(resolve, milliseconds));
const hex = (value, digits = 4) => value.toString(16).toUpperCase().padStart(digits, "0");
const kilobytes = (bytes) => (bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(2)} MB`);

function megabytes(size) {
  // esptool-js reports the flash size as text such as "4MB" or "512KB".
  const match = /^(\d+)(KB|MB)$/.exec(size || "");
  return match ? Number(match[1]) * (match[2] === "MB" ? 1024 * 1024 : 1024) : 0;
}

async function sha256Hex(bytes) {
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

// MD5 (RFC 1321) of a byte array, as lowercase hexadecimal. The bootloader reports the MD5 of what
// it wrote, and browsers do not offer MD5, so the comparison value is computed here.
const MD5_SHIFTS = [7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21];
const MD5_CONSTANTS = Int32Array.from({ length: 64 }, (unused, i) => Math.floor(Math.abs(Math.sin(i + 1)) * 4294967296) | 0);

function md5Hex(bytes) {
  const length = bytes.length;
  const padded = new Uint8Array((((length + 8) >>> 6) + 1) << 6);
  padded.set(bytes);
  padded[length] = 0x80;
  const view = new DataView(padded.buffer);
  view.setUint32(padded.length - 8, (length << 3) >>> 0, true);
  view.setUint32(padded.length - 4, Math.floor(length / 0x20000000), true);
  let a0 = 0x67452301, b0 = 0xefcdab89 | 0, c0 = 0x98badcfe | 0, d0 = 0x10325476;
  const words = new Int32Array(16);
  for (let offset = 0; offset < padded.length; offset += 64) {
    for (let i = 0; i < 16; i += 1) words[i] = view.getInt32(offset + i * 4, true);
    let a = a0, b = b0, c = c0, d = d0;
    for (let i = 0; i < 64; i += 1) {
      let mix, word;
      if (i < 16) { mix = (b & c) | (~b & d); word = i; }
      else if (i < 32) { mix = (d & b) | (~d & c); word = (5 * i + 1) % 16; }
      else if (i < 48) { mix = b ^ c ^ d; word = (3 * i + 5) % 16; }
      else { mix = c ^ (b | ~d); word = (7 * i) % 16; }
      const sum = (mix + a + MD5_CONSTANTS[i] + words[word]) | 0;
      const shift = MD5_SHIFTS[(i >> 4) * 4 + (i % 4)];
      a = d; d = c; c = b;
      b = (b + ((sum << shift) | (sum >>> (32 - shift)))) | 0;
    }
    a0 = (a0 + a) | 0; b0 = (b0 + b) | 0; c0 = (c0 + c) | 0; d0 = (d0 + d) | 0;
  }
  const out = new DataView(new ArrayBuffer(16));
  [a0, b0, c0, d0].forEach((value, index) => out.setInt32(index * 4, value, true));
  return Array.from(new Uint8Array(out.buffer), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

// What went wrong, in words a beginner can act on. The technical message stays available below it.
function explain(error) {
  const message = String((error && error.message) || error || "");
  const name = (error && error.name) || "";
  if (name === "NotFoundError") {
    return "No board was chosen. If the list was empty, Windows has no driver for the board yet: open Driver help.";
  }
  if (name === "SecurityError" || name === "NotAllowedError") return "The browser did not allow access to the USB port.";
  if (/failed to open serial port|port is already open|already open|locked/i.test(message) || name === "InvalidStateError") {
    return "The port is busy. Close the Serial Monitor of PlatformIO or Arduino, or the other browser tab, then try again.";
  }
  if (/device has been lost|device.*disconnected|port.*closed|NetworkError/i.test(message) || name === "NetworkError") {
    return "The USB cable was unplugged, or the port stopped answering. Plug the board in and try again.";
  }
  if (/failed to connect|no serial data|wrong boot mode|sync|timeout|invalid head of packet/i.test(message) || name === "TimeoutError") {
    return "The board did not answer. Hold BOOT, press RST once, release BOOT, then try again.";
  }
  if (/md5/i.test(message)) return "The board reported different data than what was sent. Try again with a shorter or better USB cable.";
  return message || "Something went wrong.";
}

// ------------------------------------------------------------------------------------------- firmware

async function loadIndex() {
  try {
    const response = await fetch(new URL("index.json", FIRMWARE_ROOT), { cache: "no-cache" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const index = await response.json();
    state.index = index && Array.isArray(index.targets) ? index : null;
  } catch (error) {
    state.index = null;                     // a copy of the Studio without published firmware
  }
  chooseTargets();
  refresh();
}

// True when the firmware on the site was built from the same commit as this page. A local copy has no release
// and cannot tell; it offers what its firmware folder holds.
function firmwareFits() {
  if (!release || !release.published || !state.index || !state.index.commit) return true;
  return String(state.index.commit).startsWith(release.id);
}

function chooseTargets() {
  // A design the visitor made or changed has no published build. It is never matched with the firmware of the
  // project it was copied from: uploading that would put a program on the board that does not fit the wiring shown.
  const official = state.project && state.project.kind !== "local";
  const path = official && firmwareFits() ? state.project.path : null;
  const all = (state.index && state.index.targets) || [];
  // A project with several boards keeps one PlatformIO folder per board below the project folder.
  state.targets = path ? all.filter((item) => item.target === path || item.target.startsWith(`${path}/`)) : [];
  state.target = state.targets.find((item) => state.target && item.path === state.target.path) || state.targets[0] || null;
}

function targetLabel(item) {
  const below = item.target.slice(state.project.path.length).replace(/^\//, "");
  return below ? `${below} (${item.environment})` : item.environment;
}

async function download(part, folder) {
  const response = await fetch(new URL(part.file, folder), { cache: "no-cache" });
  if (!response.ok) throw new Error(`${part.file} could not be downloaded (HTTP ${response.status}).`);
  const bytes = new Uint8Array(await response.arrayBuffer());
  if (bytes.length !== part.size || (await sha256Hex(bytes)) !== part.sha256) {
    throw new Error(`${part.file} does not match its published checksum. Reload the page and try again.`);
  }
  return bytes;
}

// ------------------------------------------------------------------------------------- the serial port

function lamp(name) {
  const light = ui[name];
  if (!light) return;
  light.classList.add("bt-lit");
  clearTimeout(light.timer);
  light.timer = setTimeout(() => light.classList.remove("bt-lit"), 70);
}

async function loadEsptool() {
  if (!esptoolModule) esptoolModule = await import(ESPTOOL.href);
  return esptoolModule;
}

// Opens the port in bootloader mode: the board is restarted into its ROM loader, the chip is
// detected and the flasher program of esptool-js is started. Returns the loader and its transport.
async function openBootloader({ fast }) {
  const { ESPLoader, Transport } = await loadEsptool();
  const start = async (speed) => {
    const transport = new Transport(state.port, false);
    // The TX and RX lights follow the real traffic on the port.
    const write = transport.write.bind(transport);
    const read = transport.read.bind(transport);
    transport.write = async (data) => { lamp("tx"); return write(data); };
    transport.read = async (timeout) => { const packet = await read(timeout); lamp("rx"); return packet; };
    const terminal = { clean() {}, writeLine() {}, write() {} };
    const loader = new ESPLoader({ transport, baudrate: speed, romBaudrate: ROM_BAUD, terminal, debugLogging: false });
    try {
      const description = await loader.main();
      return { loader, transport, description };
    } catch (error) {
      await closeBootloader({ loader, transport });
      throw error;
    }
  };
  if (!fast) return start(ROM_BAUD);
  try {
    return await start(UPLOAD_BAUD);
  } catch (error) {
    // A cable or bridge that cannot hold the fast speed still works at the bootloader's own speed.
    if (/failed to connect|wrong boot mode|no serial data/i.test(String(error && error.message))) throw error;
    await sleep(300);
    return start(ROM_BAUD);
  }
}

// Restarts the ESP32 into its program through the bridge's control lines: RTS alone pulls RST low,
// and with DTR released the BOOT pin stays high, so the chip starts from flash.
// The lines are driven here, on the port itself, instead of through the "hard_reset" of esptool-js
// 0.7.1: that one only releases RTS, and its transport keeps DTR asserted after entering the
// bootloader, so on the usual two-transistor reset circuit it would not restart the chip.
async function pulseReset(port) {
  await port.setSignals({ dataTerminalReady: false, requestToSend: true });
  await sleep(120);
  await port.setSignals({ dataTerminalReady: false, requestToSend: false });
}

// Leaves bootloader mode: the board is restarted into its program and the port is released.
async function closeBootloader(session) {
  if (!session) return;
  try { await pulseReset(state.port); } catch (error) { /* the port may already be gone */ }
  try { await session.transport.disconnect(); } catch (error) { /* the port may already be gone */ }
}

async function readBoard(session) {
  const info = state.port.getInfo ? state.port.getInfo() : {};
  return {
    chip: session.loader.chip.CHIP_NAME,
    description: session.description,
    mac: await session.loader.chip.readMac(session.loader),
    flash: (await session.loader.detectFlashSize()) || "",
    usb: info.usbVendorId ? `${hex(info.usbVendorId)}:${hex(info.usbProductId)}` : "",
  };
}

async function connect() {
  if (state.busy) return;
  state.note = null;
  if (!("serial" in navigator)) { toggleSheet("connect"); return; }
  let session = null;
  try {
    if (state.monitor.open) await closeMonitor();
    const port = await navigator.serial.requestPort({ filters: USB_BRIDGES });
    state.unplugged = false;
    state.port = port;
    state.board = null;
    state.busy = "connect";
    openSheet("connect");
    refresh();
    session = await openBootloader({ fast: false });
    state.board = await readBoard(session);
    await closeBootloader(session);
    session = null;
    state.note = { kind: "ok", sheet: "connect", text: "The board answered. It was restarted once to read its details." };
  } catch (error) {
    await closeBootloader(session);
    // The port stays chosen: the Serial monitor still works, and Upload can be tried with BOOT held.
    state.note = { kind: "error", sheet: "connect", text: explain(error), detail: String((error && error.message) || error) };
    openSheet("connect");
  }
  state.busy = null;
  refresh();
}

function forget() {
  if (state.busy) return;
  const port = state.port;
  closeMonitor().finally(() => {
    state.port = null;
    state.board = null;
    state.note = null;
    if (port && port.forget) port.forget().catch(() => {});
    refresh();
  });
}

// --------------------------------------------------------------------------------------------- upload

async function upload() {
  if (state.busy || !state.port || !state.target) return;
  const target = state.target;
  const withInterface = !ui.interfaceBox || ui.interfaceBox.checked;
  const eraseAll = Boolean(ui.eraseBox && ui.eraseBox.checked);
  const progress = state.upload;
  let session = null;
  state.busy = "upload";
  state.note = null;
  progress.fraction = 0;
  progress.parts = target.parts
    .filter((part) => withInterface || part.role !== "filesystem")
    .map((part) => ({ ...part, done: 0, status: "waiting" }));
  try {
    if (state.monitor.open) await closeMonitor();

    progress.phase = "Downloading the firmware";
    refresh();
    const folder = new URL(`${target.path}/`, FIRMWARE_ROOT);
    const files = [];
    for (const part of progress.parts) {
      files.push({ part, data: await download(part, folder), address: part.offset });
    }
    // Without an image for the OTA selection data, blank that area so an older choice cannot start
    // a different application than the one written now.
    if (target.otadata && !progress.parts.some((part) => part.role === "otadata")) {
      files.push({ part: null, data: new Uint8Array(target.otadata.size).fill(0xff), address: target.otadata.offset });
    }
    files.sort((first, second) => first.address - second.address);

    progress.phase = "Starting the bootloader";
    refresh();
    session = await openBootloader({ fast: true });
    state.board = await readBoard(session);
    const chip = state.board.chip;
    if (chip !== target.chip) {
      throw new Error(`This firmware was built for ${target.chip}, and the connected chip is ${chip}. Nothing was written.`);
    }
    const flash = megabytes(state.board.flash);
    if (flash && flash < target.flash_bytes_needed) {
      throw new Error(`This project needs ${kilobytes(target.flash_bytes_needed)} of flash memory and the board has ${kilobytes(flash)}. Nothing was written.`);
    }

    const total = files.reduce((sum, file) => sum + file.data.length, 0);
    let finished = 0;
    let current = -1;
    progress.phase = "Writing";
    await session.loader.writeFlash({
      fileArray: files.map((file) => ({ data: file.data, address: file.address })),
      flashMode: "keep", flashFreq: "keep", flashSize: "keep",   // write exactly what PlatformIO built
      eraseAll,
      compress: true,
      calculateMD5Hash: md5Hex,                                    // every file is read back and compared
      reportProgress(fileIndex, written, size) {
        if (fileIndex !== current) {
          if (current >= 0) {
            finished += files[current].data.length;
            if (files[current].part) { files[current].part.status = "written"; files[current].part.done = 1; }
          }
          current = fileIndex;
          if (files[current].part) files[current].part.status = "writing";
        }
        const share = size ? written / size : 1;
        if (files[current].part) files[current].part.done = share;
        progress.fraction = (finished + share * files[current].data.length) / total;
        paintUpload();
        paintDock();
      },
    });
    for (const file of files) if (file.part) { file.part.status = "written"; file.part.done = 1; }
    progress.fraction = 1;
    progress.phase = "Restarting the board";
    paintUpload();
    // Release the port while the board still waits in its bootloader, open the Serial monitor, then
    // restart the board: the monitor shows the new program from its first line.
    const waiting = session;
    session = null;
    await waiting.transport.disconnect();
    state.busy = null;
    progress.phase = "";
    const done = `${state.project.name} is on the board, and every file was read back and compared.`;
    // From here until the cable is unplugged, the program on the board is known: it is this build.
    tell("cs:uploaded", { project: state.project.path, target: target.target, commit: (state.index && state.index.commit) || null });
    await openMonitor();
    if (state.monitor.open) {
      await restartBoard();
      state.note = { kind: "ok", sheet: "monitor", text: `${done} Below is what it prints.` };
    } else {
      state.note = { kind: "ok", sheet: "upload", text: `${done} Press RST on the board to start it.` };
      openSheet("upload");
    }
    refresh();
    return;
  } catch (error) {
    await closeBootloader(session);
    progress.phase = "";
    for (const part of progress.parts) if (part.status === "writing") part.status = "failed";
    state.note = { kind: "error", sheet: "upload", text: explain(error), detail: String((error && error.message) || error) };
  }
  state.busy = null;
  refresh();
  tell("cs:serial-state", { state: "closed" });      // the upload failed: the port is free again and nothing is known about the board
}

// -------------------------------------------------------------------------------------- serial monitor

function print(text) {
  const monitor = state.monitor;
  const clean = text.replace(/\x1b\[[0-9;?]*[A-Za-z]/g, "").replace(/\r/g, "");
  const pieces = clean.split("\n");
  // Live Trace needs whole lines; the firmware prints one line in several pieces and USB delivers it in chunks.
  monitor.partial = (monitor.partial || "") + pieces[0];
  for (let i = 1; i < pieces.length; i += 1) {
    tell("cs:serial-line", { line: monitor.partial, received: Date.now(), partial: false });
    monitor.partial = pieces[i];
  }
  if (monitor.partial.length > TRACE_LINE_LIMIT) {
    tell("cs:serial-line", { line: monitor.partial, received: Date.now(), partial: true });
    monitor.partial = "";
  }
  monitor.lines[monitor.lines.length - 1] += pieces[0];
  for (let i = 1; i < pieces.length; i += 1) monitor.lines.push(pieces[i]);
  if (monitor.lines.length > MONITOR_LINES) monitor.lines.splice(0, monitor.lines.length - MONITOR_LINES);
  if (!monitor.dirty) {
    monitor.dirty = true;
    requestAnimationFrame(() => {
      monitor.dirty = false;
      ui.screen.textContent = monitor.lines.join("\n");
      if (monitor.follow) ui.screen.scrollTop = ui.screen.scrollHeight;
    });
  }
}

async function openMonitor() {
  const monitor = state.monitor;
  openSheet("monitor");
  if (monitor.open || state.busy || !state.port) return;
  const port = state.port;
  try {
    await port.open({ baudRate: MONITOR_BAUD });
    // Both control lines released: the board runs its program (RST and BOOT are not held).
    await port.setSignals({ dataTerminalReady: false, requestToSend: false }).catch(() => {});
  } catch (error) {
    state.note = { kind: "error", sheet: "monitor", text: explain(error), detail: String((error && error.message) || error) };
    refresh();
    return;
  }
  monitor.open = true;
  monitor.partial = "";
  state.note = null;
  refresh();
  tell("cs:serial-state", { state: "open" });
  const decoder = new TextDecoder();
  (async () => {
    while (monitor.open && port.readable) {
      const reader = port.readable.getReader();
      monitor.reader = reader;
      try {
        for (;;) {
          const { value, done } = await reader.read();
          if (done) break;
          if (value && value.length) { lamp("rx"); print(decoder.decode(value, { stream: true })); }
        }
      } catch (error) {
        // A framing or overrun error ends this reader only; the loop asks for a new one.
      } finally {
        reader.releaseLock();
      }
      if (monitor.reader === reader) monitor.reader = null;
    }
    if (monitor.open) {                     // the stream ended by itself: the cable was unplugged
      monitor.open = false;
      await port.close().catch(() => {});
      refresh();
      tell("cs:serial-state", { state: "lost" });
    }
  })();
}

async function closeMonitor() {
  const monitor = state.monitor;
  if (!monitor.open) return;
  monitor.open = false;
  try { if (monitor.reader) await monitor.reader.cancel(); } catch (error) { /* already closed */ }
  for (let wait = 0; wait < 40 && state.port.readable && state.port.readable.locked; wait += 1) await sleep(10);
  try { await state.port.close(); } catch (error) { /* already closed */ }
  refresh();
  tell("cs:serial-state", { state: state.busy === "upload" ? "upload" : "closed" });
}

async function restartBoard() {
  if (!state.monitor.open) return;
  try {
    tell("cs:serial-state", { state: "restart" });
    await pulseReset(state.port);
  } catch (error) {
    state.note = { kind: "error", sheet: "monitor", text: explain(error), detail: String((error && error.message) || error) };
    refresh();
  }
}

async function sendLine(text) {
  if (!state.monitor.open || !state.port.writable) return;
  const writer = state.port.writable.getWriter();
  try {
    await writer.write(new TextEncoder().encode(`${text}\n`));
    lamp("tx");
  } finally {
    writer.releaseLock();
  }
}

// ------------------------------------------------------------------------------------------ interface

function build(root) {
  const tool = (name, label, action) => {
    const button = h("button", { type: "button", class: "bt-tool", "data-tool": name, "aria-expanded": "false", onclick: action },
      icon(name), h("span", { class: "bt-label", text: label }), h("span", { class: "bt-ring", "aria-hidden": "true" }));
    ui[`${name}Tool`] = button;
    return button;
  };
  ui.led = h("span", { class: "bt-led", "aria-hidden": "true" });
  ui.title = h("strong", { class: "bt-title" });
  ui.detail = h("span", { class: "bt-detail" });
  ui.tx = h("span", { class: "bt-lamp bt-tx", text: "TX" });
  ui.rx = h("span", { class: "bt-lamp bt-rx", text: "RX" });
  ui.dock = h("div", { class: "bt-dock" },
    h("div", { class: "bt-board", role: "status", "aria-live": "polite" }, ui.led,
      h("span", { class: "bt-names" }, ui.title, ui.detail),
      h("span", { class: "bt-lamps", "aria-hidden": "true" }, ui.tx, ui.rx)),
    h("div", { class: "bt-tools", role: "group", "aria-label": "Board tools" },
      tool("connect", "Connect", () => (state.port ? toggleSheet("connect") : connect())),
      tool("upload", "Upload", () => toggleSheet("upload")),
      tool("monitor", "Monitor", () => (state.sheet === "monitor" ? openSheet(null) : openMonitor())),
      tool("debug", "Debug", () => tell("cs:debug-toggle", {})),
      tool("help", "Driver help", () => toggleSheet("help"))));

  // --- Connect sheet
  ui.connectBody = h("div", { class: "bt-body" });
  // --- Upload sheet
  ui.uploadIntro = h("p", { class: "bt-lead" });
  ui.targetSelect = h("select", { id: "bt-target", onchange: () => {
    state.target = state.targets.find((item) => item.path === ui.targetSelect.value) || state.target;
    state.upload.parts = [];
    refresh();
  } });
  ui.targetRow = h("label", { class: "bt-field", for: "bt-target" }, h("span", { text: "Board program" }), ui.targetSelect);
  ui.parts = h("ul", { class: "bt-parts" });
  ui.interfaceBox = h("input", { type: "checkbox", id: "bt-interface", checked: true, onchange: () => { state.upload.parts = []; refresh(); } });
  ui.interfaceRow = h("label", { class: "bt-check", for: "bt-interface" }, ui.interfaceBox, h("span", { text: "Also write the web interface files" }));
  ui.eraseBox = h("input", { type: "checkbox", id: "bt-erase" });
  ui.eraseRow = h("label", { class: "bt-check", for: "bt-erase" }, ui.eraseBox,
    h("span", { text: "Erase the whole flash memory first (saved settings and Wi-Fi data are lost)" }));
  ui.bar = h("div", { class: "bt-bar", role: "progressbar", "aria-label": "Upload progress", "aria-valuemin": "0", "aria-valuemax": "100" }, h("span"));
  ui.phase = h("p", { class: "bt-phase", role: "status" });
  ui.uploadButton = h("button", { type: "button", class: "bt-primary", onclick: upload });
  ui.uploadNote = h("div", { class: "bt-note-slot" });
  ui.uploadBody = h("div", { class: "bt-body" }, ui.uploadIntro, ui.targetRow, ui.parts, ui.interfaceRow, ui.eraseRow,
    ui.bar, ui.phase, ui.uploadNote, h("div", { class: "bt-actions" }, ui.uploadButton));
  // --- Monitor sheet
  ui.screen = h("pre", { class: "bt-screen", tabindex: "0", "aria-label": "Serial output of the board",
    onscroll: () => { state.monitor.follow = ui.screen.scrollTop + ui.screen.clientHeight >= ui.screen.scrollHeight - 12; } });
  ui.line = h("input", { type: "text", class: "bt-line", "aria-label": "Text to send to the board", placeholder: "Type a line to send", autocomplete: "off", spellcheck: "false" });
  ui.monitorState = h("p", { class: "bt-phase", role: "status" });
  ui.monitorNote = h("div", { class: "bt-note-slot" });
  ui.monitorSwitch = h("button", { type: "button", onclick: () => (state.monitor.open ? closeMonitor() : openMonitor()) });
  ui.restart = h("button", { type: "button", text: "Restart board", onclick: restartBoard });
  ui.send = h("form", { class: "bt-send", onsubmit: (event) => { event.preventDefault(); sendLine(ui.line.value).then(() => { ui.line.value = ""; }); } },
    ui.line, h("button", { type: "submit", text: "Send" }));
  ui.monitorBody = h("div", { class: "bt-body" }, ui.monitorNote, ui.monitorState, ui.screen, ui.send,
    h("div", { class: "bt-actions" }, ui.restart,
      h("button", { type: "button", text: "Clear", onclick: () => { state.monitor.lines = [""]; ui.screen.textContent = ""; } }), ui.monitorSwitch));
  // --- Help sheet
  ui.helpBody = h("div", { class: "bt-body" },
    h("p", { class: "bt-lead", text: "The NanoKit talks to the computer through a Silicon Labs CP210x USB bridge. The computer needs the driver of that bridge once." }),
    h("dl", { class: "bt-help" },
      h("dt", { text: "Windows shows the board under “Other devices”, or the list after Connect is empty" }),
      h("dd", {}, "Windows has no driver for the bridge yet. Install the ",
        h("a", { href: DRIVER_DOWNLOAD, target: "_blank", rel: "noreferrer", text: "CP210x Universal Windows Driver from Silicon Labs" }),
        ". It is signed, so Windows installs it without any warning. Then unplug the board and plug it in again."),
      h("dt", { text: "The upload stops at “Starting the bootloader”" }),
      h("dd", { text: "Hold the BOOT button, press and release RST, release BOOT, then choose Upload again." }),
      h("dt", { text: "The port is busy" }),
      h("dd", { text: "Only one program can use the port. Close the Serial Monitor of PlatformIO or Arduino and any other tab of Circuit Studio." }),
      h("dt", { text: "The cable" }),
      h("dd", { text: "Some USB cables only charge. Use a cable that carries data, plugged straight into the computer." }),
      h("dt", { text: "Browser" }),
      h("dd", { text: "Use Chrome or Edge on a Windows, macOS or Linux computer. The board tools need the Web Serial API, which Safari does not offer." })),
    h("p", {}, h("a", { href: DRIVER_GUIDE, target: "_blank", rel: "noreferrer", text: "Read the USB driver guide" })));

  const sheet = (name, heading, body) => {
    const close = h("button", { type: "button", class: "bt-close", "aria-label": `Close ${heading}`, text: "×", onclick: () => openSheet(null) });
    const title = h("h2", { id: `bt-${name}-title`, tabindex: "-1", text: heading });
    ui[`${name}Sheet`] = h("section", { class: "bt-sheet", "data-sheet": name, "aria-labelledby": `bt-${name}-title`, hidden: true },
      h("header", {}, title, close), body);
    return ui[`${name}Sheet`];
  };
  root.append(
    sheet("connect", "Board", ui.connectBody),
    sheet("upload", "Upload to the board", ui.uploadBody),
    sheet("monitor", "Serial monitor", ui.monitorBody),
    sheet("help", "Driver help", ui.helpBody),
    ui.dock);
  root.addEventListener("keydown", (event) => { if (event.key === "Escape" && state.sheet) { openSheet(null); event.stopPropagation(); } });
  root.hidden = false;
}

function toggleSheet(name) { openSheet(state.sheet === name ? null : name); }

function openSheet(name) {
  const changed = state.sheet !== name;
  const previous = state.sheet;
  state.sheet = name;
  refresh();
  if (!changed) return;
  if (name) ui[`${name}Sheet`].querySelector("h2").focus({ preventScroll: true });
  else if (previous && ui[`${previous}Tool`]) ui[`${previous}Tool`].focus({ preventScroll: true });
}

function note(slot, sheetName) {
  const current = state.note && state.note.sheet === sheetName ? state.note : null;
  slot.replaceChildren();
  if (!current) return;
  const box = h("p", { class: `bt-note bt-${current.kind}`, role: current.kind === "error" ? "alert" : "status", text: current.text });
  slot.append(box);
  if (current.kind === "error" && current.detail && current.detail !== current.text) {
    slot.append(h("p", { class: "bt-technical", text: `Technical message: ${current.detail}` }));
  }
}

function paintConnect() {
  const body = ui.connectBody;
  const slot = h("div", { class: "bt-note-slot" });
  if (body.contains(document.activeElement)) ui.connectSheet.querySelector("h2").focus({ preventScroll: true });
  body.replaceChildren();
  if (!("serial" in navigator)) {
    body.append(
      h("p", { class: "bt-note bt-error", role: "alert", text: window.isSecureContext
        ? "This browser cannot reach USB serial devices."
        : "The board tools need a secure page (https) to reach USB devices." }),
      h("p", { text: "Open Circuit Studio in Chrome or Edge on a Windows, macOS or Linux computer. The wiring pictures work in every browser." }));
    return;
  }
  if (state.busy === "connect") {
    body.append(h("p", { class: "bt-phase", role: "status", text: "Restarting the board and reading its details." }));
    return;
  }
  if (state.board) {
    const expected = state.board.chip === BOARD_CHIP;
    body.append(
      h("p", { class: "bt-name", text: expected ? BOARD_NAME : `${state.board.chip} board` }),
      h("dl", { class: "bt-facts" },
        h("dt", { text: "Chip" }), h("dd", { text: state.board.description }),
        h("dt", { text: "Flash memory" }), h("dd", { text: state.board.flash ? state.board.flash.replace(/(\d+)/, "$1 ") : "not detected" }),
        h("dt", { text: "MAC address" }), h("dd", { text: state.board.mac.toUpperCase() }),
        h("dt", { text: "USB bridge" }), h("dd", { text: state.board.usb ? `Silicon Labs CP210x (${state.board.usb})` : "Silicon Labs CP210x" })));
    if (!expected) {
      body.append(h("p", { class: "bt-note bt-error", text: `The NanoKit Integrated ESP32 carries an ${BOARD_CHIP} chip. This board answers as ${state.board.chip}, so the projects of this repository are not written to it.` }));
    }
  } else {
    body.append(
      h("p", { class: "bt-lead", text: "Plug the NanoKit into a USB port of this computer, then choose the board from the list the browser shows." }),
      h("p", { class: "bt-quiet", text: "Connect restarts the board once to read its chip, memory and address." }));
  }
  note(slot, "connect");
  body.append(slot, h("div", { class: "bt-actions" },
    state.board || state.port ? h("button", { type: "button", text: "Disconnect", onclick: forget }) : null,
    h("button", { type: "button", class: "bt-primary", text: state.board ? "Read the board again" : "Connect", onclick: connect })));
}

function paintUpload() {
  const progress = state.upload;
  const target = state.target;
  const uploading = state.busy === "upload";
  const percent = Math.round(progress.fraction * 100);
  if (state.index === undefined) ui.uploadIntro.textContent = "Looking for the firmware of this project.";
  else if (!state.index) {
    ui.uploadIntro.textContent = "This copy of Circuit Studio has no firmware files. The published site receives them from GitHub Actions; on a PC, build the project with PlatformIO and run tools/firmware_bundle.py.";
  } else if (state.project && state.project.kind === "local") {
    ui.uploadIntro.textContent = `${state.project.name} is your own design. No firmware was built for it, so there is nothing to upload from this page, and the program of the project it may have been copied from is not offered: it would not fit this wiring. Export the design for PlatformIO & Circuit Studio and build it on a computer.`;
  } else if (!firmwareFits()) {
    ui.uploadIntro.textContent = "The firmware on the site was built from another version than this page, so it is not offered. Reload the page to get the matching version.";
    if (release && !state.asked) { state.asked = true; release.recover(); }
  } else if (!target) {
    ui.uploadIntro.textContent = state.project
      ? `${state.project.name} has no published firmware. Its last build on GitHub may have failed; the project folder still builds with PlatformIO on a PC.`
      : "Choose a project first.";
  } else {
    const commit = state.index.commit ? ` from commit ${state.index.commit.slice(0, 7)}` : "";
    ui.uploadIntro.textContent = `${state.project.name}, built by PlatformIO on GitHub${commit}. The board's current program is replaced.`;
  }
  ui.targetRow.hidden = state.targets.length < 2;
  if (ui.targetSelect.options.length !== state.targets.length || (target && ui.targetSelect.value !== target.path)) {
    ui.targetSelect.replaceChildren(...state.targets.map((item) => h("option", { value: item.path, text: targetLabel(item) })));
    if (target) ui.targetSelect.value = target.path;
  }
  ui.targetSelect.disabled = uploading;
  const hasInterface = Boolean(target && target.parts.some((part) => part.role === "filesystem"));
  ui.interfaceRow.hidden = !hasInterface;
  ui.eraseRow.hidden = !target;
  ui.interfaceBox.disabled = uploading;
  ui.eraseBox.disabled = uploading;

  const names = { bootloader: "Bootloader", partitions: "Partition table", otadata: "Start-up selection", application: "Program", filesystem: "Web interface files" };
  const shown = progress.parts.length ? progress.parts
    : ((target && target.parts) || []).filter((part) => ui.interfaceBox.checked || part.role !== "filesystem").map((part) => ({ ...part, status: "", done: 0 }));
  ui.parts.replaceChildren(...shown.map((part) => h("li", { class: part.status ? `bt-${part.status}` : null, style: `--bt-done:${Math.round(part.done * 100)}%` },
    h("span", { class: "bt-part-name", text: names[part.role] || part.role }),
    h("span", { class: "bt-part-size", text: `${kilobytes(part.size)} at 0x${hex(part.offset, 0)}` }))));
  ui.parts.hidden = !shown.length;

  ui.bar.hidden = !uploading;
  ui.bar.setAttribute("aria-valuenow", String(percent));
  ui.bar.firstChild.style.width = `${percent}%`;
  ui.phase.textContent = uploading ? `${progress.phase}${progress.phase === "Writing" ? `, ${percent}%` : ""}. Keep the cable plugged in.` : "";
  ui.phase.hidden = !uploading;
  ui.uploadTool.style.setProperty("--bt-progress", uploading ? `${percent}%` : "0%");
  ui.uploadButton.textContent = uploading ? "Uploading" : state.port ? "Upload" : "Connect the board first";
  ui.uploadButton.disabled = uploading || !target || !state.port || Boolean(state.busy) || (state.board && state.board.chip !== BOARD_CHIP);
  note(ui.uploadNote, "upload");
}

function paintMonitor() {
  const open = state.monitor.open;
  ui.monitorState.textContent = open ? `Reading at ${MONITOR_BAUD} baud.`
    : state.port ? "The monitor is closed." : "Connect the board to read what it prints.";
  ui.monitorSwitch.textContent = open ? "Close monitor" : "Open monitor";
  ui.monitorSwitch.disabled = !state.port || Boolean(state.busy);
  ui.restart.disabled = !open;
  ui.line.disabled = !open;
  ui.send.querySelector("button").disabled = !open;
  note(ui.monitorNote, "monitor");
}

function paintCable() {
  // The picture of the open project shows the USB cable as a short dashed line: light it with the link.
  const view = state.view;
  if (!view || !view.isConnected) return;
  const root = view.getRootNode();
  if (root && root.querySelector && !root.querySelector("#bt-cable-style")) {
    const style = document.createElement("style");
    style.id = "bt-cable-style";
    style.textContent = `
      svg[data-bt-link="on"] path.bt-cable { stroke: #7fd6a4; stroke-width: 2.6; stroke-dasharray: none; filter: drop-shadow(0 0 3px #7fd6a4); }
      svg[data-bt-link="busy"] path.bt-cable { stroke: #e0b16c; stroke-width: 2.8; stroke-dasharray: 5 5; filter: drop-shadow(0 0 3px #e0b16c); animation: bt-flow 0.45s linear infinite; }
      @keyframes bt-flow { to { stroke-dashoffset: 10; } }
      @media (prefers-reduced-motion: reduce) { svg[data-bt-link="busy"] path.bt-cable { animation: none; } }`;
    root.appendChild(style);
  }
  const cable = Array.from(view.querySelectorAll("path.hint")).find((path) => path.nextElementSibling && path.nextElementSibling.textContent === "USB");
  if (cable) cable.classList.add("bt-cable");
  const link = state.busy ? "busy" : state.port && (state.board || state.monitor.open) ? "on" : "off";
  view.setAttribute("data-bt-link", link);
}

function paintDock() {
  const supported = "serial" in navigator;
  const upload = state.busy === "upload";
  let mode = "off", title = "No board connected";
  let detail = state.unplugged ? "The board was unplugged. Plug it in again, then choose Connect." : "Plug the NanoKit into USB, then choose Connect.";
  if (!supported) { detail = "The board tools need Chrome or Edge on a computer."; }
  else if (state.busy === "connect") { mode = "busy"; title = "Looking for the board"; detail = "Restarting it once to read its details."; }
  else if (upload) { mode = "busy"; title = BOARD_NAME; detail = `Uploading ${state.project ? state.project.name : ""}, ${Math.round(state.upload.fraction * 100)}%`; }
  else if (state.board) {
    mode = state.board.chip === BOARD_CHIP ? "on" : "warn";
    title = state.board.chip === BOARD_CHIP ? BOARD_NAME : `${state.board.chip} board, not a NanoKit Integrated ESP32`;
    detail = [state.board.description, state.board.flash && `${state.board.flash.replace(/(\d+)/, "$1 ")} flash`,
      state.monitor.open && `Serial monitor at ${MONITOR_BAUD} baud`].filter(Boolean).join(", ");
  } else if (state.port) { mode = "warn"; title = "The board did not answer"; detail = "Open Connect to see what to try."; }
  ui.dock.dataset.mode = mode;
  ui.title.textContent = title;
  ui.detail.textContent = detail;
}

function refresh() {
  if (!ui.dock) return;
  const supported = "serial" in navigator;
  const upload = state.busy === "upload";
  // The page never reloads itself for a newer release while the board is being programmed or read.
  if (release) {
    if (state.busy || state.monitor.open) release.hold("board", upload ? "An upload is running." : "The Serial monitor is reading the board.");
    else release.release("board");
  }
  paintDock();
  for (const name of ["connect", "upload", "monitor", "help"]) {
    const open = state.sheet === name;
    ui[`${name}Sheet`].hidden = !open;
    ui[`${name}Tool`].setAttribute("aria-expanded", String(open));
  }
  ui.connectTool.querySelector(".bt-label").textContent = state.port ? "Board" : "Connect";
  ui.connectTool.dataset.active = String(Boolean(state.board));
  ui.uploadTool.dataset.active = String(upload);
  ui.monitorTool.dataset.active = String(state.monitor.open);
  ui.uploadTool.disabled = !supported;
  ui.monitorTool.disabled = !supported;
  paintConnect();
  paintUpload();
  paintMonitor();
  paintCable();
}

// ---------------------------------------------------------------------------------------------- start

function followProject(detail) {
  if (!detail || !detail.path) return;
  const changed = !state.project || state.project.path !== detail.path;
  state.project = { path: detail.path, name: detail.name, kind: detail.kind || "official" };
  state.view = detail.view || null;
  if (changed) {
    state.upload.parts = [];
    if (state.note && state.note.sheet === "upload") state.note = null;
    chooseTargets();
  }
  refresh();
}

function start() {
  const root = document.getElementById("bt-root");
  if (!root) return;
  build(root);
  document.addEventListener("cs:project", (event) => followProject(event.detail));
  // The Debug tool only opens and closes the Code panel; it needs no board and no Web Serial.
  document.addEventListener("cs:debug-state", (event) => {
    ui.debugTool.dataset.active = String(Boolean(event.detail && event.detail.open));
    ui.debugTool.setAttribute("aria-expanded", String(Boolean(event.detail && event.detail.open)));
  });
  if (window.circuitStudio && window.circuitStudio.current) followProject(window.circuitStudio.current());
  if ("serial" in navigator) {
    navigator.serial.addEventListener("disconnect", (event) => {
      if (!state.port || event.target !== state.port) return;
      state.monitor.open = false;
      state.port = null;
      state.board = null;
      state.unplugged = true;
      refresh();
      tell("cs:serial-state", { state: "lost" });
    });
  }
  refresh();
  loadIndex();
}

// Kept reachable for the browser tests of the repository tools (they compare md5Hex with a reference).
window.nanokitBoardTools = { md5Hex, state };

start();
