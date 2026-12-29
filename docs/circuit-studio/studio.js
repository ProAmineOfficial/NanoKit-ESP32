// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// NanoKit Circuit Studio.
// Shows the generated circuit view of a project (images/circuit-view.svg) and makes it interactive:
// select a wire, a part or a pad, or step through the wiring one wire at a time.
// The picture itself is produced by tools/genius/circuit_view.py; this page only reads the data-*
// attributes that the generator writes on every wire, card and pad. It draws nothing of its own.
// The Code panel, Guided Debug and Live Trace (code-debug.js) use the small interface at the end of this
// file: they ask for a set of wires and parts to be shown, and they are told what the visitor selected.

(() => {
  "use strict";

  const REPOSITORY = "https://github.com/ProAmineOfficial/NanoKit-ESP32";
  const RAW_FILES = "https://raw.githubusercontent.com/ProAmineOfficial/NanoKit-ESP32/main/";
  const DEFAULT_PROJECT = "applications_on_platformio_and_circuit_studio/smart_home_touch_control";
  const AREAS = [
    ["examples_on_platformio_and_circuit_studio", "Examples on PlatformIO & Circuit Studio"],
    ["applications_on_platformio_and_circuit_studio", "Applications on PlatformIO & Circuit Studio"],
    ["open_source_projects_on_platformio_and_circuit_studio", "Open Source Projects on PlatformIO & Circuit Studio"],
    ["graduation_projects_for_universities_and_institutes", "Graduation Projects for Universities and Institutes"],
  ];
  // Directory names used until 2026-12-29. A link that still carries one of them keeps working:
  // the address is rewritten to the current name (docs/roadmap/directory-migration.md).
  const FORMER_AREAS = {
    ["examples_on_" + "platformio"]: AREAS[0][0],
    ["applications_on_" + "platformio"]: AREAS[1][0],
    ["open_source_" + "projects"]: AREAS[2][0],
    ["graduation_" + "projects"]: AREAS[3][0],
  };
  const SIGNALS = {
    out: "signal from the board",
    in: "signal to the board",
    bi: "signal in both directions",
    gnd: "ground",
    v5: "5 V supply",
    v33: "3.3 V supply",
    none: "connection",
  };
  const STATUS_NOTES = {
    proposed: "Proposed: this connection has not been tested on the bench yet.",
    blocked: "Blocked: do not wire this until the open question in the project is answered.",
  };
  const POWER_LABELS = {
    usb_computer: "USB from a computer",
    usb_charger: "USB from a charger",
    output_5v: "5 V output",
    input_5v: "5 V input",
    output_3v3: "3.3 V output",
    source_switching: "Switching between sources",
    battery: "Battery",
    cooling: "Cooling",
  };
  const ZOOM_LEVELS = [1, 1.5, 2, 3];
  const PLAY_INTERVAL_MS = 2200;

  // Styles that live inside the shadow root next to the picture, so they cannot leak into the page
  // and the page styles cannot leak into the picture.
  const VIEW_STYLE = `
    :host { display: block; }
    svg { display: block; width: 100%; height: auto; }
    .wire, .hit, .card[data-component] { cursor: pointer; }
    .wire, .card { transition: opacity .18s ease; }
    svg.focus .wire { opacity: .1; }
    svg.focus .wire.on { opacity: 1; }
    svg.focus .wire.on .base { stroke-width: 4.4; opacity: 1; }
    svg.focus .wire.on .halo { animation: none; opacity: .32; }
    svg.focus .card { opacity: .38; }
    svg.focus .card.on { opacity: 1; }
    .hit:hover { fill-opacity: .2; }
    .hit.on { stroke: #fff; stroke-width: 2.2; }
    svg.paused * { animation-play-state: paused !important; }
    @media (prefers-reduced-motion: reduce) { .wire, .card { transition: none; } }
  `;

  const $ = (id) => document.getElementById(id);
  const ui = {
    list: $("cs-project-list"), select: $("cs-project-select"), search: $("cs-search"),
    stage: $("cs-stage"), host: $("cs-host"), message: $("cs-message"), folder: $("cs-folder"),
    zoomOut: $("cs-zoom-out"), zoomFit: $("cs-zoom-fit"), zoomIn: $("cs-zoom-in"),
    motion: $("cs-motion"), clear: $("cs-clear"),
    count: $("cs-count"), sentence: $("cs-sentence"), prev: $("cs-prev"), next: $("cs-next"), play: $("cs-play"),
    steps: $("cs-steps"), detail: $("cs-detail"), header: $("cs-header"), power: $("cs-power"),
  };

  const state = {
    data: null,          // studio-data.json
    project: null,       // entry of data.projects
    svg: null,           // the picture inside the shadow root
    wires: [],           // one record per wire, in wiring order
    sections: 1,         // boards in the picture (a project can have several firmware targets)
    selection: null,     // {kind: "wire", index} | {kind: "pin", pin} | {kind: "part", id, section}
                         // | {kind: "set", wires: [index], parts: [{id, section}], title, origin} from the Code panel
    hover: null,         // wire record under the pointer
    step: -1,            // last wire shown by the stepper
    zoom: 0,             // index into ZOOM_LEVELS
    paused: window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    timer: 0,
    request: 0,          // guards against a slow download finishing after a newer one
  };

  const shadow = ui.host.attachShadow({ mode: "open" });
  shadow.appendChild(Object.assign(document.createElement("style"), { textContent: VIEW_STYLE }));

  function node(tag, properties = {}, ...children) {
    const element = document.createElement(tag);
    for (const [key, value] of Object.entries(properties)) {
      if (key === "class") element.className = value;
      else if (key === "text") element.textContent = value;
      else if (key.startsWith("data-") || key.startsWith("aria-") || key === "href" || key === "title" || key === "type") element.setAttribute(key, value);
      else element[key] = value;
    }
    element.append(...children);
    return element;
  }

  // ------------------------------------------------------------------ board pins

  const pinRecord = (number) => state.data.board.pins.find((pin) => pin.pin === number) || { pin: number, functions: [], notes: [] };

  function shortPinLabel(pin) {
    if (pin.gpio !== null && pin.gpio !== undefined) return `GPIO${pin.gpio}`;
    if (pin.rail === "GND") return "GND";
    if (pin.rail === "5V") return "5 V";
    if (pin.rail === "3V3") return "3.3 V";
    return pin.label || "";
  }

  function pinName(number) {
    const pin = pinRecord(number);
    if (pin.gpio !== null && pin.gpio !== undefined) return `Pin ${number} / GPIO${pin.gpio}`;
    const label = shortPinLabel(pin);
    return label ? `Pin ${number} (${label})` : `Pin ${number}`;
  }

  // ------------------------------------------------------------------ project list

  function projectArea(project) {
    return AREAS.find(([folder]) => project.path.startsWith(folder + "/")) || ["", "Other projects"];
  }

  function statusNote(project) {
    return project.status && project.status !== "complete" ? String(project.status).replace(/[-_]/g, " ") : "";
  }

  function renderProjectList() {
    const query = ui.search.value.trim().toLowerCase();
    ui.list.replaceChildren();
    let shown = 0;
    for (const [folder, title] of AREAS) {
      const matches = state.data.projects.filter((project) => projectArea(project)[0] === folder
        && (!query || (project.name + " " + project.summary).toLowerCase().includes(query)));
      if (!matches.length) continue;
      ui.list.append(node("h2", { text: title }));
      for (const project of matches) {
        const link = node("a", { href: "#" + project.path, text: project.name });
        const note = statusNote(project);
        if (note) link.append(node("small", { text: note }));
        if (state.project && project.path === state.project.path) link.setAttribute("aria-current", "page");
        ui.list.append(link);
        shown += 1;
      }
    }
    if (!shown) ui.list.append(node("p", { class: "cs-empty", text: "No project matches. Try a part name such as “servo” or “touch”." }));
  }

  function renderProjectSelect() {
    ui.select.replaceChildren();
    for (const [folder, title] of AREAS) {
      const matches = state.data.projects.filter((project) => projectArea(project)[0] === folder);
      if (!matches.length) continue;
      const group = node("optgroup", { label: title });
      for (const project of matches) group.append(node("option", { value: project.path, text: project.name }));
      ui.select.append(group);
    }
  }

  // ------------------------------------------------------------------ loading a picture

  async function downloadView(path) {
    const sources = [
      `views/${path}/circuit-view.svg`,                 // published site: copied next to this page at deploy time
      `../../${path}/images/circuit-view.svg`,          // local preview served from the repository root
      `${RAW_FILES}${path}/images/circuit-view.svg`,    // anywhere else: the file on the main branch
    ];
    for (const source of sources) {
      try {
        const response = await fetch(source, { cache: "no-cache" });
        if (!response.ok) continue;
        const text = await response.text();
        if (text.includes("<svg")) return text;
      } catch (error) {
        // try the next source
      }
    }
    throw new Error("circuit view not found");
  }

  function parseView(text) {
    const parsed = new DOMParser().parseFromString(text, "image/svg+xml");
    const svg = parsed.documentElement;
    if (!svg || svg.nodeName.toLowerCase() !== "svg" || parsed.querySelector("parsererror")) throw new Error("not an SVG picture");
    // The picture comes from this repository, but it is still treated as data: nothing in it may run.
    svg.querySelectorAll("script, foreignObject, iframe, object, embed").forEach((element) => element.remove());
    for (const element of svg.querySelectorAll("*")) {
      for (const attribute of [...element.attributes]) {
        if (/^on/i.test(attribute.name) || /^\s*javascript:/i.test(attribute.value)) element.removeAttribute(attribute.name);
      }
    }
    svg.removeAttribute("width");
    svg.removeAttribute("height");
    return document.importNode(svg, true);
  }

  function readWires(svg) {
    const sections = [...svg.querySelectorAll(".section")];
    state.sections = Math.max(1, sections.length);
    const wires = [...svg.querySelectorAll(".wire")].map((element) => {
      const section = element.closest(".section");
      const card = [...(section || svg).querySelectorAll(".card")].find((candidate) => candidate.dataset.component === element.dataset.component) || null;
      const status = (element.getAttribute("class") || "").match(/\bs-([a-z]+)/);
      const base = element.querySelector(".base");
      return {
        element, card,
        section: Math.max(0, sections.indexOf(section)),
        board: (section && section.dataset.node) || "",
        order: Number(element.dataset.order) || 0,
        pin: Number(element.dataset.pin),
        gpio: element.dataset.gpio === undefined ? null : Number(element.dataset.gpio),
        label: element.dataset.label || "pin",
        partId: element.dataset.component || "",
        part: (card && card.dataset.name) || element.dataset.component || "part",
        signal: element.dataset.signal || "none",
        status: status ? status[1] : "confirmed",
        color: (base && base.getAttribute("stroke")) || "#9eafba",
      };
    });
    wires.sort((a, b) => a.section - b.section || a.order - b.order);
    return wires;
  }

  async function openProject(path) {
    const project = state.data.projects.find((candidate) => candidate.path === path) || state.data.projects[0];
    if (!project) return;
    const request = ++state.request;
    stopPlaying();
    state.project = project;
    state.selection = null;
    state.hover = null;
    state.step = -1;
    ui.select.value = project.path;
    ui.folder.href = `${REPOSITORY}/tree/main/${project.path}`;
    document.title = `${project.name} · NanoKit Circuit Studio`;
    renderProjectList();
    ui.message.textContent = `Loading ${project.name}.`;
    try {
      const svg = parseView(await downloadView(project.path));
      if (request !== state.request) return;
      if (state.svg) state.svg.remove();
      state.svg = svg;
      state.wires = readWires(svg);
      svg.classList.toggle("paused", state.paused);
      shadow.appendChild(svg);
      ui.message.textContent = "";
    } catch (error) {
      if (request !== state.request) return;
      if (state.svg) state.svg.remove();
      state.svg = null;
      state.wires = [];
      ui.message.replaceChildren(
        `The picture for ${project.name} did not load. Check the connection and reload the page, or read the wiring in the project folder: `,
        node("a", { href: `${REPOSITORY}/tree/main/${project.path}`, text: "open it on GitHub" }), ".");
    }
    renderSteps();
    renderHeader();
    render();
    // The board tools (board-tools.js) follow the open project through this event.
    document.dispatchEvent(new CustomEvent("cs:project", { detail: window.circuitStudio.current() }));
  }

  // ------------------------------------------------------------------ selection

  function focusedWires() {
    if (state.hover) return [state.hover];
    const selection = state.selection;
    if (!selection) return [];
    if (selection.kind === "wire") return [state.wires[selection.index]].filter(Boolean);
    if (selection.kind === "pin") return state.wires.filter((wire) => wire.pin === selection.pin);
    if (selection.kind === "set") return selection.wires.map((index) => state.wires[index]).filter(Boolean);
    return state.wires.filter((wire) => wire.partId === selection.id && wire.section === selection.section);
  }

  function select(selection) {
    state.selection = selection;
    if (selection && selection.kind === "wire") state.step = selection.index;
    render();
    if (selection && selection.kind === "wire") {
      const wire = state.wires[selection.index];
      if (wire && ZOOM_LEVELS[state.zoom] > 1 && wire.element.scrollIntoView) wire.element.scrollIntoView({ block: "nearest", inline: "nearest" });
      const current = ui.steps.querySelector('[aria-current="step"]');
      if (current) current.scrollIntoView({ block: "nearest" });
    }
    document.dispatchEvent(new CustomEvent("cs:select", { detail: describeSelection() }));
  }

  // The selection in the words of the manifest (component id, pin name, GPIO, firmware node), for the Code panel.
  const plain = (wire) => ({ part: wire.partId, partName: wire.part, label: wire.label, pin: wire.pin, gpio: wire.gpio, board: wire.board, status: wire.status });
  function describeSelection() {
    const selection = state.selection;
    if (!selection) return null;
    const sections = state.svg ? [...state.svg.querySelectorAll(".section")] : [];
    const board = (index) => (sections[index] && sections[index].dataset.node) || "";
    return {
      kind: selection.kind,
      origin: selection.origin || "circuit",
      wires: focusedWires().map(plain),
      part: selection.kind === "part" ? { id: selection.id, board: board(selection.section) } : null,
      pin: selection.kind === "pin" ? selection.pin : null,
    };
  }

  function wireSentence(wire) {
    const where = state.sections > 1 && wire.board ? `On the ${wire.board} board, connect ` : "Connect ";
    return `${where}${pinName(wire.pin)} to ${wire.label} on ${wire.part}.`;
  }

  function render() {
    const svg = state.svg;
    const focused = focusedWires();
    const selection = state.selection;
    if (svg) {
      svg.classList.toggle("focus", Boolean(state.hover || selection));
      svg.querySelectorAll(".wire.on, .card.on, .hit.on").forEach((element) => element.classList.remove("on"));
      for (const wire of focused) {
        wire.element.classList.add("on");
        if (wire.card) wire.card.classList.add("on");
      }
      if (selection && selection.kind === "part" && !state.hover) {
        const section = svg.querySelectorAll(".section")[selection.section] || svg;
        section.querySelectorAll(".card").forEach((card) => card.classList.toggle("on", card.dataset.component === selection.id));
      }
      if (selection && selection.kind === "set" && !state.hover) {
        for (const part of selection.parts) {
          const section = svg.querySelectorAll(".section")[part.section] || svg;
          section.querySelectorAll(".card").forEach((card) => { if (card.dataset.component === part.id) card.classList.add("on"); });
        }
      }
      const pins = new Set(selection && selection.kind === "pin" ? [selection.pin] : focused.map((wire) => wire.pin));
      svg.querySelectorAll(".hit").forEach((hit) => hit.classList.toggle("on", pins.has(Number(hit.dataset.pin))));
    }

    // stepper
    const total = state.wires.length;
    const stepping = selection && selection.kind === "wire";
    if (!svg) ui.count.textContent = "No picture to step through.";
    else if (!total) ui.count.textContent = "This project uses only parts that are built into the board, so there is nothing to wire.";
    else if (stepping) ui.count.textContent = `Wire ${selection.index + 1} of ${total}`;
    else if (total === 1) ui.count.textContent = "One wire. Select it in the picture or below.";
    else ui.count.textContent = `${total} wires. Start with the first one, or select any wire in the picture.`;
    const shown = state.hover || (stepping ? state.wires[selection.index] : null);
    ui.sentence.textContent = shown ? wireSentence(shown) + (STATUS_NOTES[shown.status] ? " " + STATUS_NOTES[shown.status] : "") : "";
    ui.prev.disabled = !total || state.step <= 0;
    ui.next.disabled = !total || state.step >= total - 1;
    ui.next.textContent = state.step < 0 ? "First wire" : "Next wire";
    ui.play.disabled = !total;
    ui.clear.disabled = !selection;
    ui.steps.querySelectorAll("button").forEach((button, index) => {
      if (stepping && index === selection.index) button.setAttribute("aria-current", "step");
      else button.removeAttribute("aria-current");
    });

    // 40-pin header
    const chosenPin = selection && selection.kind === "pin" ? selection.pin : stepping ? state.wires[selection.index].pin : null;
    ui.header.querySelectorAll("button").forEach((button) => button.setAttribute("aria-pressed", String(Number(button.dataset.pin) === chosenPin)));

    renderDetail(chosenPin);
    ui.motion.setAttribute("aria-pressed", String(state.paused));
    ui.motion.textContent = state.paused ? "Resume motion" : "Pause motion";
    ui.zoomOut.disabled = state.zoom === 0;
    ui.zoomIn.disabled = state.zoom === ZOOM_LEVELS.length - 1;
    ui.host.style.width = ZOOM_LEVELS[state.zoom] * 100 + "%";
  }

  function wireLine(wire) {
    const board = state.sections > 1 && wire.board ? `, ${wire.board} board` : "";
    const item = node("li", { text: `${wire.label} on ${wire.part}: ${SIGNALS[wire.signal] || SIGNALS.none}${board}.` });
    if (STATUS_NOTES[wire.status]) item.append(" ", node("span", { class: "cs-caution", text: STATUS_NOTES[wire.status] }));
    return item;
  }

  function renderDetail(chosenPin) {
    const selection = state.selection;
    ui.detail.replaceChildren();
    if (!state.svg || !selection) {
      ui.detail.append(node("p", { class: "cs-quiet", text: "Select a wire, a part, or a pad on the board to see what it is and what it is connected to." }));
      return;
    }
    if (selection.kind === "set") {
      const wires = focusedWires();
      ui.detail.append(node("h3", { text: selection.title || "Shown from the code" }));
      if (!wires.length) {
        ui.detail.append(node("p", { class: "cs-quiet", text: "This place in the code has no wire of its own in the picture." }));
      } else {
        const list = node("ul");
        for (const wire of wires) list.append(node("li", { text: `${wire.label} on ${wire.part}: ${pinName(wire.pin)}, ${SIGNALS[wire.signal] || SIGNALS.none}.` }));
        ui.detail.append(list);
      }
      document.dispatchEvent(new CustomEvent("cs:detail", { detail: describeSelection() }));
      return;
    }
    if (selection.kind === "part") {
      const wires = focusedWires();
      const title = wires.length ? wires[0].part : selection.id;
      ui.detail.append(node("h3", { text: title }));
      if (!wires.length) {
        ui.detail.append(node("p", { class: "cs-quiet", text: "This part has no wire to the board in the picture." }));
        return;
      }
      ui.detail.append(node("p", { class: "cs-quiet", text: `${wires.length} ${wires.length === 1 ? "wire" : "wires"} to the board:` }));
      const list = node("ul");
      for (const wire of wires) list.append(node("li", { text: `${wire.label} to ${pinName(wire.pin)}, ${SIGNALS[wire.signal] || SIGNALS.none}.` }));
      ui.detail.append(list);
      document.dispatchEvent(new CustomEvent("cs:detail", { detail: describeSelection() }));
      return;
    }
    const pin = pinRecord(chosenPin);
    ui.detail.append(node("h3", { text: pinName(chosenPin) }));
    const facts = [];
    if (pin.label) facts.push(`Board label ${pin.label}`);
    if (pin.vr) facts.push(`VR address ${pin.vr}`);
    if (facts.length) ui.detail.append(node("p", { class: "cs-quiet", text: facts.join(", ") + "." }));
    if (pin.functions && pin.functions.length) {
      const functions = node("div", { class: "cs-functions" });
      for (const name of pin.functions) functions.append(node("span", { text: name }));
      ui.detail.append(functions);
    }
    for (const note of pin.notes || []) ui.detail.append(node("p", { class: "cs-caution", text: note }));
    const uses = state.wires.filter((wire) => wire.pin === chosenPin);
    if (uses.length) {
      ui.detail.append(node("p", { class: "cs-quiet", text: "In this project it goes to:" }));
      const list = node("ul");
      for (const wire of uses) list.append(wireLine(wire));
      ui.detail.append(list);
    } else {
      ui.detail.append(node("p", { class: "cs-quiet", text: "This project leaves the Pin free." }));
    }
    // The panel shows this Pin, which under the pointer can be another one than the selected: describe what is shown.
    document.dispatchEvent(new CustomEvent("cs:detail", { detail: { kind: "pin", origin: "circuit", wires: uses.map(plain), part: null, pin: chosenPin } }));
  }

  function renderSteps() {
    ui.steps.replaceChildren();
    let board = null;
    state.wires.forEach((wire, index) => {
      if (state.sections > 1 && wire.board !== board) {
        board = wire.board;
        ui.steps.append(node("li", { class: "cs-group-title", text: `${board} board` }));
      }
      const button = node("button", { type: "button" },
        node("i"),
        node("span", {}, node("b", { text: pinName(wire.pin) }), " ", node("em", { text: `to ${wire.label}` })));
      button.style.setProperty("--cs-wire", wire.color);
      button.addEventListener("click", () => { stopPlaying(); select({ kind: "wire", index }); });
      const item = node("li", {}, button);
      ui.steps.append(item);
    });
    // group titles are list items too, so they must not take a number
    ui.steps.querySelectorAll(".cs-group-title").forEach((title) => { title.style.counterIncrement = "none"; });
  }

  function renderHeader() {
    ui.header.replaceChildren();
    if (!state.data) return;
    const used = new Map();
    for (const wire of state.wires) if (!used.has(wire.pin)) used.set(wire.pin, wire.color);
    const pad = (number) => {
      const pin = pinRecord(number);
      const button = node("button", { type: "button", "data-pin": String(number), "aria-pressed": "false", text: String(number),
        title: `${pinName(number)}${pin.label ? ", " + pin.label : ""}` });
      if (used.has(number)) {
        button.classList.add("cs-used");
        button.style.setProperty("--cs-wire", used.get(number));
      }
      button.addEventListener("click", () => { stopPlaying(); select({ kind: "pin", pin: number }); });
      return button;
    };
    for (let row = 0; row < 20; row += 1) {
      const left = row + 1;
      const right = 40 - row;
      ui.header.append(
        node("span", { text: shortPinLabel(pinRecord(left)) }), pad(left),
        node("span", { class: "cs-gap" }),
        pad(right), node("span", { text: shortPinLabel(pinRecord(right)) }));
    }
  }

  function renderPower() {
    ui.power.replaceChildren();
    for (const [key, value] of Object.entries(state.data.board.power || {})) {
      ui.power.append(node("dt", { text: POWER_LABELS[key] || key.replace(/_/g, " ") }), node("dd", { text: String(value) }));
    }
  }

  // ------------------------------------------------------------------ stepping

  function goToStep(index) {
    if (!state.wires.length) return;
    select({ kind: "wire", index: Math.min(state.wires.length - 1, Math.max(0, index)) });
  }

  function stopPlaying() {
    if (!state.timer) return;
    window.clearInterval(state.timer);
    state.timer = 0;
    ui.play.setAttribute("aria-pressed", "false");
    ui.play.textContent = "Play";
  }

  function startPlaying() {
    if (!state.wires.length) return;
    goToStep(state.step >= state.wires.length - 1 ? 0 : state.step + 1);
    ui.play.setAttribute("aria-pressed", "true");
    ui.play.textContent = "Stop";
    state.timer = window.setInterval(() => {
      if (state.step >= state.wires.length - 1) stopPlaying();
      else goToStep(state.step + 1);
    }, PLAY_INTERVAL_MS);
  }

  // ------------------------------------------------------------------ events

  const wireAt = (target) => {
    const element = target instanceof Element ? target.closest(".wire") : null;
    return element ? state.wires.find((wire) => wire.element === element) || null : null;
  };

  shadow.addEventListener("pointerover", (event) => {
    const wire = wireAt(event.target);
    if (wire !== state.hover) { state.hover = wire; render(); }
  });
  ui.host.addEventListener("pointerleave", () => { if (state.hover) { state.hover = null; render(); } });

  shadow.addEventListener("click", (event) => {
    if (!(event.target instanceof Element)) return;
    stopPlaying();
    state.hover = null;
    const hit = event.target.closest(".hit");
    if (hit) return select({ kind: "pin", pin: Number(hit.dataset.pin) });
    const wire = wireAt(event.target);
    if (wire) return select({ kind: "wire", index: state.wires.indexOf(wire) });
    const card = event.target.closest(".card[data-component]");
    if (card && state.svg) {
      const sections = [...state.svg.querySelectorAll(".section")];
      return select({ kind: "part", id: card.dataset.component, section: Math.max(0, sections.indexOf(card.closest(".section"))) });
    }
    return select(null);
  });

  ui.prev.addEventListener("click", () => { stopPlaying(); goToStep(state.step - 1); });
  ui.next.addEventListener("click", () => { stopPlaying(); goToStep(state.step + 1); });
  ui.play.addEventListener("click", () => (state.timer ? stopPlaying() : startPlaying()));
  ui.clear.addEventListener("click", () => { stopPlaying(); select(null); });
  ui.motion.addEventListener("click", () => {
    state.paused = !state.paused;
    if (state.svg) state.svg.classList.toggle("paused", state.paused);
    render();
  });
  ui.zoomOut.addEventListener("click", () => { state.zoom = Math.max(0, state.zoom - 1); render(); });
  ui.zoomIn.addEventListener("click", () => { state.zoom = Math.min(ZOOM_LEVELS.length - 1, state.zoom + 1); render(); });
  ui.zoomFit.addEventListener("click", () => { state.zoom = 0; render(); });
  ui.search.addEventListener("input", renderProjectList);
  ui.select.addEventListener("change", () => { window.location.hash = ui.select.value; });

  document.addEventListener("keydown", (event) => {
    // Keys pressed in a field or in the Code panel belong there, also when the panel redrew the control meanwhile.
    if (event.target instanceof Element && (!event.target.isConnected || event.target.closest("input, select, textarea, .cd-root"))) return;
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "ArrowRight") { stopPlaying(); goToStep(state.step + 1); event.preventDefault(); }
    else if (event.key === "ArrowLeft") { stopPlaying(); goToStep(state.step - 1); event.preventDefault(); }
    else if (event.key === "Escape") { stopPlaying(); select(null); }
  });

  function projectFromAddress() {
    const wanted = decodeURIComponent(window.location.hash.replace(/^#\/?/, ""));
    const [area, ...rest] = wanted.split("/");
    if (!FORMER_AREAS[area]) return wanted;
    const current = [FORMER_AREAS[area], ...rest].join("/");
    window.history.replaceState(null, "", "#" + current);   // show the current address without a second load
    return current;
  }
  // What is open right now, for tools that load after the first project did.
  // Shows the wires and parts that a place in the code belongs to. `references` come from the source index:
  // {component, pin, gpio, target}. A reference with a GPIO selects every wire on that GPIO of that board (a bus
  // pin is shared by several parts); one with only a component selects the whole part.
  function highlight(references, title) {
    stopPlaying();
    state.hover = null;
    const sections = state.svg ? [...state.svg.querySelectorAll(".section")] : [];
    const wires = new Set();
    const parts = [];
    for (const reference of references || []) {
      const onBoard = (wire) => !reference.target || state.sections < 2 || !wire.board || wire.board === reference.target;
      state.wires.forEach((wire, index) => {
        if (!onBoard(wire)) return;
        const byGpio = reference.gpio !== null && reference.gpio !== undefined && wire.gpio === reference.gpio;
        const byName = wire.partId === reference.component && (!reference.pin || wire.label === reference.pin);
        if (byGpio || ((reference.gpio === null || reference.gpio === undefined) && byName)) wires.add(index);
      });
      const section = Math.max(0, sections.findIndex((element) => element.dataset.node === reference.target));
      if (reference.component && !parts.some((part) => part.id === reference.component && part.section === section)) parts.push({ id: reference.component, section });
    }
    select(parts.length || wires.size ? { kind: "set", wires: [...wires], parts, title: title || "", origin: "code" } : null);
  }

  window.circuitStudio = {
    current: () => (state.project ? { path: state.project.path, name: state.project.name, view: state.svg } : null),
    wires: () => state.wires.map((wire, index) => ({ index, part: wire.partId, partName: wire.part, label: wire.label, pin: wire.pin, gpio: wire.gpio, board: wire.board })),
    pinName,
    highlight,
    clear: () => { stopPlaying(); select(null); },
  };
  window.addEventListener("hashchange", () => { if (state.data) openProject(projectFromAddress()); });

  // ------------------------------------------------------------------ start

  fetch("studio-data.json", { cache: "no-cache" })
    .then((response) => (response.ok ? response.json() : Promise.reject(new Error("studio data missing"))))
    .then((data) => {
      state.data = data;
      renderProjectSelect();
      renderPower();
      const wanted = projectFromAddress();
      const first = data.projects.find((project) => project.path === wanted)
        || data.projects.find((project) => project.path === DEFAULT_PROJECT)
        || data.projects[0];
      if (first) openProject(first.path);
      else ui.message.textContent = "The repository has no project with a nanokit.yaml yet.";
    })
    .catch(() => {
      ui.message.textContent = "The project list did not load. Open this page from the published site, or serve the repository folder with a local web server (see docs/circuit-studio/README.md).";
      ui.count.textContent = "";
    });
})();
