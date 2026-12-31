// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// NanoKit Circuit Studio - a design as data.
//
// Everything the project editor knows about a design, without a page: what a design file holds, how a copy of an
// official project is made, which wirings are refused and why, how the picture is drawn, and what is written when
// a design is exported. No function here touches the document, the network, storage or a board, so the same code
// runs in the browser (window.nanokitDesign) and under Node for the repository's tests (module.exports).
//
//   blank, fromOfficial      a new design; an editable copy of an official project (.genius/design.json)
//   parse, serialise         the .nanokit.json file. A file is data from somewhere else: it is checked field by
//                            field, unknown fields are dropped, and nothing in it is ever run.
//   validate                 blockers and warnings from the board registry and the parts library. A software check
//                            reads a description: it cannot see real parts and certifies nothing.
//   render                   the same picture contract as the generated circuit views (cards, wires, pads)
//   project, zip             the PlatformIO & Circuit Studio export, as files and as one archive

(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.nanokitDesign = factory();
})(typeof self !== "undefined" ? self : this, () => {
  "use strict";

  const FORMAT = "nanokit-design";
  const SCHEMA = 1;
  const MAX_FILE_BYTES = 1024 * 1024;         // a design is a few kilobytes; a megabyte is already a mistake
  const LIMITS = { components: 40, terminals: 40, text: 400, note: 4000, sources: 12, source: 200 * 1024 };
  const CREDIT = "© 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir";
  const DISCLAIMER = "These checks compare the design with the board registry and the parts library. They cannot see your real parts, "
    + "measure a voltage or a current, or know how a module is built: they do not certify that a circuit is electrically safe. "
    + "Read the datasheet of every part and have mains wiring done by a qualified person.";
  const KINDS = ["sensor", "actuator", "driver", "display", "storage", "comm", "power", "node", "other"];
  const RAILS = ["5V", "3V3", "GND", "external", "none"];
  const DIRS = ["out", "in", "bidir"];
  const TYPES = ["gpio", "pwm", "adc", "dac", "i2c", "spi", "uart", "i2s", "touch"];
  const SHIFTS = ["divider", "shifter", "present", "required"];
  const SIGNAL = { out: "#4dd4ff", in: "#ffd166", bi: "#c792ea", v33: "#ff9f43", v5: "#ff5c6c", gnd: "#a9b6c7", none: "#5b6b80" };
  const SIGNAL_WORD = { out: "OUT", in: "IN", bi: "I/O", v33: "3V3", v5: "5V", gnd: "GND", none: "-" };
  const KIND_COLORS = { sensor: "#ad8cff", actuator: "#f0a560", driver: "#f0a24a", display: "#e3a0ed", storage: "#9fb0c8", comm: "#4ed6c4",
    power: "#7ccd91", node: "#66d4ff", other: "#b0b8c6" };

  class DesignError extends Error {
    constructor(kind, message, problems) { super(message); this.name = "DesignError"; this.kind = kind; this.problems = problems || [message]; }
  }

  // ------------------------------------------------------------------------------------------- small helpers

  const clone = (value) => JSON.parse(JSON.stringify(value));
  const text = (value, limit = LIMITS.text) => (typeof value === "string" ? value.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "").slice(0, limit) : "");
  const xml = (value) => String(value).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const slug = (value, fallback = "part") => (String(value).toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "") || fallback).replace(/^([0-9])/, "p$1").slice(0, 40);
  const round = (value) => Math.round(value * 10) / 10;

  function uid(random = Math.random) {
    let out = "";
    for (let index = 0; index < 10; index += 1) out += "abcdefghijklmnopqrstuvwxyz0123456789"[Math.floor(random() * 36)];
    return "d-" + out;
  }

  const boardPin = (board, pin) => board.pins.find((entry) => entry.pin === pin) || null;
  function pinName(board, pin) {
    const entry = boardPin(board, pin);
    if (!entry) return `Pin ${pin}`;
    if (entry.rail) return `Pin ${pin} (${entry.rail === "3V3" ? "3.3 V" : entry.rail === "5V" ? "5 V" : entry.rail})`;
    return entry.gpio === null || entry.gpio === undefined ? `Pin ${pin} (${entry.label})` : `Pin ${pin} / GPIO${entry.gpio}`;
  }
  const signalOf = (terminal) => (terminal.rail ? ({ GND: "gnd", "3V3": "v33", "5V": "v5" }[terminal.rail] || "none")
    : terminal.dir === "out" ? "out" : terminal.dir === "bidir" ? "bi" : "in");
  const partsById = (parts) => (parts instanceof Map ? parts : new Map((parts || []).map((part) => [part.id, part])));

  // ---------------------------------------------------------------------------------------------- the model

  function blank(name, board, now = new Date()) {
    const stamp = now.toISOString();
    return { format: FORMAT, schema: SCHEMA, id: uid(), name: text(name, 80).trim() || "My NanoKit project", summary: "", notes: "", author: "",
      board: { id: "nanokit-esp32", revision: (board && board.board && board.board.revision) || (board && board.revision) || null },
      parent: null, created: stamp, modified: stamp, components: [], settings: {}, sources: [] };
  }

  // A terminal as the design keeps it. `fallback` supplies what a parts-library terminal says when the file is silent.
  function cleanTerminal(raw, problems, where) {
    const terminal = { name: text(raw.name, 60).trim() };
    if (!terminal.name) problems.push(`${where}: a terminal has no name`);
    if (raw.rail !== undefined && raw.rail !== null) {
      if (!RAILS.includes(raw.rail)) problems.push(`${where}, ${terminal.name}: unknown rail ${JSON.stringify(raw.rail).slice(0, 30)}`);
      terminal.rail = raw.rail;
    } else {
      terminal.dir = DIRS.includes(raw.dir) ? raw.dir : "in";
      terminal.type = TYPES.includes(raw.type) ? raw.type : "gpio";
      if (raw.level === "5V") terminal.level = "5V";
      if (SHIFTS.includes(raw.level_shift)) terminal.level_shift = raw.level_shift;
    }
    if (raw.pin === null || raw.pin === undefined) terminal.pin = null;
    else if (Number.isInteger(raw.pin) && raw.pin >= 1 && raw.pin <= 40) terminal.pin = raw.pin;
    else { problems.push(`${where}, ${terminal.name}: Pin must be a whole number from 1 to 40`); terminal.pin = null; }
    if (typeof raw.symbol === "string" && /^[A-Za-z_][A-Za-z0-9_]{0,60}$/.test(raw.symbol)) terminal.symbol = raw.symbol;
    if (raw.note) terminal.note = text(raw.note);
    return terminal;
  }

  // Checks a design field by field and returns a clean copy. Unknown fields are not carried over.
  function sanitise(raw) {
    const problems = [];
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw new DesignError("format", "This is not a NanoKit design.");
    if (raw.format !== FORMAT) throw new DesignError("format", "This file is not a NanoKit design (.nanokit.json).");
    if (!Number.isInteger(raw.schema) || raw.schema < 1) throw new DesignError("format", "The design does not say which version of the format it uses.");
    if (raw.schema > SCHEMA) throw new DesignError("incompatible", `This design was written by a newer Circuit Studio (format ${raw.schema}; this page reads up to ${SCHEMA}). Reload the page and try again.`);
    const design = { format: FORMAT, schema: SCHEMA };
    design.id = typeof raw.id === "string" && /^d-[a-z0-9]{6,24}$/.test(raw.id) ? raw.id : uid();
    design.name = text(raw.name, 80).trim() || "Untitled design";
    design.summary = text(raw.summary, 300);
    design.notes = text(raw.notes, LIMITS.note);
    design.author = text(raw.author, 80);
    const board = raw.board && typeof raw.board === "object" ? raw.board : {};
    if (board.id && board.id !== "nanokit-esp32") problems.push(`the design is for the board ${text(String(board.id), 40)}, and this editor draws the NanoKit Integrated ESP32`);
    design.board = { id: "nanokit-esp32", revision: board.revision ? text(String(board.revision), 40) : null };
    const parent = raw.parent && typeof raw.parent === "object" ? raw.parent : null;
    design.parent = parent && typeof parent.id === "string" && /^[a-z_]+\/[A-Za-z0-9_\-/]{1,120}$/.test(parent.id)
      ? { id: parent.id, name: text(parent.name, 120), release: text(parent.release, 40), credit: text(parent.credit, 200), wiring: text(parent.wiring, 20000) } : null;
    const date = (value) => (typeof value === "string" && !Number.isNaN(Date.parse(value)) ? new Date(value).toISOString() : new Date(0).toISOString());
    design.created = date(raw.created);
    design.modified = date(raw.modified);
    design.components = [];
    const list = Array.isArray(raw.components) ? raw.components : [];
    if (!Array.isArray(raw.components)) problems.push("the design has no list of components");
    if (list.length > LIMITS.components) problems.push(`more than ${LIMITS.components} components`);
    const seen = new Set();
    for (const item of list.slice(0, LIMITS.components)) {
      if (!item || typeof item !== "object") { problems.push("a component is not an object"); continue; }
      const id = typeof item.id === "string" && /^[a-z][a-z0-9_]{0,40}$/.test(item.id) ? item.id : null;
      if (!id) { problems.push(`a component has no usable id (${JSON.stringify(item.id).slice(0, 30)})`); continue; }
      if (seen.has(id)) { problems.push(`two components are called ${id}`); continue; }
      seen.add(id);
      const component = { id, name: text(item.name, 80).trim() || id, part: typeof item.part === "string" && /^[a-z0-9]+(-[a-z0-9]+)*$/.test(item.part) ? item.part : null,
        quantity: Number.isInteger(item.quantity) && item.quantity >= 1 && item.quantity <= 99 ? item.quantity : 1,
        kind: KINDS.includes(item.kind) ? item.kind : "other", side: item.side === "right" ? "right" : "left", terminals: [] };
      if (Array.isArray(item.also)) component.also = item.also.filter((entry) => typeof entry === "string" && /^[a-z0-9]+(-[a-z0-9]+)*$/.test(entry)).slice(0, 6);
      if (item.note) component.note = text(item.note);
      if (typeof item.address === "string" && /^0x[0-9A-Fa-f]{2}(\/0x[0-9A-Fa-f]{2})?$/.test(item.address)) component.address = item.address;
      const terminals = Array.isArray(item.terminals) ? item.terminals : [];
      if (terminals.length > LIMITS.terminals) problems.push(`${id}: more than ${LIMITS.terminals} terminals`);
      for (const terminal of terminals.slice(0, LIMITS.terminals)) {
        if (terminal && typeof terminal === "object") component.terminals.push(cleanTerminal(terminal, problems, id));
        else problems.push(`${id}: a terminal is not an object`);
      }
      design.components.push(component);
    }
    design.settings = {};
    design.sources = [];
    const sources = Array.isArray(raw.sources) ? raw.sources : [];
    if (sources.length > LIMITS.sources) problems.push(`more than ${LIMITS.sources} source files`);
    for (const source of sources.slice(0, LIMITS.sources)) {
      if (!source || typeof source.path !== "string" || typeof source.text !== "string") { problems.push("a source file has no path or no text"); continue; }
      if (!/^[A-Za-z0-9_][A-Za-z0-9_.\-]*(\/[A-Za-z0-9_][A-Za-z0-9_.\-]*){0,4}$/.test(source.path) || source.path.includes("..")) { problems.push(`a source file has an unusable path (${source.path.slice(0, 40)})`); continue; }
      if (source.text.length > LIMITS.source) { problems.push(`${source.path} is larger than ${LIMITS.source / 1024} KB`); continue; }
      design.sources.push({ path: source.path, text: source.text });
    }
    if (problems.length) throw new DesignError("invalid", `The design cannot be used: ${problems[0]}.`, problems);
    return design;
  }

  // Lines of a source file that look like a stored secret are not imported: a design file travels between people.
  const SECRET_LINE = /(pass(word|wd|phrase)?|secret|token|api[_-]?key|private[_-]?key|ssid|credential)\w*\s*(\[\s*\])?\s*[:=]\s*["'][^"']+["']/i;
  function scrubSecrets(source) {
    let removed = 0;
    const lines = source.text.split("\n").map((line) => {
      if (!SECRET_LINE.test(line)) return line;
      removed += 1;
      return line.replace(/(["'])[^"']+\1/, '""') + "  // value removed on import: it looked like a password, a key or a network name";
    });
    return { source: { path: source.path, text: lines.join("\n") }, removed };
  }

  // Reads a .nanokit.json file. Throws a DesignError that says what is wrong; never runs anything from the file.
  function parse(fileText, { maxBytes = MAX_FILE_BYTES } = {}) {
    if (typeof fileText !== "string") throw new DesignError("format", "The file could not be read as text.");
    if (fileText.length > maxBytes) throw new DesignError("size", `The file is larger than ${Math.round(maxBytes / 1024)} KB, which no design needs. It was not opened.`);
    let raw;
    try { raw = JSON.parse(fileText); } catch (error) { throw new DesignError("format", "The file is not valid JSON, so it is not a NanoKit design."); }
    const design = sanitise(raw);
    const notes = [];
    let removed = 0;
    design.sources = design.sources.map((source) => { const result = scrubSecrets(source); removed += result.removed; return result.source; });
    if (removed) notes.push(`${removed} line${removed === 1 ? "" : "s"} in the attached source files looked like a password, a key or a network name. The values were removed.`);
    return { design, notes };
  }

  const serialise = (design) => JSON.stringify(sanitise(design), null, 1) + "\n";

  // The wiring alone, in a fixed order: two designs with the same string are wired the same.
  function wiringKey(design) {
    return JSON.stringify(design.components.map((component) => [component.id, component.part, component.quantity,
      component.terminals.map((terminal) => [terminal.name, terminal.pin, terminal.rail || "", terminal.level_shift || ""])]));
  }
  const changedFromParent = (design) => Boolean(design.parent && design.parent.wiring && design.parent.wiring !== wiringKey(design));

  // An editable copy of an official project, from its published description. Nothing is dropped: a project that the
  // editor cannot draw in full is refused with the reason the description gives.
  function fromOfficial(file, { release = "", now = new Date() } = {}) {
    if (!file || file.format !== FORMAT || file.origin !== "official") throw new DesignError("format", "This project has no description the editor can copy.");
    if (file.schema > SCHEMA) throw new DesignError("incompatible", "This project was described by a newer Circuit Studio. Reload the page and try again.");
    if (!file.editable) throw new DesignError("not-editable", file.reason || "This project cannot be copied into the editor.");
    const design = blank(`Copy of ${file.name}`, { revision: file.board && file.board.revision }, now);
    design.summary = text(file.summary, 300);
    design.components = file.components.map((component) => {
      const pins = component.terminals.map((terminal) => terminal.pin).filter((pin) => Number.isInteger(pin));
      const right = pins.filter((pin) => pin > 20).length;
      return { id: component.id, name: component.name, part: component.part || null, quantity: component.quantity || 1, kind: KINDS.includes(component.kind) ? component.kind : "other",
        side: pins.length ? (right * 2 > pins.length ? "right" : "left") : "right", ...(component.also ? { also: component.also } : {}),
        ...(component.note ? { note: text(component.note) } : {}), ...(component.address ? { address: component.address } : {}),
        terminals: component.terminals.map((terminal) => ({ ...terminal })) };
    });
    // Keep each side in the order of the board Pins, so the copy starts as tidy as the original.
    const clean = sanitise(design);
    clean.parent = { id: file.id, name: file.name, release, credit: text(file.credit, 200), wiring: wiringKey(clean) };
    return clean;
  }

  // A part of the library as a new component of the design.
  function addPart(design, part, { side } = {}) {
    const taken = new Set(design.components.map((component) => component.id));
    const base = slug(part.id);
    let id = base;
    for (let count = 2; taken.has(id); count += 1) id = `${base}_${count}`;
    const count = (which) => design.components.filter((component) => component.side === which).length;
    const component = { id, name: part.name, part: part.id, quantity: 1, kind: KINDS.includes(part.kind) ? part.kind : "other",
      side: side || (count("left") <= count("right") ? "left" : "right"),
      terminals: (part.terminals || []).map((terminal) => (terminal.rail ? { name: terminal.name, rail: terminal.rail, pin: null }
        : { name: terminal.name, dir: terminal.dir || "in", type: terminal.type || "gpio", ...(terminal.level ? { level: terminal.level } : {}), pin: null })) };
    if (part.i2c_address) component.address = String(part.i2c_address).split(/[ ,]/)[0];
    design.components.push(component);
    return component;
  }

  // ------------------------------------------------------------------------------------------------ checks

  const supplyRail = (component) => { const supply = component.terminals.find((terminal) => terminal.rail && terminal.rail !== "GND"); return supply ? supply.rail : null; };
  const role = (terminal) => (terminal.name.toUpperCase().match(/^(SDA|SCL|MOSI|MISO|SCK|SCLK|CS|BCLK|LRCLK|WS|DIN|DOUT|TX|RX)/) || [""])[0];

  // What a board Pin would mean for one terminal: null when it may be used, else the reason it may not.
  function refusal(terminal, entry) {
    if (!entry) return "there is no such Pin";
    if (terminal.rail) {
      if (terminal.rail === "external" || terminal.rail === "none") return "this terminal is fed from its own supply, not from a board Pin";
      if (!entry.rail) return `this terminal needs a supply Pin, and Pin ${entry.pin} is a signal`;
      if (terminal.rail === "GND" ? entry.rail !== "GND" : entry.rail === "GND") return terminal.rail === "GND" ? "ground goes to a GND Pin" : "a supply terminal cannot go to GND";
      return null;
    }
    if (entry.rail) return `Pin ${entry.pin} is the ${entry.rail} rail, not a signal`;
    if (entry.gpio === null || entry.gpio === undefined) return `Pin ${entry.pin} (${entry.label}) is not a GPIO`;
    if (entry.flash) return `GPIO${entry.gpio} belongs to the board's own flash memory`;
    if (entry.input_only && terminal.dir !== "in") return `GPIO${entry.gpio} is input only: the board cannot drive it`;
    if (terminal.type === "adc" && !entry.adc_unit) return `GPIO${entry.gpio} has no analog input`;
    if (terminal.type === "dac" && (entry.dac === null || entry.dac === undefined)) return `GPIO${entry.gpio} has no analog output`;
    if (terminal.type === "touch" && (entry.touch === null || entry.touch === undefined)) return `GPIO${entry.gpio} has no touch input`;
    return null;
  }

  // The Pins a terminal may go to, for the wiring table and for the pads lit while a wire is being drawn.
  function pinOptions(design, board, component, terminal) {
    return board.pins.map((entry) => {
      const why = refusal(terminal, entry);
      const users = [];
      for (const other of design.components) for (const candidate of other.terminals) {
        if (candidate !== terminal && candidate.pin === entry.pin && !candidate.rail) users.push(`${candidate.name} of ${other.name}`);
      }
      return { pin: entry.pin, label: pinName(board, entry.pin), ok: !why, why: why || "", users: terminal.rail ? [] : users };
    });
  }

  function validate(design, board, parts) {
    const library = partsById(parts);
    const items = [];
    const add = (level, rule, component, index, message) => items.push({ level, rule, component: component ? component.id : null,
      terminal: index, pin: component && index !== null && index !== undefined ? component.terminals[index].pin : null, message });
    if (!design.components.length) add("note", "empty", null, null, "The design has no parts yet. Add one from the parts library.");
    const byPin = new Map();
    for (const component of design.components) {
      const part = component.part ? library.get(component.part) : null;
      if (component.part && !part) add("warning", "unknown-part", component, null, `${component.name}: the part "${component.part}" is not in this version of the parts library, so nothing about it can be checked.`);
      const supply = supplyRail(component);
      const usual = part && part.supply ? part.supply.rail : null;
      component.terminals.forEach((terminal, index) => {
        const where = `${terminal.name} of ${component.name}`;
        const entry = terminal.pin === null ? null : boardPin(board, terminal.pin);
        if (terminal.rail) {
          if (terminal.rail === "external" || terminal.rail === "none") {
            if (terminal.pin !== null) add("blocker", "own-supply", component, index, `${where} is fed from the part's own supply. It must not be wired to ${pinName(board, terminal.pin)}.`);
            else if (terminal.rail === "external") add("note", "own-supply", component, index, `${where} comes from a separate supply. Join the ground of that supply with a GND Pin of the board.`);
            return;
          }
          if (terminal.pin === null) {
            add("blocker", terminal.rail === "GND" ? "no-ground" : "no-supply", component, index, terminal.rail === "GND"
              ? `${where} is not connected. Without a common ground no signal of this part means anything.` : `${where} is not connected, so the part has no supply.`);
            return;
          }
          const why = refusal(terminal, entry);
          if (why) { add("blocker", "wrong-rail", component, index, `${where} on ${pinName(board, terminal.pin)}: ${why}.`); return; }
          if (terminal.rail !== "GND" && entry.rail !== terminal.rail) add("blocker", "wrong-rail", component, index, `${where} is marked ${terminal.rail} but is wired to the ${entry.rail} rail (Pin ${entry.pin}).`);
          if (terminal.rail !== "GND" && usual && usual !== "external" && usual !== terminal.rail) {
            add("warning", "unusual-supply", component, index, `${where}: the parts library lists ${usual === "5V" ? "5 V" : "3.3 V"} as the usual supply of this part, and the design feeds it from ${terminal.rail === "5V" ? "5 V" : "3.3 V"}. ${(part.supply.note || "Check the datasheet of your module.")}`);
          }
          return;
        }
        if (terminal.pin === null) { add("warning", "unconnected", component, index, `${where} is not connected to a board Pin.`); return; }
        const why = refusal(terminal, entry);
        if (why) {
          const rule = entry && entry.flash ? "flash-pin" : entry && entry.input_only && terminal.dir !== "in" ? "input-only" : "not-usable";
          add("blocker", rule, component, index, `${where} on ${pinName(board, terminal.pin)}: ${why}.`);
          return;
        }
        if (!byPin.has(terminal.pin)) byPin.set(terminal.pin, []);
        byPin.get(terminal.pin).push({ component, terminal, index });
        if (entry.uart0) add("warning", "uart0", component, index, `${where} uses ${pinName(board, terminal.pin)}, the USB-serial line of the board: upload and the Serial Monitor need it.`);
        if (entry.strapping) add("warning", "boot", component, index, `${where} uses ${pinName(board, terminal.pin)}, which the chip reads while it starts: ${entry.strapping}.`);
        else if (entry.strapping_minor) add("warning", "boot", component, index, `${where} uses ${pinName(board, terminal.pin)}, which matters while the board starts: ${entry.strapping_minor}.`);
        if (entry.builtin_led) add("note", "onboard-led", component, index, `${where} shares ${pinName(board, terminal.pin)} with the onboard LED, which will follow this signal.`);
        if (terminal.type === "adc" && entry.adc_unit === 2) add("warning", "adc2", component, index, `${where} is an analog input on ${pinName(board, terminal.pin)} (ADC2): readings stop while Wi-Fi is on.`);
        // A part that can put 5 V on a board Pin.
        if (terminal.level === "5V" && terminal.dir !== "out") {
          const shift = terminal.level_shift;
          if (shift === "divider" && terminal.dir === "bidir") {
            add("blocker", "level", component, index, `${where} goes both ways, and a resistor divider only works in one direction. Use a level shifter for this line.`);
          } else if (shift === "divider" || shift === "shifter" || shift === "present") {
            add("note", "level", component, index, shift === "divider"
              ? `${where} reaches ${pinName(board, terminal.pin)} through a divider of 1 kOhm and 2 kOhm (5 V x 2/3 is about 3.3 V): the pair this repository's robots document for such a line. Build it before you connect the part.`
              : `${where} reaches ${pinName(board, terminal.pin)} through a level shifter. Wire its low side to 3.3 V and its high side to 5 V.`);
          } else if (supply === "3V3") {
            add("warning", "level", component, index, `${where} can carry 5 V when the part is fed from 5 V. This design feeds the part from 3.3 V, which keeps the line at 3.3 V. ${(part && part.supply && part.supply.note) || ""}`.trim());
          } else {
            add("blocker", "level", component, index, `${where} can put 5 V on ${pinName(board, terminal.pin)}, and the ESP32 is not 5 V tolerant. Put a divider (1 kOhm and 2 kOhm) or a level shifter in this line.`);
          }
        } else if (terminal.level_shift && terminal.level !== "5V") {
          add("note", "level", component, index, `${where} has level shifting selected, but the parts library does not list it as a 5 V line.`);
        }
      });
      if (component.quantity > 1 && component.terminals.some((terminal) => terminal.type === "i2c") && component.address) {
        add("warning", "i2c-address", component, null, `${component.name}: ${component.quantity} parts of the same kind usually answer at the same I2C address (${component.address}). They need different addresses or a multiplexer.`);
      }
    }
    // Pins that more than one terminal uses.
    for (const [pin, users] of byPin) {
      if (users.length < 2) continue;
      const names = users.map((user) => `${user.terminal.name} of ${user.component.name}`).join(" and ");
      const first = users[0];
      const roles = new Set(users.map((user) => role(user.terminal)));
      const types = new Set(users.map((user) => user.terminal.type));
      if (types.size === 1 && (types.has("i2c") || types.has("spi") || types.has("i2s")) && roles.size === 1 && !roles.has("") && !roles.has("CS")) continue;   // one bus line, shared as a bus is
      if (types.has("i2c") || types.has("spi") || types.has("i2s")) {
        add("blocker", "bus", first.component, first.index, `${pinName(board, pin)} is shared by ${names}. A bus line may only be shared with the same line of another part${roles.has("CS") ? ", and every part needs its own CS" : ""}.`);
        continue;
      }
      const drivers = users.filter((user) => user.terminal.dir === "in");
      const driven = users.filter((user) => user.terminal.dir !== "in");
      if (drivers.length > 1) add("blocker", "two-drivers", first.component, first.index, `${pinName(board, pin)} is driven by ${drivers.map((user) => `${user.terminal.name} of ${user.component.name}`).join(" and ")}. Two outputs on one line fight each other.`);
      else if (drivers.length === 1 && driven.length) add("blocker", "two-drivers", first.component, first.index, `${pinName(board, pin)} is shared by ${names}: the board would drive a line that a part also drives.`);
      else add("warning", "shared-pin", first.component, first.index, `${pinName(board, pin)} drives ${names}. They will always switch together.`);
    }
    // Two different parts that usually answer at the same I2C address on the same lines.
    const addresses = new Map();
    for (const component of design.components) {
      const sda = component.terminals.find((terminal) => terminal.type === "i2c" && role(terminal) === "SDA" && terminal.pin !== null);
      if (!sda || !component.address) continue;
      const key = `${sda.pin}:${component.address.split("/")[0].toLowerCase()}`;
      if (addresses.has(key)) add("warning", "i2c-address", component, null, `${component.name} and ${addresses.get(key).name} usually answer at the same I2C address (${component.address.split("/")[0]}) on the same lines. Addresses here come from general knowledge of the parts: run the I2C Scanner example to see what yours answer.`);
      else addresses.set(key, component);
    }
    const of = (level) => items.filter((item) => item.level === level);
    return { blockers: of("blocker"), warnings: of("warning"), notes: of("note"), items, disclaimer: DISCLAIMER,
      checked: ["one driver per line", "input-only Pins", "flash Pins", "boot and USB-serial Pins", "5 V lines into 3.3 V Pins", "supply and ground of every part", "shared bus lines", "I2C addresses of known parts"],
      notChecked: ["currents and the power budget of the supply", "pull-up and series resistors", "the real pinout and voltage of your module", "anything connected to mains"] };
  }

  // ---------------------------------------------------------------------------------------------- the picture

  const STYLE = `.bg{fill:#0b1220}.frame{fill:none;stroke:#1d2a3d;stroke-width:1.5}
text{font-family:ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;fill:#e8eef6}
.kicker{font-size:11px;font-weight:700;letter-spacing:2.4px;fill:#4dd4ff}
.title{font-size:25px;font-weight:700;fill:#f6f9fd}.sub{font-size:13px;fill:#b3c0d1}
.mute{font-size:11.5px;fill:#8ea0b6}.tiny{font-size:10.5px;fill:#8ea0b6}
.chip{fill:#13233a;stroke:#27405f}.chiptext{font-size:11px;font-weight:600;fill:#cfe3f7}.chip.bad{fill:#3a1418;stroke:#ef747d}
.hole{fill:#d9b56a;stroke:#5a1418;stroke-width:1.5}.hit{fill:#fff;fill-opacity:0}
.padno{font-size:10px;fill:#5f7188;font-weight:600}.padno.on{font-size:12px;font-weight:800}
.cardbox{fill:#101b2d;stroke-width:1.6}.cardname{font-size:13.5px;font-weight:700;fill:#f2f6fb}
.pin{font-size:12px;fill:#dbe4ef}.tag{font-size:11.5px;font-weight:700}.word{font-size:8.5px;font-weight:800}
.rule{stroke:#1c2a40;stroke-width:1}.row{fill:#fff;fill-opacity:0}
.base{fill:none;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round;opacity:.78}
.flow{fill:none;stroke-width:2.8;stroke-linecap:round;stroke-dasharray:1.5 16.5;filter:brightness(1.7)}
.f-out{animation:flowOut 1.25s linear infinite}.f-in{animation:flowIn 1.25s linear infinite}
.f-bi{animation:flowOut 1.25s linear infinite alternate}
.halo{fill:none;stroke-width:9;stroke-linecap:round;stroke-linejoin:round;opacity:0}
.pulse{opacity:0;transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}
.s-blocked .base{stroke-dasharray:7 6}.s-blocked .flow{display:none}
.row{cursor:crosshair}.row:hover{fill-opacity:.07}.row.ed-from{fill:#4dd4ff;fill-opacity:.16;stroke:#4dd4ff;stroke-width:1.2}
.hit.ed-ok{fill:#59d98e;fill-opacity:.3;stroke:#59d98e;stroke-width:1.6}.hit.ed-no{fill:#ef747d;fill-opacity:.08}
.ed-rubber{fill:none;stroke:#e8eef6;stroke-width:2;stroke-dasharray:5 5;pointer-events:none}
.foot{font-size:11px;fill:#7f90a6}
@keyframes flowOut{to{stroke-dashoffset:-18}}
@keyframes flowIn{to{stroke-dashoffset:18}}
@keyframes pulse{0%{opacity:.9;transform:scale(1)}100%{opacity:0;transform:scale(2.3)}}
@media (prefers-reduced-motion:reduce){.flow,.pulse{animation:none}}`;

  const VIEW = { width: 1280, boardX: 435.1, boardY: 70, boardWidth: 576.4, cardWidth: 300, leftX: 40, rightX: 940, head: 46, row: 26, gap: 16 };

  // A path through corner points with rounded corners, like the wires of the generated views.
  function route(points) {
    let out = `M${round(points[0][0])} ${round(points[0][1])}`;
    for (let index = 1; index < points.length; index += 1) {
      const [x, y] = points[index];
      const next = points[index + 1];
      if (!next) { out += `L${round(x)} ${round(y)}`; break; }
      const [px, py] = points[index - 1];
      const radius = Math.min(8, Math.hypot(x - px, y - py) / 2, Math.hypot(next[0] - x, next[1] - y) / 2);
      const from = [x - Math.sign(x - px) * radius, y - Math.sign(y - py) * radius];
      const to = [x + Math.sign(next[0] - x) * radius, y + Math.sign(next[1] - y) * radius];
      out += `L${round(from[0])} ${round(from[1])}Q${round(x)} ${round(y)} ${round(to[0])} ${round(to[1])}`;
    }
    return out;
  }

  function wrap(value, width) {
    const lines = [""];
    for (const word of String(value).split(/\s+/).filter(Boolean)) {
      if ((lines[lines.length - 1] + " " + word).trim().length > width) lines.push(word);
      else lines[lines.length - 1] = (lines[lines.length - 1] + " " + word).trim();
    }
    return lines.filter(Boolean);
  }
  const clip = (value, length) => (String(value).length > length ? String(value).slice(0, length - 1) + "…" : String(value));

  // Draws a design. The marks the studio reads are those of the generated views: .section, .card[data-component],
  // .wire[data-pin][data-component][data-label][data-signal][data-order], .hit[data-pin]. Rows carry
  // data-terminal so the editor knows which terminal was pointed at.
  function render(design, board, parts, { image = "board-top.webp", verdict = null } = {}) {
    const art = board.artwork;
    const scale = VIEW.boardWidth / art.width;
    const boardHeight = art.height * scale;
    const pad = (pin) => { const [x, y] = art.pads[String(pin)]; return [VIEW.boardX + x * scale, VIEW.boardY + y * scale]; };
    const result = verdict || validate(design, board, parts);
    const blocked = new Set(result.blockers.filter((item) => item.terminal !== null && item.terminal !== undefined).map((item) => `${item.component}/${item.terminal}`));

    // Cards, per side, in the order of the design.
    const cards = [];
    const cursor = { left: 226, right: 440 };          // left: under the title; right: under the wide head of the board
    for (const component of design.components) {
      const side = component.side === "right" ? "right" : "left";
      const height = VIEW.head + Math.max(1, component.terminals.length) * VIEW.row + 10;
      cards.push({ component, side, x: side === "left" ? VIEW.leftX : VIEW.rightX, y: cursor[side], height });
      cursor[side] += height + VIEW.gap;
    }
    const bottom = Math.max(VIEW.boardY + boardHeight, cursor.left, cursor.right);

    // Wires: one lane each beside the board, so no two share a vertical stretch.
    const wires = [];
    for (const card of cards) {
      card.component.terminals.forEach((terminal, index) => {
        if (terminal.pin === null || !art.pads[String(terminal.pin)]) return;
        const [px, py] = pad(terminal.pin);
        wires.push({ card, terminal, index, px, py, padSide: terminal.pin <= 20 ? "left" : "right", rowY: card.y + VIEW.head + 13 + index * VIEW.row });
      });
    }
    const lanes = { left: 0, right: 0 };
    const count = { left: wires.filter((wire) => wire.padSide === "left" || wire.card.side === "left").length, right: wires.filter((wire) => wire.padSide === "right" || wire.card.side === "right").length };
    const step = { left: Math.min(12, 150 / Math.max(1, count.left)), right: Math.min(12, 150 / Math.max(1, count.right)) };
    const lane = (side) => { const index = lanes[side]; lanes[side] += 1; return side === "left" ? 522 - step.left * index : 758 + step.right * index; };
    let under = 0;
    wires.sort((a, b) => a.py - b.py || a.rowY - b.rowY);
    for (const wire of wires) {
      const edge = wire.card.side === "left" ? VIEW.leftX + VIEW.cardWidth : VIEW.rightX;
      if (wire.padSide === wire.card.side) {
        const x = lane(wire.padSide);
        wire.path = route([[wire.px, wire.py], [x, wire.py], [x, wire.rowY], [edge, wire.rowY]]);
      } else {
        const out = lane(wire.padSide), back = lane(wire.card.side);
        const y = VIEW.boardY + boardHeight + 14 + under * 9;
        under += 1;
        wire.path = route([[wire.px, wire.py], [out, wire.py], [out, y], [back, y], [back, wire.rowY], [edge, wire.rowY]]);
      }
    }
    const height = round(Math.max(bottom, VIEW.boardY + boardHeight + 14 + under * 9) + 70);

    const out = [];
    const used = new Map();
    for (const wire of wires) if (!used.has(wire.terminal.pin)) used.set(wire.terminal.pin, SIGNAL[signalOf(wire.terminal)]);
    out.push(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${VIEW.width} ${height}" role="img" aria-labelledby="cv-title cv-desc" data-design="${xml(design.id)}">`);
    out.push(`<title id="cv-title">Circuit view of ${xml(design.name)} on NanoKit Integrated ESP32</title>`);
    out.push(`<desc id="cv-desc">Your own design, drawn in this browser: ${design.components.length} part${design.components.length === 1 ? "" : "s"}, ${wires.length} wire${wires.length === 1 ? "" : "s"}.</desc>`);
    out.push(`<style>${STYLE}</style>`);
    out.push(`<rect class="bg" width="${VIEW.width}" height="${height}" rx="18"/><rect class="frame" x="1" y="1" width="${VIEW.width - 2}" height="${height - 2}" rx="18"/>`);
    out.push('<g class="section" data-node="main">');
    out.push(`<text x="40" y="36" class="kicker">MY DESIGN · NANOKIT CIRCUIT VIEW</text><text x="40" y="70" class="title">${xml(clip(design.name, 30))}</text>`);
    const lead = design.summary || (design.parent ? `Your editable copy of ${design.parent.name}.` : "Your own design. Add parts, then connect their terminals to board Pins.");
    wrap(lead, 52).slice(0, 2).forEach((line, index) => out.push(`<text x="40" y="${96 + index * 19}" class="sub">${xml(line)}</text>`));
    const chips = [`${design.components.length} part${design.components.length === 1 ? "" : "s"}`, `${wires.length} wire${wires.length === 1 ? "" : "s"}`];
    let chipX = 40;
    for (const label of chips) { const width = 22 + label.length * 6.4; out.push(`<rect x="${round(chipX)}" y="136" width="${round(width)}" height="22" rx="11" class="chip"/><text x="${round(chipX + width / 2)}" y="151" class="chiptext" text-anchor="middle">${xml(label)}</text>`); chipX += width + 8; }
    if (result.blockers.length) { const label = `${result.blockers.length} to fix`; const width = 22 + label.length * 6.4; out.push(`<rect x="${round(chipX)}" y="136" width="${round(width)}" height="22" rx="11" class="chip bad"/><text x="${round(chipX + width / 2)}" y="151" class="chiptext" text-anchor="middle">${xml(label)}</text>`); }
    const inUse = used.size ? "Pads in use: " + [...used.keys()].sort((a, b) => a - b).map((pin) => "Pin " + pin).join(", ") : "No pad is in use yet.";
    wrap(inUse, 62).slice(0, 2).forEach((line, index) => out.push(`<text x="40" y="${180 + index * 16}" class="mute">${xml(line)}</text>`));
    out.push('<g class="board">');
    for (let pin = 1; pin <= 40; pin += 1) { const [x, y] = pad(pin); out.push(`<circle cx="${round(x)}" cy="${round(y)}" r="5.5" class="hole"/>`); }
    out.push(`<image href="${xml(image)}" x="${VIEW.boardX}" y="${VIEW.boardY}" width="${VIEW.boardWidth}" height="${round(boardHeight)}" preserveAspectRatio="none"/></g>`);
    out.push('<g class="pads">');
    for (let pin = 1; pin <= 40; pin += 1) {
      const [x, y] = pad(pin);
      const left = pin <= 20;
      const tx = round(left ? x - 18.8 : x + 18.8), anchor = left ? "end" : "start";
      if (used.has(pin)) {
        const color = used.get(pin);
        out.push(`<g class="pad on" data-pin="${pin}"><circle cx="${round(x)}" cy="${round(y)}" r="7.5" fill="none" stroke="${color}" stroke-width="2"/><circle cx="${round(x)}" cy="${round(y)}" r="7.5" fill="none" stroke="${color}" stroke-width="2" class="pulse"/><text x="${tx}" y="${round(y + 4)}" class="padno on" text-anchor="${anchor}" fill="${color}">${pin}</text></g>`);
      } else out.push(`<text x="${tx}" y="${round(y + 3.5)}" class="padno" text-anchor="${anchor}" data-pin="${pin}">${pin}</text>`);
    }
    out.push("</g>");
    out.push('<g class="wires">');
    wires.forEach((wire, order) => {
      const signal = signalOf(wire.terminal);
      const bad = blocked.has(`${wire.card.component.id}/${wire.index}`);
      const color = bad ? "#ef747d" : SIGNAL[signal];
      const entry = boardPin(board, wire.terminal.pin);
      const flow = signal === "gnd" || signal === "none" ? "" : `<path d="${wire.path}" class="flow ${signal === "in" ? "f-in" : signal === "bi" ? "f-bi" : "f-out"}" stroke="${color}"/>`;
      out.push(`<g class="wire ${bad ? "s-blocked" : "s-confirmed"}" data-pin="${wire.terminal.pin}"${entry && entry.gpio !== null && entry.gpio !== undefined && !wire.terminal.rail ? ` data-gpio="${entry.gpio}"` : ""} data-component="${xml(wire.card.component.id)}" data-label="${xml(wire.terminal.name)}" data-signal="${signal}" data-order="${order}"><path d="${wire.path}" class="halo" stroke="${color}"/><path d="${wire.path}" class="base" stroke="${color}"/>${flow}</g>`);
    });
    out.push("</g>");
    for (const card of cards) {
      const { component, x, y } = card;
      const color = KIND_COLORS[component.kind] || KIND_COLORS.other;
      const right = x + VIEW.cardWidth;
      out.push(`<g class="card s-confirmed" data-component="${xml(component.id)}" data-name="${xml(component.name)}" data-side="${card.side}">`);
      out.push(`<rect x="${x}" y="${y}" width="${VIEW.cardWidth}" height="${card.height}" rx="14" class="cardbox" stroke="${color}"/>`);
      out.push(`<path d="M${x + 14} ${y}h${VIEW.cardWidth - 28}a14 14 0 0 1 14 14v32h-${VIEW.cardWidth}v-32a14 14 0 0 1 14-14z" fill="${color}" opacity="0.13"/>`);
      out.push(`<circle cx="${x + 24}" cy="${y + 23}" r="8" fill="none" stroke="${color}" stroke-width="1.6"/><circle cx="${x + 24}" cy="${y + 23}" r="2.6" fill="${color}"/>`);
      out.push(`<text x="${x + 44}" y="${y + 21}" class="cardname">${xml(clip(component.name, 32))}</text>`);
      const kind = component.kind.charAt(0).toUpperCase() + component.kind.slice(1);
      out.push(`<text x="${x + 44}" y="${y + 38}" class="tiny">${xml(kind)} · your design${component.quantity > 1 ? ` · ${component.quantity} of them` : ""}</text>`);
      if (!component.terminals.length) out.push(`<text x="${x + 16}" y="${y + 63}" class="tiny">This part has nothing to wire.</text>`);
      component.terminals.forEach((terminal, index) => {
        const ty = y + VIEW.head + 17 + index * VIEW.row;
        const signal = signalOf(terminal);
        const bad = blocked.has(`${component.id}/${index}`);
        const tint = bad ? "#ef747d" : terminal.pin === null ? "#5b6b80" : SIGNAL[signal];
        const shifted = terminal.level === "5V" ? (terminal.level_shift === "divider" ? " · divider" : terminal.level_shift === "shifter" ? " · shifter" : terminal.level_shift ? " · shifted" : " ⚠ 5 V") : "";
        const entry = terminal.pin === null ? null : boardPin(board, terminal.pin);
        const tag = terminal.rail === "external" ? "own supply" : terminal.rail === "none" ? "-" : terminal.pin === null ? "not connected"
          : terminal.rail ? `Pin ${terminal.pin} · ${terminal.rail}` : entry && entry.gpio !== null && entry.gpio !== undefined ? `Pin ${terminal.pin} / GPIO${entry.gpio}` : `Pin ${terminal.pin}`;
        out.push(`<text x="${x + 16}" y="${ty}" class="pin">${xml(clip(terminal.name + shifted, 22))}</text><text x="${right - 14}" y="${ty}" class="tag" text-anchor="end" fill="${tint}">${xml(tag)}</text>`);
        if (!terminal.rail) out.push(`<rect x="${x + 168}" y="${ty - 11}" width="26" height="14" rx="4" fill="${tint}" opacity="0.16"/><text x="${x + 181}" y="${ty - 0.5}" class="word" text-anchor="middle" fill="${tint}">${SIGNAL_WORD[signal]}</text>`);
        if (index < component.terminals.length - 1) out.push(`<path d="M${x + 12} ${ty + 9}h${VIEW.cardWidth - 24}" class="rule"/>`);
        out.push(`<rect class="row" data-terminal="${index}" x="${x + 4}" y="${ty - 17}" width="${VIEW.cardWidth - 8}" height="${VIEW.row}" rx="6"/>`);
      });
      out.push("</g>");
    }
    out.push('<g class="hits">');
    for (let pin = 1; pin <= 40; pin += 1) { const [x, y] = pad(pin); out.push(`<circle cx="${round(x)}" cy="${round(y)}" r="12" class="hit" data-pin="${pin}"/>`); }
    out.push("</g></g>");
    out.push(`<text x="40" y="${round(height - 26)}" class="foot">Drawn in this browser from your design. It was not checked on hardware, and no firmware was built for it.</text>`);
    out.push("</svg>");
    return out.join("\n");
  }

  // ------------------------------------------------------------------------------------------------ export

  // C constant names for the signal Pins of a design: unique, and stable for the same design.
  function symbols(design) {
    const taken = new Set();
    const names = new Map();
    for (const component of design.components) component.terminals.forEach((terminal, index) => {
      if (terminal.rail || terminal.pin === null) return;
      let name = terminal.symbol || `${slug(component.id)}_${slug(terminal.name, "pin")}_PIN`.toUpperCase();
      for (let count = 2; taken.has(name); count += 1) name = `${name.replace(/_\d+$/, "")}_${count}`;
      taken.add(name);
      names.set(`${component.id}/${index}`, name);
    });
    return names;
  }

  function wiringRows(design, board) {
    const rows = [];
    for (const component of design.components) for (const terminal of component.terminals) {
      rows.push({ part: component.name, terminal: terminal.name, to: terminal.rail === "external" ? "its own supply" : terminal.rail === "none" ? "-" : terminal.pin === null ? "not connected" : pinName(board, terminal.pin),
        through: terminal.level_shift === "divider" ? "divider, 1 kOhm and 2 kOhm" : terminal.level_shift === "shifter" ? "level shifter" : "", quantity: component.quantity });
    }
    return rows;
  }

  const yamlText = (value) => JSON.stringify(String(value));
  const ascii = (value) => String(value).replace(/[^\x20-\x7e]/g, "?").replace(/["\\]/g, "'");

  // The files of a PlatformIO project for a design, laid out like every project of the repository.
  function project(design, board, parts, { release = "", date = new Date() } = {}) {
    const library = partsById(parts);
    const result = validate(design, board, parts);
    const names = symbols(design);
    const folder = slug(design.name, "my_nanokit_project");
    const rows = wiringRows(design, board);
    const gpioOf = (pin) => boardPin(board, pin).gpio;
    const signalTerminals = [];
    for (const component of design.components) component.terminals.forEach((terminal, index) => { if (names.has(`${component.id}/${index}`)) signalTerminals.push({ component, terminal, name: names.get(`${component.id}/${index}`) }); });
    const based = design.parent ? `Based on "${design.parent.name}" from the NanoKit-ESP32 repository (${design.parent.credit || CREDIT}).` : "";
    const origin = `Exported from NanoKit Circuit Studio${release ? ` (release ${release})` : ""} on ${date.toISOString().slice(0, 10)}.`;

    // nanokit.yaml: components wired to GPIOs; one bus entry per pair of I2C lines that parts share.
    const buses = new Map();
    for (const component of design.components) {
      const sda = component.terminals.find((terminal) => terminal.type === "i2c" && role(terminal) === "SDA" && terminal.pin !== null);
      const scl = component.terminals.find((terminal) => terminal.type === "i2c" && role(terminal) === "SCL" && terminal.pin !== null);
      if (!sda || !scl) continue;
      const key = `${sda.pin}/${scl.pin}`;
      if (!buses.has(key)) buses.set(key, { id: `i2c${buses.size}`, sda: sda.pin, scl: scl.pin, members: [] });
      buses.get(key).members.push(component.id);
    }
    const busOf = (component) => [...buses.values()].find((bus) => bus.members.includes(component.id)) || null;
    const constants = [];
    const yaml = [`# Starter project of the design "${ascii(design.name)}". ${origin}`,
      `# NanoKit Circuit Studio: ${CREDIT}`,
      ...(based ? [`# ${based}`] : []),
      "# Genius hardware manifest: `python tools/genius/generate.py` in a clone of ProAmineOfficial/NanoKit-ESP32 checks it against the",
      "# board registry and the constants in src/, and draws the circuit view. Everything here is `proposed`: nothing was tested on hardware.",
      "genius: 1", `name: ${yamlText(design.name)}`, "category: example", "status: bench-development", "board: nanokit-esp32",
      `summary: ${yamlText(design.summary || "Starter exported from NanoKit Circuit Studio: the pins of the design are named and every output is inactive.")}`,
      "", "firmware:", "  - id: main", "    path: .", "    code_roots: [src, include]", "    wifi: false", "",
      "docs:", "  readme: README.md", "  wiring: docs/Wiring.md", "  images: images", ""];
    if (buses.size) {
      yaml.push("buses:");
      for (const bus of buses.values()) {
        const sdaName = `${bus.id.toUpperCase()}_SDA_PIN`, sclName = `${bus.id.toUpperCase()}_SCL_PIN`;
        constants.push({ name: sdaName, pin: bus.sda, what: `SDA of ${bus.id}, shared by ${bus.members.length} part${bus.members.length === 1 ? "" : "s"}` }, { name: sclName, pin: bus.scl, what: `SCL of ${bus.id}` });
        yaml.push(`  - id: ${bus.id}`, "    type: i2c", "    status: proposed", "    pins:",
          `      - { role: SDA, gpio: ${gpioOf(bus.sda)}, symbol: ${sdaName}, note: "Open-drain data line: it needs a pull-up to 3.3 V" }`,
          `      - { role: SCL, gpio: ${gpioOf(bus.scl)}, symbol: ${sclName}, note: "Open-drain clock line: it needs a pull-up to 3.3 V" }`);
      }
      yaml.push("");
    }
    yaml.push("components:");
    for (const component of design.components) {
      const bus = busOf(component);
      const supply = supplyRail(component);
      yaml.push(`  - id: ${component.id}`, `    name: ${yamlText(component.name)}`, `    part: ${component.part || "none"}`);
      if (component.quantity > 1) yaml.push(`    quantity: ${component.quantity}`);
      if (component.also && component.also.length) yaml.push(`    also: [${component.also.join(", ")}]`);
      yaml.push(`    kind: ${component.kind}`, "    status: proposed", `    power: { rail: ${supply === "5V" || supply === "3V3" ? supply : supply === "external" ? "external" : "none"} }`);
      if (bus) { yaml.push(`    bus: ${bus.id}`); if (component.address) yaml.push(`    address: ${yamlText(component.address)}`); }
      yaml.push(`    note: ${yamlText(component.note || "Proposed: drawn in Circuit Studio and not tested on hardware.")}`);
      const lines = [];
      component.terminals.forEach((terminal, index) => {
        if (terminal.rail) { if (terminal.rail === "5V" || terminal.rail === "3V3" || terminal.rail === "GND") lines.push(`      - { pin: ${yamlText(terminal.name)}, rail: ${terminal.rail} }`); else if (terminal.rail === "external") lines.push(`      - { pin: ${yamlText(terminal.name)}, rail: external, note: "Fed from the part's own supply; join the grounds" }`); return; }
        if (terminal.pin === null) return;
        if (bus && terminal.type === "i2c" && (role(terminal) === "SDA" || role(terminal) === "SCL")) return;
        const name = names.get(`${component.id}/${index}`);
        constants.push({ name, pin: terminal.pin, what: `${terminal.name} of ${component.name} (${terminal.dir === "out" ? "the board drives it" : terminal.dir === "bidir" ? "both ways" : "the part drives it"}${terminal.level_shift === "divider" ? "; through a 1 kOhm / 2 kOhm divider" : terminal.level_shift === "shifter" ? "; through a level shifter" : ""})` });
        const level = terminal.level === "5V" ? `, level: 5V, level_shift: ${terminal.level_shift || "required"}` : "";
        lines.push(`      - { pin: ${yamlText(terminal.name)}, gpio: ${gpioOf(terminal.pin)}, dir: ${terminal.dir}${terminal.type !== "gpio" ? `, type: ${terminal.type}` : ""}, symbol: ${name}${level} }`);
      });
      if (lines.length) yaml.push("    pins:", ...lines);
      yaml.push("");
    }

    const width = Math.max(1, ...constants.map((constant) => constant.name.length));
    const cpp = [`// ${CREDIT}`, "// SPDX-License-Identifier: AGPL-3.0-only", "//",
      `// STARTER CODE for the design "${ascii(design.name)}". ${origin}`,
      ...(based ? [`// ${ascii(based)}`] : []),
      "// It names the Pins of the design and reports once per second that it is running. That is all it does:",
      "// every signal Pin stays an input, so nothing is switched, driven or moved until you write that code.",
      "// It was generated, not tested: no board ran this file.", "", "#include <Arduino.h>", ""];
    for (const constant of constants) {
      cpp.push(`constexpr uint8_t ${constant.name} = ${gpioOf(constant.pin)};${" ".repeat(width - constant.name.length + (gpioOf(constant.pin) < 10 ? 2 : 1))}// NanoKit Pin ${constant.pin}, GPIO${gpioOf(constant.pin)}. ${ascii(constant.what)}.`);
    }
    cpp.push("", "void setup() {", "  Serial.begin(115200);", "  // Inactive by default: every Pin of the design is an input until your own code changes it.");
    for (const constant of constants) cpp.push(`  pinMode(${constant.name}, INPUT);`);
    cpp.push(`  Serial.println("NanoKit starter for '${ascii(design.name)}': ${constants.length} pins named, every output inactive.");`, "}", "", "void loop() {",
      '  Serial.println("Starter running. Write your code in src/main.cpp.");', "  delay(1000);", "}", "");

    const table = ["| Part | Terminal | Goes to | Through |", "|---|---|---|---|", ...rows.map((row) => `| ${row.part}${row.quantity > 1 ? ` (x${row.quantity})` : ""} | ${row.terminal} | ${row.to} | ${row.through || "-"} |`)];
    const bom = new Map();
    const count = (name, quantity, what) => { const entry = bom.get(name) || { quantity: 0, what }; entry.quantity += quantity; bom.set(name, entry); };
    count("NanoKit Integrated ESP32 board", 1, "The board of the design");
    for (const component of design.components) {
      const part = component.part ? library.get(component.part) : null;
      if (part && part.representation === "onboard") continue;
      count(part ? part.name : component.name, component.quantity, part ? part.what : "Not in the parts library");
      for (const extra of component.also || []) { const also = library.get(extra); if (also) count(also.name, component.quantity, also.what); }
      for (const terminal of component.terminals) {
        if (terminal.level_shift === "divider") { const divider = library.get("voltage-divider-1k-2k"); count(divider ? divider.name : "Voltage divider, 1 kOhm and 2 kOhm", component.quantity, divider ? divider.what : "Two resistors"); }
        if (terminal.level_shift === "shifter") { const shifter = library.get("level-shifter-4ch"); count(shifter ? shifter.name : "Level shifter", 1, shifter ? shifter.what : "Level shifter module"); }
      }
    }
    const bomTable = ["| Quantity | Part | What it is |", "|---|---|---|", ...[...bom].map(([name, entry]) => `| ${entry.quantity} | ${name} | ${entry.what} |`)];
    const findings = (list) => (list.length ? list.map((item) => `- ${item.message}`) : ["- None."]);
    const title = `# ${design.name}`;
    const credit = `**Starter exported from NanoKit Circuit Studio · NanoKit Circuit Studio is ${CREDIT.replace("Pro_Amine LLC (https://proamine.tech/)", "[Pro_Amine LLC](https://proamine.tech/)")}**`;
    const readme = [title, "", credit, "", design.summary || "A starter project for the NanoKit Integrated ESP32 board, exported from a design drawn in NanoKit Circuit Studio.", "",
      ...(based ? [based, ""] : []),
      "## What this folder is", "",
      "A PlatformIO project with the wiring of your design written down and a starter program that names every Pin. The starter is marked as such in `src/main.cpp`: it leaves every signal Pin as an input, so no relay, motor or lamp is switched until you write that code. Nothing in this folder was built or tested on a board.", "",
      "## Wiring", "", ...table, "", "## Parts", "", ...bomTable, "",
      "## Checks made when this folder was exported", "", `${result.blockers.length} to fix, ${result.warnings.length} to read.`, "", "To fix before powering anything:", "", ...findings(result.blockers), "", "To read:", "", ...findings(result.warnings), "", DISCLAIMER, "",
      "## Build and upload", "", "```text", "pio run", "pio run -t upload", "pio device monitor", "```", "",
      "`platform = espressif32 @ 8.0.0` is the version the NanoKit-ESP32 repository builds with.", "",
      "## Use it with Circuit Studio and the repository", "",
      "Copy this folder into `examples_on_platformio_and_circuit_studio/` of a clone of [ProAmineOfficial/NanoKit-ESP32](https://github.com/ProAmineOfficial/NanoKit-ESP32) and run `python tools/genius/generate.py`. The generator checks `nanokit.yaml` against the board registry and the constants in `src/main.cpp`, then draws the circuit view and fills the two tables below. The editable design itself is `design.nanokit.json`: open it again with Open in Circuit Studio.", "",
      "No `web_control/` folder is included: this design has no web interface. A project that serves one follows the Web Control standard of the repository.", "",
      "<!-- GENIUS:PIN_MAP:START -->", "<!-- GENIUS:PIN_MAP:END -->", "",
      "## Licence and attribution", "",
      "The design is yours. The generated files in this folder (the starter program, the manifest and these documents) come from NanoKit Circuit Studio, which is published under the GNU AGPL-3.0 with the additional terms in the repository's `NOTICE`: keep the notices in the files, say that your work is based on NanoKit Circuit Studio when you publish it, and publish your changes under the same licence."
        + (design.parent ? ` This design started as a copy of "${design.parent.name}": keep the credit of that project (${design.parent.credit || CREDIT}) with it.` : ""), ""];
    const wiring = [`# Wiring of ${design.name}`, "", credit, "", "Wire with the board unplugged. Connect ground first, then the supply, then the signals.", "", ...table, "", "<!-- GENIUS:CONNECTION_TABLE:START -->", "<!-- GENIUS:CONNECTION_TABLE:END -->", "", DISCLAIMER, ""];
    const note = (what) => `# ${what}\n\n${credit}\n\n`;
    const files = [
      { path: "nanokit.yaml", text: yaml.join("\n") },
      { path: "platformio.ini", text: `; NanoKit Circuit Studio starter. ${CREDIT}\n; NanoKit Integrated ESP32 PlatformIO baseline\n[env:nanokit_esp32]\nplatform = espressif32 @ 8.0.0\nboard = esp32dev\nframework = arduino\nmonitor_speed = 115200\nupload_speed = 921600\n\n; Add project-specific libraries and build flags here.\n` },
      { path: "src/main.cpp", text: cpp.join("\n") },
      { path: "include/README.md", text: note("include") + "Header files of this project go here. The starter needs none.\n" },
      { path: "lib/README.md", text: note("lib") + "Private libraries of this project go here, one folder each. The starter needs none.\n" },
      { path: "test/README.md", text: note("test") + "Tests go here. Nothing was tested yet: the starter was generated, not run.\n" },
      { path: "docs/Wiring.md", text: wiring.join("\n") },
      { path: "README.md", text: readme.join("\n") },
      { path: ".gitignore", text: ".pio\n.vscode/.browse.c_cpp.db*\n.vscode/c_cpp_properties.json\n.vscode/launch.json\n.vscode/ipch\n" },
      { path: "design.nanokit.json", text: serialise(design) },
      ...design.sources.map((source) => ({ path: `my_files/${source.path}`, text: source.text })),
    ];
    return { folder, files, verdict: result };
  }

  // A ZIP archive without compression: small text files, no library, and the result is the same on every machine.
  const CRC = (() => { const table = new Uint32Array(256); for (let n = 0; n < 256; n += 1) { let c = n; for (let k = 0; k < 8; k += 1) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; table[n] = c >>> 0; } return table; })();
  function crc32(bytes) { let crc = 0xffffffff; for (let index = 0; index < bytes.length; index += 1) crc = CRC[(crc ^ bytes[index]) & 0xff] ^ (crc >>> 8); return (crc ^ 0xffffffff) >>> 0; }
  function utf8(value) {
    if (typeof TextEncoder !== "undefined") return new TextEncoder().encode(value);
    return Uint8Array.from(Buffer.from(value, "utf8"));
  }
  function zip(files, { folder = "", date = new Date() } = {}) {
    const stamp = { time: (date.getHours() << 11) | (date.getMinutes() << 5) | (date.getSeconds() >> 1), day: ((date.getFullYear() - 1980) << 9) | ((date.getMonth() + 1) << 5) | date.getDate() };
    const chunks = [], central = [];
    let offset = 0;
    const header = (signature, size) => { const view = new DataView(new ArrayBuffer(size)); view.setUint32(0, signature, true); return view; };
    for (const file of files) {
      const name = utf8((folder ? folder + "/" : "") + file.path);
      const data = typeof file.text === "string" ? utf8(file.text) : file.bytes;
      const crc = crc32(data);
      const local = header(0x04034b50, 30);
      local.setUint16(4, 20, true); local.setUint16(6, 0x0800, true); local.setUint16(8, 0, true); local.setUint16(10, stamp.time, true); local.setUint16(12, stamp.day, true);
      local.setUint32(14, crc, true); local.setUint32(18, data.length, true); local.setUint32(22, data.length, true); local.setUint16(26, name.length, true); local.setUint16(28, 0, true);
      const entry = header(0x02014b50, 46);
      entry.setUint16(4, 20, true); entry.setUint16(6, 20, true); entry.setUint16(8, 0x0800, true); entry.setUint16(10, 0, true); entry.setUint16(12, stamp.time, true); entry.setUint16(14, stamp.day, true);
      entry.setUint32(16, crc, true); entry.setUint32(20, data.length, true); entry.setUint32(24, data.length, true); entry.setUint16(28, name.length, true); entry.setUint32(42, offset, true);
      chunks.push(new Uint8Array(local.buffer), name, data);
      central.push(new Uint8Array(entry.buffer), name);
      offset += 30 + name.length + data.length;
    }
    const size = central.reduce((sum, chunk) => sum + chunk.length, 0);
    const end = header(0x06054b50, 22);
    end.setUint16(8, files.length, true); end.setUint16(10, files.length, true); end.setUint32(12, size, true); end.setUint32(16, offset, true);
    const all = [...chunks, ...central, new Uint8Array(end.buffer)];
    const out = new Uint8Array(all.reduce((sum, chunk) => sum + chunk.length, 0));
    let at = 0;
    for (const chunk of all) { out.set(chunk, at); at += chunk.length; }
    return out;
  }

  return { FORMAT, SCHEMA, MAX_FILE_BYTES, LIMITS, DISCLAIMER, DesignError, blank, sanitise, parse, serialise, fromOfficial, addPart, wiringKey, changedFromParent,
    validate, pinOptions, refusal, render, project, zip, wiringRows, symbols, pinName, signalOf, uid, slug, clone };
});
