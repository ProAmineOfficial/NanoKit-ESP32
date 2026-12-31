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
// The project list comes from catalog.js (projects are known by category id, not by directory name) and every
// file is read through release.js (all files of one deployment, or a clear message). A design the visitor made
// (editor.js) is drawn with the same data-* attributes, so everything here works on it unchanged.

(() => {
  "use strict";

  const REPOSITORY = "https://github.com/ProAmineOfficial/NanoKit-ESP32";
  const DEFAULT_PROJECT = "application/smart_home_touch_control";     // a stable id, not a directory
  const LOCAL_PREFIX = "my/";                                         // address of a design kept in this browser
  const release = window.nanokitRelease;
  const catalog = window.nanokitCatalog;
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
    data: null,          // studio-data.json after catalog.normalise(): categories, projects, board
    stale: null,         // set when the list shown is the one saved earlier, because a fresh one did not load
    local: [],           // the visitor's own designs: {path: "my/<id>", name, summary, status} (editor.js)
    provider: null,      // draws a local design: {view(path) -> SVG text}
    project: null,       // entry of data.projects, or of local
    svg: null,           // the picture inside the shadow root
    wires: [],           // one record per wire, in wiring order
    sections: 1,         // boards in the picture (a project can have several firmware targets)
    selection: null,     // {kind: "wire", index} | {kind: "pin", pin} | {kind: "part", id, section}
                         // | {kind: "set", wires: [index], parts: [{id, section}], title, origin} from the Code panel
    hover: null,         // wire record under the pointer
    peek: null,          // {id, section}: a part the preview is showing; its wires light up, the selection stays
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

  const isLocal = (path) => typeof path === "string" && path.startsWith(LOCAL_PREFIX);

  function statusNote(project) {
    return project.status && project.status !== "complete" ? String(project.status).replace(/[-_]/g, " ") : "";
  }

  function projectLink(project) {
    const link = node("a", { href: "#" + project.path, text: project.name });
    const note = statusNote(project);
    if (note) link.append(node("small", { text: note }));
    if (state.project && project.path === state.project.path) link.setAttribute("aria-current", "page");
    return link;
  }

  // The list has four different reasons to be short, and says which one it is: nothing matches the search, the
  // repository has no project, the list did not load, or the data is of a layout this page must not draw.
  function renderProjectList() {
    const query = ui.search.value.trim();
    const needle = query.toLowerCase();
    ui.list.replaceChildren();
    const mine = state.local.filter((project) => !needle || (project.name + " " + (project.summary || "")).toLowerCase().includes(needle));
    if (state.local.length) {
      // The visitor's own designs stay apart from the repository's projects and are not counted with them.
      ui.list.append(node("h2", { class: "cs-mine", text: `My projects (${state.local.length})` }));
      for (const project of mine) ui.list.append(projectLink(project));
      if (!mine.length) ui.list.append(node("p", { class: "cs-empty", text: "None of your own designs matches." }));
    }
    if (!state.data) return;
    const shown = catalog.groups(state.data, query);
    for (const group of shown) {
      const heading = node("h2", { text: group.title });
      if (group.unknown) heading.title = "This page does not know this category, so it lists the projects under the category's own name.";
      ui.list.append(heading);
      for (const project of group.projects) ui.list.append(projectLink(project));
    }
    const situation = catalog.listState(state.data, query);
    if (situation === "empty") {
      ui.list.append(node("p", { class: "cs-empty", text: "The repository lists no project with a nanokit.yaml yet." }));
    } else if (situation === "no-match") {
      const clear = node("button", { type: "button", class: "cs-linklike", text: `Show all ${state.data.projects.length} projects` });
      clear.addEventListener("click", () => { ui.search.value = ""; renderProjectList(); ui.search.focus(); });
      ui.list.append(node("p", { class: "cs-empty" }, `No project matches “${query}”. Try a part name such as “servo” or “touch”. `, clear));
    }
    if (state.stale) ui.list.append(node("p", { class: "cs-empty cs-stale", text: `This is the list saved on ${state.stale}. It may be out of date.` }));
  }

  function renderProjectSelect() {
    ui.select.replaceChildren();
    if (state.local.length) {
      const group = node("optgroup", { label: "My projects" });
      for (const project of state.local) group.append(node("option", { value: project.path, text: project.name }));
      ui.select.append(group);
    }
    if (!state.data) return;
    for (const entry of catalog.groups(state.data, "")) {
      const group = node("optgroup", { label: entry.title });
      for (const project of entry.projects) group.append(node("option", { value: project.path, text: project.name }));
      ui.select.append(group);
    }
    if (state.project) ui.select.value = state.project.path;
  }

  // ------------------------------------------------------------------ loading a picture

  // The picture belongs to the same release as this page. There is no fallback to the main branch of the
  // repository any more: that would silently show the wiring of another revision than the list and the code.
  async function downloadView(path) {
    if (isLocal(path)) {
      if (!state.provider) throw Object.assign(new Error("no editor"), { kind: "missing" });
      return state.provider.view(path);
    }
    try {
      const text = await release.getText(`views/${path}/circuit-view.svg`);        // published site, and a local copy built like it
      if (text.includes("<svg")) return text;
      throw Object.assign(new Error("not a picture"), { kind: "parse" });
    } catch (error) {
      if (release.published) throw error;
      const response = await fetch(`../../${path}/images/circuit-view.svg`, { cache: "no-cache" });   // repository served from its root
      if (!response.ok) throw Object.assign(new Error(`HTTP ${response.status}`), { kind: "missing" });
      return response.text();
    }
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

  const findProject = (path) => (isLocal(path) ? state.local.find((candidate) => candidate.path === path)
    : state.data && state.data.projects.find((candidate) => candidate.path === path)) || null;

  // Keyboard users reach every card: the cards of the picture become buttons (Enter or Space selects the part).
  function prepareView(svg) {
    svg.querySelectorAll(".card[data-component]").forEach((card) => {
      card.setAttribute("tabindex", "0");
      card.setAttribute("role", "button");
      card.setAttribute("aria-label", `${card.dataset.name || card.dataset.component}: select this part`);
    });
  }

  // `keep` redraws the project that is already open (a design after an edit): the selection and the step stay
  // where they were when they still exist, and nothing is announced as a newly opened project.
  async function openProject(path, { keep = false } = {}) {
    const project = findProject(path) || (keep ? null : (state.data && state.data.projects[0]) || state.local[0]);
    if (!project) return;
    const request = ++state.request;
    const same = keep && state.project && state.project.path === project.path;
    const kept = same ? { selection: state.selection, step: state.step } : null;
    stopPlaying();
    state.project = project;
    state.selection = null;
    state.hover = null;
    state.peek = null;
    state.step = -1;
    ui.select.value = project.path;
    const local = isLocal(project.path);
    ui.folder.hidden = local;
    if (!local) ui.folder.href = `${REPOSITORY}/tree/main/${project.path}`;
    document.title = `${project.name} · NanoKit Circuit Studio`;
    renderProjectList();
    if (!same) ui.message.textContent = `Loading ${project.name}.`;
    try {
      const svg = parseView(await downloadView(project.path));
      if (request !== state.request) return;
      if (state.svg) state.svg.remove();
      state.svg = svg;
      state.svgOf = project.path;
      state.wires = readWires(svg);
      prepareView(svg);
      svg.classList.toggle("paused", state.paused);
      shadow.appendChild(svg);
      ui.message.textContent = "";
    } catch (error) {
      if (request !== state.request) return;
      if (state.svg) state.svg.remove();
      state.svg = null;
      state.wires = [];
      const retry = node("button", { type: "button", class: "cs-linklike", text: "Try again" });
      retry.addEventListener("click", () => openProject(project.path));
      if (local) {
        ui.message.replaceChildren(`${project.name} could not be drawn. `, retry);
      } else {
        // A picture that is missing from a published release usually means a newer release replaced it.
        const outcome = error.kind === "missing" && release.published ? await release.recover() : "current";
        if (outcome === "reloading" || request !== state.request) return;
        ui.message.replaceChildren(`The picture for ${project.name} did not load. `, retry, " or read the wiring in the project folder: ",
          node("a", { href: `${REPOSITORY}/tree/main/${project.path}`, text: "open it on GitHub" }), ".");
      }
    }
    renderSteps();
    renderHeader();
    if (kept && state.svg) {
      const selection = kept.selection;
      const valid = selection && ((selection.kind === "wire" && selection.index < state.wires.length) || selection.kind === "pin"
        || (selection.kind === "part" && state.wires.some((wire) => wire.partId === selection.id)));
      state.selection = valid ? selection : null;
      state.step = Math.min(kept.step, state.wires.length - 1);
    }
    render();
    document.dispatchEvent(new CustomEvent("cs:view", { detail: { root: shadow, svg: state.svg, project: window.circuitStudio.current(), redraw: Boolean(same) } }));
    // The board tools (board-tools.js) and the Code panel follow the open project through this event.
    if (!same) document.dispatchEvent(new CustomEvent("cs:project", { detail: window.circuitStudio.current() }));
  }

  // ------------------------------------------------------------------ selection

  function focusedWires() {
    if (state.hover) return [state.hover];
    if (state.peek) return state.wires.filter((wire) => wire.partId === state.peek.id && wire.section === state.peek.section);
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
      svg.classList.toggle("focus", Boolean(state.hover || state.peek || selection));
      svg.querySelectorAll(".wire.on, .card.on, .hit.on").forEach((element) => element.classList.remove("on"));
      for (const wire of focused) {
        wire.element.classList.add("on");
        if (wire.card) wire.card.classList.add("on");
      }
      const shownPart = state.hover ? null : state.peek || (selection && selection.kind === "part" ? selection : null);
      if (shownPart) {
        const section = svg.querySelectorAll(".section")[shownPart.section] || svg;
        section.querySelectorAll(".card").forEach((card) => card.classList.toggle("on", card.dataset.component === shownPart.id));
      }
      if (selection && selection.kind === "set" && !state.hover && !state.peek) {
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
    if (card && state.svg) return selectCard(card);
    return select(null);
  });
  function selectCard(card) {
    const sections = [...state.svg.querySelectorAll(".section")];
    return select({ kind: "part", id: card.dataset.component, section: Math.max(0, sections.indexOf(card.closest(".section"))) });
  }
  shadow.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" && event.key !== " ") return;
    const card = event.target instanceof Element ? event.target.closest(".card[data-component]") : null;
    if (!card || !state.svg) return;
    event.preventDefault();
    stopPlaying();
    selectCard(card);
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
    if (event.target instanceof Element && (!event.target.isConnected || event.target.closest("input, select, textarea, dialog, .cd-root, .pv-root, .ed-root, .dd-strip"))) return;
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    if (event.key === "ArrowRight") { stopPlaying(); goToStep(state.step + 1); event.preventDefault(); }
    else if (event.key === "ArrowLeft") { stopPlaying(); goToStep(state.step - 1); event.preventDefault(); }
    else if (event.key === "Escape") { stopPlaying(); select(null); }
  });

  // The project an address means. An address with a directory name used before, with the stable id, or with
  // the project folder alone still opens its project; the address bar then shows the current path, without a
  // second load (docs/roadmap/directory-migration.md, registry/catalog.yaml).
  function projectFromAddress() {
    let wanted = window.location.hash.replace(/^#\/?/, "");
    try { wanted = decodeURIComponent(wanted); } catch (error) { /* keep it as written */ }
    if (isLocal(wanted)) return wanted;
    const found = state.data ? catalog.resolve(state.data, wanted) : null;
    if (!found) return wanted;
    if (found.canonical !== wanted) window.history.replaceState(null, "", "#" + found.canonical);
    return found.canonical;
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
    // `kind` is "official" for a project of the repository and "local" for a design kept in this browser. Tools
    // that act on a board (board-tools.js) offer the published firmware for official projects only.
    current: () => (state.project ? { path: state.project.path, id: state.project.id || state.project.path, name: state.project.name,
      kind: isLocal(state.project.path) ? "local" : "official", parts: state.project.parts || [],
      // The picture of this project, or null while it is still on its way and the previous one is on screen.
      view: state.svgOf === state.project.path ? state.svg : null } : null),
    wires: () => state.wires.map((wire, index) => ({ index, part: wire.partId, partName: wire.part, label: wire.label, pin: wire.pin, gpio: wire.gpio, board: wire.board })),
    pinName,
    highlight,
    clear: () => { stopPlaying(); select(null); },
    select: (selection) => { stopPlaying(); select(selection); },
    // Lights the wires and pads of one part while its preview is open, without changing what is selected.
    peek(part) {
      const next = part && part.id ? { id: part.id, section: part.section || 0 } : null;
      if ((state.peek && next && state.peek.id === next.id && state.peek.section === next.section) || (!state.peek && !next)) return;
      state.peek = next;
      render();
    },
    selection: () => state.selection,
    // For the parts preview and the editor: the catalog, the place the picture lives in, and local designs.
    data: () => state.data,
    viewRoot: () => shadow,
    project: (path) => findProject(path),
    open: (path) => { if (window.location.hash.replace(/^#/, "") === path) openProject(path); else window.location.hash = path; },
    redraw: () => (state.project ? openProject(state.project.path, { keep: true }) : Promise.resolve()),
    setLocalProjects(list, provider) {
      state.local = list.map((item) => ({ ...item, path: item.path.startsWith(LOCAL_PREFIX) ? item.path : LOCAL_PREFIX + item.path }));
      state.provider = provider || state.provider;
      state.localReady = true;
      if (state.project && isLocal(state.project.path)) state.project = findProject(state.project.path) || state.project;
      renderProjectSelect();
      renderProjectList();
      if (state.pending) {
        const wanted = state.pending;
        state.pending = null;
        const fallback = state.data && (state.data.projects.find((project) => project.id === DEFAULT_PROJECT) || state.data.projects[0]);
        if (findProject(wanted)) openProject(wanted);
        else if (fallback) { window.history.replaceState(null, "", "#" + fallback.path); openProject(fallback.path); }
      }
    },
  };
  // Keeps the canvas clear of the dock: tells the style sheet where the frame of the picture starts on the page and
  // how much room the dock under it takes (with the strip that Debug opens above it), whenever either changes.
  function reserve() {
    const work = ui.stage.closest(".cs-work");
    const dock = document.getElementById("bt-root");
    if (!work) return;
    const top = Math.round(ui.stage.getBoundingClientRect().top + window.scrollY);
    const room = dock && !dock.hidden ? Math.round(dock.getBoundingClientRect().height + (parseFloat(window.getComputedStyle(dock).marginTop) || 0)) : 0;
    if (work.dataset.reserve === `${top}/${room}`) return;
    work.dataset.reserve = `${top}/${room}`;
    work.style.setProperty("--cs-stage-top", `${top}px`);
    work.style.setProperty("--cs-dock", `${room}px`);
  }
  window.addEventListener("resize", reserve);
  if ("ResizeObserver" in window) {
    const watcher = new ResizeObserver(reserve);
    const work = ui.stage.closest(".cs-work");
    for (const element of work ? [...work.children] : []) if (element !== ui.stage.parentNode) watcher.observe(element);
    watcher.observe(document.querySelector(".cs-top") || document.body);
    new MutationObserver(() => { for (const element of work.children) if (element !== ui.stage.parentNode) watcher.observe(element); reserve(); }).observe(work, { childList: true });
    const dock = document.getElementById("bt-root");
    if (dock) new MutationObserver(reserve).observe(dock, { attributes: true, attributeFilter: ["hidden"] });
    new MutationObserver(reserve).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  }
  reserve();

  window.addEventListener("hashchange", () => { if (state.data || state.local.length) openProject(projectFromAddress()); });

  // ------------------------------------------------------------------ start

  function showCatalog(model) {
    state.data = model;
    renderProjectSelect();
    renderProjectList();
    renderPower();
    const wanted = projectFromAddress();
    if (isLocal(wanted) && !findProject(wanted) && !state.localReady) {
      // The address names one of the visitor's own designs; the editor opens it as soon as it has read them.
      state.pending = wanted;
      ui.message.textContent = "Opening your design.";
      return;
    }
    const first = findProject(wanted)
      || model.projects.find((project) => project.id === DEFAULT_PROJECT)
      || model.projects[0];
    if (first) openProject(first.path);
    else {
      ui.message.textContent = "The repository lists no project with a nanokit.yaml yet.";
      ui.count.textContent = "";
    }
    document.dispatchEvent(new CustomEvent("cs:catalog", { detail: { projects: model.projects.length, stale: state.stale } }));
  }

  // Loads the catalog and decides what to show when it does not arrive as expected:
  //   it loads and fits            -> shown, and kept as the last coherent catalog of this browser
  //   it is of another release     -> the page is out of date: fetch the current page once (release.js)
  //   it does not load             -> the last coherent catalog, marked as saved earlier, or a message with Retry
  //   it is of an unknown layout   -> never drawn; a message says so and offers the reload
  async function loadCatalog() {
    ui.message.textContent = "Loading the project list.";
    const retry = node("button", { type: "button", class: "cs-linklike", text: "Try again" });
    retry.addEventListener("click", loadCatalog);
    let problem = null;
    try {
      const data = await release.getJSON("studio-data.json");
      if (release.published && data.release && data.release !== release.id) throw Object.assign(new Error("another release"), { kind: "mixed" });
      const model = catalog.normalise(data);
      state.stale = null;
      release.clearNotice("catalog");
      release.kept.set("catalog", { saved: new Date().toISOString(), release: release.id, data });
      return showCatalog(model);
    } catch (error) {
      problem = error;
    }
    const incompatible = problem.kind === "incompatible" || problem.kind === "mixed";
    // A file that is missing or does not fit a published page usually means a newer release replaced this one.
    if (release.published && (incompatible || problem.kind === "missing")) {
      const outcome = await release.recover();
      if (outcome === "reloading") return undefined;
    }
    if (incompatible) {
      ui.message.replaceChildren("This page and the project data are not of the same version, so the list is not shown. ", retry);
      ui.count.textContent = "";
      document.dispatchEvent(new CustomEvent("cs:catalog", { detail: { projects: 0, error: "incompatible" } }));
      return undefined;
    }
    const saved = release.kept.get("catalog");
    if (saved && saved.data) {
      try {
        const model = catalog.normalise(saved.data);
        state.stale = new Date(saved.saved).toLocaleString();
        release.notice("catalog", `The project list did not load. Showing the list this browser saved on ${state.stale}.`, [{ label: "Try again", run: loadCatalog }]);
        return showCatalog(model);
      } catch (error) {
        release.kept.remove("catalog");
      }
    }
    ui.message.replaceChildren(release.published
      ? "The project list did not load. Check the connection. "
      : "The project list did not load. Serve the repository folder with a local web server (docs/circuit-studio/README.md). ", retry);
    ui.count.textContent = "";
    if (state.local.length) renderProjectList();
    document.dispatchEvent(new CustomEvent("cs:catalog", { detail: { projects: 0, error: "failed" } }));
    return undefined;
  }

  loadCatalog();
  // A browser may keep the page and its files for ten minutes. They are of one release, so they work; this
  // check still moves the visitor to a release published meanwhile, now and whenever the tab is looked at again.
  const followSite = async () => {
    if (!release.published) return;
    const info = await release.latest();
    if (info && info.release !== release.id) release.recover();
  };
  followSite();
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") followSite(); });
})();
