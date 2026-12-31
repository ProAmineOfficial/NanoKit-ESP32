// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// NanoKit Circuit Studio - your own projects.
//
// The project bar above the circuit: start a blank NanoKit project, make an editable copy of an official one, add
// parts from the shared library, connect their terminals to board Pins, check the design, save it in this browser,
// and export it. The official projects of the repository stay read-only; a copy is a separate design with its own
// identity that remembers which project and release it came from.
//
//   on the picture   press a terminal row of a card, then a lit pad (or drag from the row to the pad)
//   wiring table     the same edits with ordinary form controls, for the keyboard and for screen readers
//
// Where a design lives: in this browser only (IndexedDB), with a recovery copy of the last change. Nothing is sent
// anywhere: this file has no network call except reading the published description of the project being copied,
// it holds no account and no key, and saving never writes to GitHub. A design never gets the Upload of an official
// project (board-tools.js offers the published firmware for official projects only), and this file has no access
// to a board at all.

(() => {
  "use strict";

  const D = window.nanokitDesign;
  const release = window.nanokitRelease;
  const studio = window.circuitStudio;
  if (!D || !release || !studio) return;

  const DB_NAME = "nanokit-circuit-studio", STORE = "designs";
  const RECOVERY_KEY = "nanokit.circuit-studio.recovery";
  const AUTOSAVE_MS = 900;
  const HISTORY = 100;

  const state = {
    designs: new Map(),        // id -> design
    current: null,             // the design that is open, or null while an official project is open
    official: null,            // the official project that is open, when no design is
    verdict: null,
    history: [], future: [],   // snapshots (text) of the open design
    saved: "saved",            // saved | unsaved | saving | error
    savedAt: null, error: "",
    storage: "browser",        // browser | none (no IndexedDB: designs live until the page closes)
    connecting: null,          // {component, index}: the terminal a wire is being drawn from
    selected: null,            // id of the card selected in the picture
    library: null, timer: 0, db: null, root: null,
  };
  const ui = {};

  function h(tag, properties = {}, ...children) {
    const element = document.createElement(tag);
    for (const [key, value] of Object.entries(properties)) {
      if (value === null || value === undefined || value === false) continue;
      if (key === "class") element.className = value;
      else if (key === "text") element.textContent = value;
      else if (key.startsWith("on")) element.addEventListener(key.slice(2), value);
      else element.setAttribute(key, value === true ? "" : value);
    }
    element.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
    return element;
  }

  const ICONS = {
    new: "M6 3h8l4 4v14H6zM14 3v4h4M12 11v6M9 14h6",
    open: "M3 7h6l2 2h10v10H3zM3 11h18",
    copy: "M9 9h11v11H9zM5 15H4V4h11v1",
    save: "M5 4h11l3 3v13H5zM8 4v5h7V4M8 20v-6h8v6",
    saveas: "M5 4h9l3 3v5M8 4v5h6M5 4v16h6M15 17h6M18 14v6",
    undo: "M9 7L4 12l5 5M4 12h10a5 5 0 0 1 0 10h-2",
    redo: "M15 7l5 5-5 5M20 12H10a5 5 0 0 0 0 10h2",
    add: "M4 8h10v10H4zM9 11v4M7 13h4M17 5v6M14 8h6",
    table: "M4 5h16v14H4zM4 10h16M4 15h16M10 5v14",
    check: "M12 3l8 3v6c0 4.5-3.3 7.8-8 9-4.7-1.2-8-4.5-8-9V6zM8.5 12l2.5 2.5 4.5-5",
    notes: "M6 3h12v18H6zM9 8h6M9 12h6M9 16h4",
    export: "M12 3v12M8 11l4 4 4-4M5 19h14",
    remove: "M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13M10 11v6M14 11v6",
  };
  function icon(name) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", ICONS[name]);
    svg.append(path);
    return svg;
  }

  // ------------------------------------------------------------------------------------------------ storage

  function openDatabase() {
    return new Promise((resolve, reject) => {
      if (!window.indexedDB) { reject(new Error("This browser gives the page no storage.")); return; }
      let request;
      try { request = window.indexedDB.open(DB_NAME, 1); } catch (error) { reject(error); return; }
      request.onupgradeneeded = () => { if (!request.result.objectStoreNames.contains(STORE)) request.result.createObjectStore(STORE, { keyPath: "id" }); };
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error || new Error("The storage of this browser could not be opened."));
      request.onblocked = () => reject(new Error("Another tab is holding an older copy of the storage. Close it and reload."));
    });
  }
  function transact(mode, work) {
    return new Promise((resolve, reject) => {
      if (!state.db) { reject(new Error("This browser gives the page no storage.")); return; }
      let result;
      try {
        const transaction = state.db.transaction(STORE, mode);
        const request = work(transaction.objectStore(STORE));
        if (request) request.onsuccess = () => { result = request.result; };
        transaction.oncomplete = () => resolve(result);
        transaction.onerror = () => reject(transaction.error || new Error("The browser refused to store the design."));
        transaction.onabort = () => reject(transaction.error || new Error("The browser refused to store the design (the storage may be full)."));
      } catch (error) { reject(error); }
    });
  }
  const storeAll = () => transact("readonly", (store) => store.getAll());
  const storePut = (design) => transact("readwrite", (store) => store.put(design));
  const storeDelete = (id) => transact("readwrite", (store) => store.delete(id));

  function recoveryWrite(design) { try { window.localStorage.setItem(RECOVERY_KEY, JSON.stringify({ at: Date.now(), design })); return true; } catch (error) { return false; } }
  function recoveryClear() { try { window.localStorage.removeItem(RECOVERY_KEY); } catch (error) { /* private mode */ } }
  function recoveryRead() { try { return JSON.parse(window.localStorage.getItem(RECOVERY_KEY) || "null"); } catch (error) { return null; } }

  // ------------------------------------------------------------------------------------------- the library

  async function library() {
    if (state.library) return state.library;
    const [parts, board] = await Promise.all([release.getJSON("parts.json"), release.getJSON("board.json")]);
    state.library = { parts: new Map(parts.parts.map((part) => [part.id, part])), board };
    return state.library;
  }

  // --------------------------------------------------------------------------------------- the open design

  const pathOf = (design) => "my/" + design.id;
  const clock = (time) => new Date(time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });

  function listEntry(design) {
    return { path: pathOf(design), id: pathOf(design), name: design.name, status: design.parent ? `copy of ${design.parent.name}` : "your design",
      summary: design.summary || "", parts: design.components.map((component) => ({ component: component.id, node: "main", part: component.part, quantity: component.quantity, also: component.also || [] })) };
  }
  const provider = {
    async view(path) {
      const design = state.designs.get(path.slice(3));
      if (!design) throw Object.assign(new Error("no such design"), { kind: "missing" });
      const lib = await library();
      const verdict = D.validate(design, lib.board, lib.parts);
      if (state.current && state.current.id === design.id) state.verdict = verdict;
      return D.render(design, lib.board, lib.parts, { image: release.asset("board-top.webp"), verdict });
    },
  };
  function publishList() {
    const list = [...state.designs.values()].sort((a, b) => a.name.localeCompare(b.name)).map(listEntry);
    studio.setLocalProjects(list, provider);
  }

  function setSaved(status, error = "") {
    state.saved = status;
    state.error = error;
    if (status === "saved") { state.savedAt = Date.now(); release.release("design"); }
    else release.hold("design", "Your design has changes that are not saved yet.");
    paintBar();
  }

  async function saveNow() {
    window.clearTimeout(state.timer);
    const design = state.current;
    if (!design) return true;
    if (state.storage === "none") { setSaved("error", "This browser gives the page no storage, so the design only lives until this tab closes. Export it to keep it."); return false; }
    setSaved("saving");
    try {
      await storePut(D.sanitise(design));
      if (state.current === design) { recoveryClear(); setSaved("saved"); }
      return true;
    } catch (error) {
      const kept = recoveryWrite(design);
      setSaved("error", `${(error && error.message) || "The browser refused to store the design."} ${kept ? "The last change is kept in a recovery copy." : "No recovery copy could be written either."} Your work is still open here: export the project to keep it.`);
      return false;
    }
  }
  function scheduleSave() {
    window.clearTimeout(state.timer);
    state.timer = window.setTimeout(saveNow, AUTOSAVE_MS);
  }

  // Every edit goes through here: one step of history, the recovery copy at once, the save a moment later.
  function commit(change, { quiet = false } = {}) {
    const design = state.current;
    if (!design) return;
    const before = JSON.stringify(design);
    change(design);
    if (JSON.stringify(design) === before) return;
    state.history.push(before);
    if (state.history.length > HISTORY) state.history.shift();
    state.future = [];
    design.modified = new Date().toISOString();
    after(quiet);
  }
  function after(quiet) {
    const design = state.current;
    state.designs.set(design.id, design);
    recoveryWrite(design);
    setSaved("unsaved");
    scheduleSave();
    publishList();
    stopConnecting();
    studio.redraw().then(() => { paintBar(); paintHint(); if (ui.table && ui.table.open) paintTable(); if (!quiet) announce(); });
    document.dispatchEvent(new CustomEvent("cs:design", { detail: describe(pathOf(design)) }));
  }
  function step(from, to) {
    const design = state.current;
    if (!design || !from.length) return;
    to.push(JSON.stringify(design));
    const restored = JSON.parse(from.pop());
    state.current = restored;
    restored.modified = new Date().toISOString();
    after(true);
  }
  const undo = () => step(state.history, state.future);
  const redo = () => step(state.future, state.history);

  // What the other panels may know about a design: where it came from and whether its wiring still matches that.
  function describe(path) {
    const design = state.designs.get(String(path || "").slice(3));
    if (!design) return null;
    return { id: design.id, name: design.name, parent: design.parent ? { id: design.parent.id, name: design.parent.name, release: design.parent.release } : null,
      stale: D.changedFromParent(design), saved: state.current === design ? state.saved : "saved" };
  }

  function openDesign(design) {
    state.designs.set(design.id, design);
    publishList();
    studio.open(pathOf(design));
  }

  // ------------------------------------------------------------------------------------------------ the bar

  function tool(key, label, name, action) {
    const button = h("button", { type: "button", class: "ed-tool", "data-key": key, "aria-label": label, "data-tip": label, onclick: action }, icon(name));
    ui.tools[key] = button;
    return button;
  }

  function buildBar() {
    ui.tools = {};
    ui.state = h("span", { class: "ed-state", role: "status", "aria-live": "polite" });
    ui.retry = h("button", { type: "button", class: "ed-link", text: "Try again", hidden: true, onclick: saveNow });
    ui.menu = h("div", { class: "ed-menu", role: "menu", hidden: true },
      h("button", { type: "button", role: "menuitem", "data-key": "export-file", text: "Project file (.nanokit.json)", onclick: () => { closeMenu(); exportFile(); } }),
      h("button", { type: "button", role: "menuitem", "data-key": "export-zip", text: "PlatformIO & Circuit Studio (.zip)", onclick: () => { closeMenu(); exportZip(); } }));
    const exporter = tool("export", "Export", "export", () => { ui.menu.hidden = !ui.menu.hidden; ui.tools.export.setAttribute("aria-expanded", String(!ui.menu.hidden)); if (!ui.menu.hidden) ui.menu.querySelector("button").focus(); });
    exporter.setAttribute("aria-haspopup", "menu");
    exporter.setAttribute("aria-expanded", "false");
    ui.bar = h("div", { class: "ed-bar ed-root", role: "toolbar", "aria-label": "Project" },
      h("div", { class: "ed-set", role: "group", "aria-label": "Projects" },
        tool("new", "New project", "new", dialogNew), tool("open", "Open or import a project", "open", dialogOpen), tool("copy", "Make a copy to edit", "copy", makeCopy)),
      h("div", { class: "ed-set", role: "group", "aria-label": "This design" },
        tool("save", "Save", "save", saveNow), tool("saveas", "Save as a new design", "saveas", dialogSaveAs), tool("undo", "Undo", "undo", undo), tool("redo", "Redo", "redo", redo)),
      h("div", { class: "ed-set", role: "group", "aria-label": "Edit" },
        tool("add", "Add a part", "add", dialogParts), tool("table", "Wiring table", "table", dialogTable), tool("validate", "Check the design", "check", dialogChecks), tool("notes", "Name, notes and files", "notes", dialogNotes)),
      h("div", { class: "ed-set ed-export", role: "group", "aria-label": "Export" }, exporter, ui.menu),
      h("span", { class: "ed-status" }, ui.state, ui.retry));
    ui.hint = h("div", { class: "ed-hint ed-root", hidden: true });
    ui.live = h("p", { class: "cs-hidden", role: "status", "aria-live": "polite" });
    const split = document.getElementById("cs-split");
    split.parentNode.insertBefore(ui.bar, split);
    split.parentNode.insertBefore(ui.hint, split);
    split.parentNode.insertBefore(ui.live, split);
    document.addEventListener("click", (event) => { if (!ui.menu.hidden && !event.target.closest(".ed-export")) closeMenu(); });
    ui.menu.addEventListener("keydown", (event) => {
      const items = [...ui.menu.querySelectorAll("button")];
      const at = items.indexOf(document.activeElement);
      if (event.key === "ArrowDown") { event.preventDefault(); items[(at + 1) % items.length].focus(); }
      else if (event.key === "ArrowUp") { event.preventDefault(); items[(at + items.length - 1) % items.length].focus(); }
      else if (event.key === "Escape") { event.stopPropagation(); closeMenu(); ui.tools.export.focus(); }
    });
  }
  function closeMenu() { ui.menu.hidden = true; ui.tools.export.setAttribute("aria-expanded", "false"); }

  function paintBar() {
    if (!ui.bar) return;
    const design = state.current;
    const only = "Official projects are read-only. Make a copy to edit.";
    for (const key of ["save", "saveas", "undo", "redo", "add", "table", "validate", "notes", "export"]) {
      const button = ui.tools[key];
      let off = !design;
      if (key === "undo") off = !design || !state.history.length;
      if (key === "redo") off = !design || !state.future.length;
      if (key === "save") off = !design || state.saved === "saved" || state.saved === "saving";
      button.disabled = off;
      const label = button.getAttribute("aria-label");
      button.setAttribute("data-tip", !design ? `${label}: ${only}` : label);
    }
    ui.tools.copy.setAttribute("data-tip", design ? "Make a copy of this design" : "Make a copy to edit");
    ui.tools.copy.setAttribute("aria-label", ui.tools.copy.getAttribute("data-tip"));
    const blockers = design && state.verdict ? state.verdict.blockers.length : 0;
    ui.tools.validate.classList.toggle("ed-bad", blockers > 0);
    ui.tools.validate.setAttribute("data-count", blockers ? String(blockers) : "");
    ui.retry.hidden = state.saved !== "error" || !design;
    ui.bar.dataset.saved = design ? state.saved : "official";
    if (!design) ui.state.textContent = state.official ? "Official project · read-only" : "";
    else if (state.saved === "saved") ui.state.textContent = state.savedAt ? `Saved in this browser at ${clock(state.savedAt)}` : "Saved in this browser";
    else if (state.saved === "saving") ui.state.textContent = "Saving…";
    else if (state.saved === "unsaved") ui.state.textContent = "Unsaved changes";
    else ui.state.textContent = `Not saved. ${state.error}`;
    ui.state.title = ui.state.textContent;
    // A save that failed is too important for one line that may be cut short: it is also said in full above the list.
    if (design && state.saved === "error") release.notice("design-save", `"${design.name}" is not saved. ${state.error}`, state.storage === "none" ? [] : [{ label: "Try again", run: saveNow }]);
    else release.clearNotice("design-save");
  }

  function announce() {
    const verdict = state.verdict;
    if (!verdict || !state.current) return;
    ui.live.textContent = `${state.current.components.length} parts. ${verdict.blockers.length} to fix, ${verdict.warnings.length} to read.`;
  }

  // The line under the bar: what a press on the picture will do next, and what to do with the selected card.
  function paintHint() {
    if (!ui.hint) return;
    const design = state.current;
    ui.hint.replaceChildren();
    const put = (...children) => ui.hint.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
    if (!design) { ui.hint.hidden = true; return; }
    ui.hint.hidden = false;
    if (state.connecting) {
      const component = design.components.find((item) => item.id === state.connecting.component);
      const terminal = component.terminals[state.connecting.index];
      put(h("span", { class: "ed-say", text: `${terminal.name} of ${component.name}: choose one of the lit pads on the board${state.connecting.said ? `. ${state.connecting.said}` : "."}` }),
        terminal.pin !== null ? h("button", { type: "button", class: "ed-chip", "data-key": "disconnect", text: "Disconnect it", onclick: () => connect(null) }) : null,
        h("button", { type: "button", class: "ed-chip", "data-key": "cancel", text: "Cancel (Esc)", onclick: () => { stopConnecting(); paintHint(); } }));
      return;
    }
    const selected = state.selected && design.components.find((item) => item.id === state.selected);
    if (selected) {
      const index = design.components.indexOf(selected);
      const same = design.components.filter((item) => item.side === selected.side);
      const at = same.indexOf(selected);
      put(h("span", { class: "ed-say", text: `${selected.name}:` }),
        h("button", { type: "button", class: "ed-chip", "data-key": "up", text: "Move up", disabled: at === 0, onclick: () => move(selected.id, -1) }),
        h("button", { type: "button", class: "ed-chip", "data-key": "down", text: "Move down", disabled: at === same.length - 1, onclick: () => move(selected.id, 1) }),
        h("button", { type: "button", class: "ed-chip", "data-key": "side", text: selected.side === "left" ? "To the right side" : "To the left side", onclick: () => commit((draft) => { const item = draft.components[index]; item.side = item.side === "left" ? "right" : "left"; }) }),
        h("button", { type: "button", class: "ed-chip ed-danger", "data-key": "remove", text: "Remove", onclick: () => removePart(selected.id) }));
      return;
    }
    const verdict = state.verdict;
    const summary = !design.components.length ? "This design is empty. Add a part to begin."
      : verdict ? `${verdict.blockers.length ? `${verdict.blockers.length} to fix` : "Nothing to fix"} · ${verdict.warnings.length} to read. Press a terminal row, then a lit pad, to connect it.` : "";
    put(h("span", { class: "ed-say", text: summary }),
      design.components.length ? null : h("button", { type: "button", class: "ed-chip", "data-key": "first-part", text: "Add a part", onclick: dialogParts }));
  }

  function move(id, direction) {
    commit((draft) => {
      const item = draft.components.find((component) => component.id === id);
      const same = draft.components.filter((component) => component.side === item.side);
      const other = same[same.indexOf(item) + direction];
      if (!other) return;
      const a = draft.components.indexOf(item), b = draft.components.indexOf(other);
      draft.components[a] = other;
      draft.components[b] = item;
    });
  }
  function removePart(id) {
    const component = state.current.components.find((item) => item.id === id);
    const wired = component.terminals.filter((terminal) => terminal.pin !== null).length;
    confirmBox(`Remove ${component.name}?`, wired ? `Its ${wired} wire${wired === 1 ? "" : "s"} go with it. Undo brings it back.` : "Undo brings it back.", "Remove", () => {
      state.selected = null;
      studio.clear();
      commit((draft) => { draft.components = draft.components.filter((item) => item.id !== id); });
    });
  }

  // ----------------------------------------------------------------------------- connecting on the picture

  function marks() {
    const svg = studio.current() && studio.current().view;
    if (!svg) return;
    svg.querySelectorAll(".hit.ed-ok, .hit.ed-no").forEach((hit) => hit.classList.remove("ed-ok", "ed-no"));
    svg.querySelectorAll(".row.ed-from").forEach((row) => row.classList.remove("ed-from"));
    svg.querySelectorAll(".ed-rubber").forEach((line) => line.remove());
    if (!state.connecting || !state.library) return;
    const design = state.current;
    const component = design.components.find((item) => item.id === state.connecting.component);
    const options = D.pinOptions(design, state.library.board, component, component.terminals[state.connecting.index]);
    for (const option of options) {
      const hit = svg.querySelector(`.hit[data-pin="${option.pin}"]`);
      if (hit) hit.classList.add(option.ok ? "ed-ok" : "ed-no");
    }
    const row = svg.querySelector(`.card[data-component="${CSS.escape(component.id)}"] .row[data-terminal="${state.connecting.index}"]`);
    if (row) row.classList.add("ed-from");
  }
  function startConnecting(componentId, index) {
    state.connecting = { component: componentId, index, said: "" };
    document.dispatchEvent(new CustomEvent("cs:editing", { detail: { active: true } }));
    marks();
    paintHint();
  }
  function stopConnecting() {
    if (!state.connecting) return;
    state.connecting = null;
    document.dispatchEvent(new CustomEvent("cs:editing", { detail: { active: false } }));
    marks();
  }
  function connect(pin) {
    const from = state.connecting;
    if (!from) return;
    const design = state.current;
    const component = design.components.find((item) => item.id === from.component);
    const terminal = component.terminals[from.index];
    if (pin !== null) {
      const option = D.pinOptions(design, state.library.board, component, terminal).find((item) => item.pin === pin);
      if (!option || !option.ok) { from.said = `Pin ${pin} cannot take it: ${option ? option.why : "no such Pin"}.`; paintHint(); return; }
    }
    const at = design.components.indexOf(component);
    commit((draft) => {
      const target = draft.components[at].terminals[from.index];
      target.pin = pin;
      if (pin !== null && target.rail && target.rail !== "GND") { const entry = state.library.board.pins.find((item) => item.pin === pin); if (entry && entry.rail && entry.rail !== "GND") target.rail = entry.rail; }
    });
  }

  function attach(root) {
    if (state.root === root) return;
    state.root = root;
    let pressed = null;
    const rowOf = (target) => (target instanceof Element ? target.closest(".row[data-terminal]") : null);
    root.addEventListener("pointerdown", (event) => {
      if (!state.current || event.button > 0) return;
      const row = rowOf(event.target);
      if (!row) return;
      const card = row.closest(".card[data-component]");
      pressed = { x: event.clientX, y: event.clientY, moved: false };
      library().then(() => { startConnecting(card.dataset.component, Number(row.dataset.terminal)); });
    }, true);
    root.addEventListener("pointermove", (event) => {
      if (!pressed || !state.connecting) return;
      if (Math.hypot(event.clientX - pressed.x, event.clientY - pressed.y) < 6) return;
      pressed.moved = true;
      const svg = studio.current().view;
      const matrix = svg && svg.getScreenCTM();
      if (!matrix) return;
      const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
      const row = svg.querySelector(".row.ed-from");
      if (!row) return;
      let line = svg.querySelector(".ed-rubber");
      if (!line) { line = document.createElementNS("http://www.w3.org/2000/svg", "path"); line.setAttribute("class", "ed-rubber"); svg.append(line); }
      const box = row.getBBox();
      const fromX = point.x > box.x + box.width / 2 ? box.x + box.width : box.x;
      line.setAttribute("d", `M${fromX} ${box.y + box.height / 2}L${point.x} ${point.y}`);
    }, true);
    root.addEventListener("pointerup", (event) => {
      const was = pressed;
      pressed = null;
      if (!was || !was.moved || !state.connecting) return;
      const target = root.elementFromPoint ? root.elementFromPoint(event.clientX, event.clientY) : null;
      const hit = target && target.closest ? target.closest(".hit[data-pin]") : null;
      if (hit) connect(Number(hit.dataset.pin));
      else marks();                                       // the wire was dropped on nothing: the terminal stays chosen
    }, true);
    root.addEventListener("click", (event) => {
      if (!state.current) return;
      const row = rowOf(event.target);
      if (row) { event.stopPropagation(); return; }       // the press already chose the terminal
      const hit = event.target instanceof Element ? event.target.closest(".hit[data-pin]") : null;
      if (hit && state.connecting) { event.stopPropagation(); connect(Number(hit.dataset.pin)); }
    }, true);
  }

  // ------------------------------------------------------------------------------------------------ dialogs

  function dialog(key, title, ...body) {
    const close = h("button", { type: "button", class: "ed-close", "aria-label": "Close", onclick: () => box.close() }, "×");
    const box = h("dialog", { class: "ed-dialog ed-root", "data-key": key, "aria-label": title }, h("div", { class: "ed-head" }, h("h2", { text: title }), close), h("div", { class: "ed-body" }, ...body));
    box.addEventListener("close", () => { box.remove(); if (!document.querySelector("dialog.ed-dialog[open]")) release.release("dialog"); });
    document.body.append(box);
    release.hold("dialog", "A dialog of the project editor is open.");
    box.showModal();
    return box;
  }
  function confirmBox(title, message, yes, action, extra = null) {
    const box = dialog("confirm", title, h("p", { text: message }),
      h("div", { class: "ed-actions" }, extra, h("button", { type: "button", class: "ed-button", "data-key": "no", text: "Cancel", onclick: () => box.close() }),
        h("button", { type: "button", class: "ed-button ed-primary", "data-key": "yes", text: yes, onclick: () => { box.close(); action(); } })));
    return box;
  }
  function tell(title, message) {
    const box = dialog("tell", title, h("p", { text: message }), h("div", { class: "ed-actions" }, h("button", { type: "button", class: "ed-button ed-primary", "data-key": "ok", text: "Close", onclick: () => box.close() })));
    return box;
  }

  function dialogNew() {
    const name = h("input", { type: "text", id: "ed-new-name", maxlength: "80", value: "My NanoKit project", autocomplete: "off" });
    const create = async () => {
      const lib = await library();
      const design = D.blank(name.value, lib.board);
      box.close();
      await adopt(design);
    };
    const box = dialog("new", "New project",
      h("p", { class: "ed-quiet", text: "A blank design on the NanoKit Integrated ESP32 board. It is kept in this browser: no account, nothing uploaded." }),
      h("label", { class: "ed-field", for: "ed-new-name" }, h("span", { text: "Name" }), name),
      h("div", { class: "ed-actions" }, h("button", { type: "button", class: "ed-button", text: "Cancel", onclick: () => box.close() }), h("button", { type: "button", class: "ed-button ed-primary", "data-key": "create", text: "Create", onclick: create })));
    name.addEventListener("keydown", (event) => { if (event.key === "Enter") create(); });
    name.select();
  }

  // Takes a design in: stores it, lists it and opens it.
  async function adopt(design) {
    state.designs.set(design.id, design);
    if (state.storage !== "none") { try { await storePut(D.sanitise(design)); } catch (error) { recoveryWrite(design); } }
    openDesign(design);
  }

  async function makeCopy() {
    if (state.current) { dialogSaveAs(); return; }
    const project = state.official;
    if (!project) return;
    let file;
    try { file = await release.getJSON(`views/${project.path}/design.json`); } catch (error) {
      tell("This project cannot be copied yet", "The description of its wiring did not load. Reload the page and try again."); return;
    }
    try {
      const design = D.fromOfficial(file, { release: release.id || "local copy" });
      await adopt(design);
    } catch (error) {
      tell(error.kind === "not-editable" ? "This project opens for reading only" : "This project cannot be copied", error.message);
    }
  }

  function dialogSaveAs() {
    const design = state.current;
    if (!design) return;
    const name = h("input", { type: "text", id: "ed-as-name", maxlength: "80", value: `${design.name} (2)`, autocomplete: "off" });
    const go = async () => {
      const copy = D.clone(design);
      copy.id = D.uid();
      copy.name = name.value.trim() || `${design.name} (2)`;
      copy.created = copy.modified = new Date().toISOString();
      box.close();
      await saveNow();
      await adopt(D.sanitise(copy));
    };
    const box = dialog("saveas", "Save as a new design", h("p", { class: "ed-quiet", text: "The new design gets its own identity. The one that is open stays as it is." }),
      h("label", { class: "ed-field", for: "ed-as-name" }, h("span", { text: "Name of the new design" }), name),
      h("div", { class: "ed-actions" }, h("button", { type: "button", class: "ed-button", text: "Cancel", onclick: () => box.close() }), h("button", { type: "button", class: "ed-button ed-primary", "data-key": "create", text: "Save as new", onclick: go })));
    name.select();
  }

  function dialogOpen() {
    const list = h("ul", { class: "ed-list" });
    const paint = () => {
      list.replaceChildren();
      const designs = [...state.designs.values()].sort((a, b) => b.modified.localeCompare(a.modified));
      if (!designs.length) list.append(h("li", { class: "ed-quiet", text: "No design is kept in this browser yet." }));
      for (const design of designs) {
        list.append(h("li", {}, h("button", { type: "button", class: "ed-pick", "data-design": design.id, onclick: () => { box.close(); studio.open(pathOf(design)); } },
          h("strong", { text: design.name }), h("span", { text: `${design.components.length} part${design.components.length === 1 ? "" : "s"} · changed ${new Date(design.modified).toLocaleString()}${design.parent ? ` · copy of ${design.parent.name}` : ""}` })),
        h("button", { type: "button", class: "ed-tool ed-danger", "aria-label": `Delete ${design.name}`, "data-tip": "Delete", "data-delete": design.id, onclick: () => deleteDesign(design, paint) }, icon("remove"))));
      }
    };
    const file = h("input", { type: "file", accept: ".json,.nanokit.json,application/json", class: "cs-hidden", id: "ed-import" });
    file.addEventListener("change", () => { if (file.files[0]) importFile(file.files[0], box); file.value = ""; });
    const box = dialog("open", "My projects",
      h("p", { class: "ed-quiet", text: state.storage === "none" ? "This browser gives the page no storage: designs live only until this tab closes. Export the ones you want to keep."
        : "Designs are kept in this browser only. Clearing the browser's site data, or a private window that closes, removes them: export the ones you want to keep." }),
      list, file,
      h("div", { class: "ed-actions" }, h("button", { type: "button", class: "ed-button", "data-key": "import", text: "Import a project file…", onclick: () => file.click() }),
        h("button", { type: "button", class: "ed-button ed-primary", text: "Close", onclick: () => box.close() })));
    paint();
  }

  function deleteDesign(design, repaint) {
    confirmBox(`Delete ${design.name}?`, "It is removed from this browser and cannot be brought back. Export it first if you may want it again.", "Delete", async () => {
      try { if (state.storage !== "none") await storeDelete(design.id); } catch (error) { tell("The design was not deleted", (error && error.message) || "The browser refused."); return; }
      state.designs.delete(design.id);
      const recovery = recoveryRead();
      if (recovery && recovery.design && recovery.design.id === design.id) recoveryClear();
      const wasOpen = state.current && state.current.id === design.id;
      if (wasOpen) { state.current = null; release.release("design"); }
      publishList();
      if (wasOpen) { const first = studio.data() && studio.data().projects[0]; if (first) studio.open(first.path); }
      if (repaint) repaint();
    });
  }

  async function importFile(file, parentBox) {
    if (file.size > D.MAX_FILE_BYTES) { tell("The file was not opened", `It is larger than ${Math.round(D.MAX_FILE_BYTES / 1024)} KB, which no design needs.`); return; }
    let parsed;
    try { parsed = D.parse(await file.text()); } catch (error) {
      const problems = (error.problems || []).slice(0, 6);
      const box = dialog("tell", "The file was not imported", h("p", { text: error.message || "The file could not be read." }),
        problems.length > 1 ? h("ul", {}, ...problems.map((problem) => h("li", { text: problem }))) : null,
        h("p", { class: "ed-quiet", text: "Nothing was changed. A project file is read as data only: nothing in it is ever run." }),
        h("div", { class: "ed-actions" }, h("button", { type: "button", class: "ed-button ed-primary", "data-key": "ok", text: "Close", onclick: () => box.close() })));
      return;
    }
    const { design, notes } = parsed;
    const finish = async (chosen) => {
      if (parentBox && parentBox.open) parentBox.close();
      await adopt(chosen);
      if (notes.length) tell("Imported, with a note", notes.join(" "));
    };
    if (state.designs.has(design.id)) {
      const existing = state.designs.get(design.id);
      const both = h("button", { type: "button", class: "ed-button", "data-key": "both", text: "Keep both", onclick: () => { box.close(); const copy = D.clone(design); copy.id = D.uid(); copy.name = `${design.name} (imported)`; finish(D.sanitise(copy)); } });
      const box = confirmBox("This design is already here", `"${existing.name}" in this browser has the same identity as the file. Replacing it discards the version kept here (changed ${new Date(existing.modified).toLocaleString()}).`, "Replace it", () => {
        if (state.current && state.current.id === design.id) { state.current = design; state.history = []; state.future = []; }
        finish(design);
      }, both);
      return;
    }
    finish(design);
  }

  async function dialogParts() {
    if (!state.current) return;
    const lib = await library();
    const search = h("input", { type: "search", id: "ed-part-search", placeholder: "Find a part: relay, distance, I2C, servo…", autocomplete: "off", "aria-label": "Find a part" });
    const list = h("ul", { class: "ed-parts", "aria-label": "Parts" });
    const said = h("p", { class: "ed-quiet", role: "status" });
    const paint = () => {
      const needle = search.value.trim().toLowerCase();
      list.replaceChildren();
      const found = [...lib.parts.values()].filter((part) => part.representation !== "onboard" || part.terminals.length)
        .filter((part) => !needle || `${part.name} ${part.id} ${part.kind} ${part.what} ${(part.aliases || []).join(" ")}`.toLowerCase().includes(needle));
      for (const part of found) {
        const picture = part.asset && part.asset.preview ? h("img", { src: release.asset(part.asset.preview), alt: "", loading: "lazy", width: "56", height: "42" }) : h("span", { class: "ed-nopic", "aria-hidden": "true" });
        list.append(h("li", {}, h("button", { type: "button", class: "ed-part", "data-part": part.id, onclick: () => {
          commit((draft) => { D.addPart(draft, part); });
          said.textContent = `${part.name} was added. Add another, or close and connect its terminals.`;
        } }, picture, h("span", {}, h("strong", { text: part.name }), h("span", { text: part.what }),
          h("em", { text: `${part.kind}${part.terminals.length ? ` · ${part.terminals.length} terminal${part.terminals.length === 1 ? "" : "s"}` : " · nothing to wire"}${part.fidelity ? ` · ${part.fidelity} picture` : ""}` })))));
      }
      if (!found.length) list.append(h("li", { class: "ed-quiet", text: `No part matches "${search.value}". The library holds ${lib.parts.size} parts.` }));
    };
    search.addEventListener("input", paint);
    const box = dialog("parts", "Add a part", search, said, list, h("div", { class: "ed-actions" }, h("button", { type: "button", class: "ed-button ed-primary", "data-key": "done", text: "Done", onclick: () => box.close() })));
    paint();
    search.focus();
  }

  // The wiring table: every edit of the picture with ordinary form controls.
  function paintTable() {
    const design = state.current, lib = state.library, body = ui.tableBody;
    if (!design || !lib || !body) return;
    const focus = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.cell : null;
    body.replaceChildren();
    if (!design.components.length) body.append(h("p", { class: "ed-quiet", text: "No part yet. Use Add a part." }));
    design.components.forEach((component, at) => {
      const same = design.components.filter((item) => item.side === component.side);
      const place = same.indexOf(component);
      const name = h("input", { type: "text", value: component.name, maxlength: "80", "aria-label": `Name of ${component.name}`, "data-cell": `name-${component.id}` });
      name.addEventListener("change", () => commit((draft) => { draft.components[at].name = name.value.trim() || component.name; }));
      const quantity = h("input", { type: "number", min: "1", max: "99", value: String(component.quantity), "aria-label": `How many ${component.name}`, "data-cell": `quantity-${component.id}` });
      quantity.addEventListener("change", () => commit((draft) => { draft.components[at].quantity = Math.max(1, Math.min(99, Math.round(Number(quantity.value) || 1))); }));
      const rows = component.terminals.map((terminal, index) => {
        const select = h("select", { "aria-label": `Board Pin for ${terminal.name} of ${component.name}`, "data-cell": `pin-${component.id}-${index}` });
        if (terminal.rail === "external" || terminal.rail === "none") select.append(h("option", { value: "", text: terminal.rail === "external" ? "its own supply" : "-" }));
        else {
          select.append(h("option", { value: "", text: "not connected" }));
          for (const option of D.pinOptions(design, lib.board, component, terminal)) {
            if (!option.ok && option.pin !== terminal.pin) continue;
            select.append(h("option", { value: String(option.pin), text: `${option.label}${option.users.length ? ` (also ${option.users.join(", ")})` : ""}${option.ok ? "" : " (not usable)"}`, selected: option.pin === terminal.pin }));
          }
        }
        select.disabled = terminal.rail === "external" || terminal.rail === "none";
        select.addEventListener("change", () => { state.connecting = { component: component.id, index, said: "" }; connect(select.value ? Number(select.value) : null); });
        let level = h("span", { class: "ed-quiet", text: "-" });
        if (terminal.level === "5V" && terminal.dir !== "out") {
          level = h("select", { "aria-label": `How the 5 V line ${terminal.name} of ${component.name} reaches the board`, "data-cell": `level-${component.id}-${index}` },
            h("option", { value: "", text: "directly (5 V on the Pin)", selected: !terminal.level_shift || terminal.level_shift === "required" }),
            h("option", { value: "divider", text: "through a divider, 1 kOhm and 2 kOhm", selected: terminal.level_shift === "divider" }),
            h("option", { value: "shifter", text: "through a level shifter", selected: terminal.level_shift === "shifter" || terminal.level_shift === "present" }));
          level.addEventListener("change", () => commit((draft) => { const target = draft.components[at].terminals[index]; if (level.value) target.level_shift = level.value; else delete target.level_shift; }));
        }
        const found = state.verdict ? state.verdict.items.filter((item) => item.component === component.id && item.terminal === index && item.level !== "note") : [];
        return h("tr", { class: found.some((item) => item.level === "blocker") ? "ed-row-bad" : "" },
          h("th", { scope: "row", text: terminal.name }), h("td", { text: terminal.rail ? `supply · ${terminal.rail}` : `${terminal.dir === "out" ? "the board drives it" : terminal.dir === "bidir" ? "both ways" : "the part drives it"} · ${terminal.type}` }),
          h("td", {}, select), h("td", {}, level), h("td", { class: "ed-found" }, ...found.map((item) => h("span", { class: item.level === "blocker" ? "ed-b" : "ed-w", text: item.message }))));
      });
      body.append(h("section", { class: "ed-comp", "data-component": component.id },
        h("div", { class: "ed-comp-head" }, name, h("label", { class: "ed-qty" }, h("span", { text: "How many" }), quantity),
          h("button", { type: "button", class: "ed-chip", text: "Up", "aria-label": `Move ${component.name} up`, disabled: place === 0, "data-cell": `up-${component.id}`, onclick: () => move(component.id, -1) }),
          h("button", { type: "button", class: "ed-chip", text: "Down", "aria-label": `Move ${component.name} down`, disabled: place === same.length - 1, "data-cell": `down-${component.id}`, onclick: () => move(component.id, 1) }),
          h("button", { type: "button", class: "ed-chip", text: component.side === "left" ? "Left side → right" : "Right side → left", "aria-label": `Move ${component.name} to the other side of the board`, "data-cell": `side-${component.id}`, onclick: () => commit((draft) => { draft.components[at].side = component.side === "left" ? "right" : "left"; }) }),
          h("button", { type: "button", class: "ed-chip ed-danger", text: "Remove", "aria-label": `Remove ${component.name}`, "data-cell": `remove-${component.id}`, onclick: () => removePart(component.id) })),
        component.terminals.length ? h("table", { class: "ed-table" }, h("thead", {}, h("tr", {}, h("th", { scope: "col", text: "Terminal" }), h("th", { scope: "col", text: "What it is" }), h("th", { scope: "col", text: "Board Pin" }), h("th", { scope: "col", text: "5 V line" }), h("th", { scope: "col", text: "Checks" }))), h("tbody", {}, ...rows))
          : h("p", { class: "ed-quiet", text: "This part has nothing to wire to the board." })));
    });
    if (focus) { const again = body.querySelector(`[data-cell="${CSS.escape(focus)}"]`); if (again) again.focus(); }
  }
  async function dialogTable() {
    if (!state.current) return;
    await library();
    ui.tableBody = h("div", { class: "ed-table-body" });
    ui.table = dialog("table", "Wiring table",
      h("p", { class: "ed-quiet", text: "Everything the picture shows, as a table. A Pin that a terminal cannot use is not offered. Changes are saved as you make them, and Undo takes them back." }),
      ui.tableBody,
      h("div", { class: "ed-actions" }, h("button", { type: "button", class: "ed-button", "data-key": "add", text: "Add a part…", onclick: dialogParts }), h("button", { type: "button", class: "ed-button ed-primary", "data-key": "done", text: "Done", onclick: () => ui.table.close() })));
    ui.table.classList.add("ed-wide");
    paintTable();
  }

  async function dialogChecks() {
    const design = state.current;
    if (!design) return;
    const lib = await library();
    const verdict = state.verdict = D.validate(design, lib.board, lib.parts);
    paintBar();
    const group = (title, items, cls) => h("section", { class: "ed-checks " + cls }, h("h3", { text: `${title} (${items.length})` }),
      items.length ? h("ul", {}, ...items.map((item) => h("li", { text: item.message }))) : h("p", { class: "ed-quiet", text: "None." }));
    const box = dialog("checks", "Check of the design",
      h("p", { class: "ed-verdict " + (verdict.blockers.length ? "ed-b" : "ed-ok"), "data-key": "verdict",
        text: verdict.blockers.length ? `${verdict.blockers.length} thing${verdict.blockers.length === 1 ? "" : "s"} to fix before anything is powered.` : design.components.length ? "The checks found nothing to fix." : "There is nothing to check yet." }),
      group("To fix", verdict.blockers, "ed-g-b"), group("To read", verdict.warnings, "ed-g-w"), group("Notes", verdict.notes, "ed-g-n"),
      h("section", { class: "ed-checks" }, h("h3", { text: "What these checks cover" }),
        h("p", { text: `Checked: ${verdict.checked.join("; ")}.` }), h("p", { text: `Not checked: ${verdict.notChecked.join("; ")}.` }), h("p", { class: "ed-disclaimer", "data-key": "disclaimer", text: verdict.disclaimer })),
      h("div", { class: "ed-actions" }, h("button", { type: "button", class: "ed-button ed-primary", "data-key": "done", text: "Close", onclick: () => box.close() })));
  }

  function dialogNotes() {
    const design = state.current;
    if (!design) return;
    const field = (key, label, control) => h("label", { class: "ed-field" }, h("span", { text: label }), control);
    const name = h("input", { type: "text", maxlength: "80", value: design.name, "data-key": "name" });
    const summary = h("input", { type: "text", maxlength: "300", value: design.summary, "data-key": "summary" });
    const author = h("input", { type: "text", maxlength: "80", value: design.author, "data-key": "author", autocomplete: "name" });
    const notes = h("textarea", { rows: "5", maxlength: String(D.LIMITS.note), "data-key": "notes" });
    notes.value = design.notes;
    const files = h("ul", { class: "ed-list" });
    let sources = D.clone(design.sources);
    const paint = () => {
      files.replaceChildren();
      if (!sources.length) files.append(h("li", { class: "ed-quiet", text: "No file attached." }));
      sources.forEach((source, index) => files.append(h("li", {}, h("span", { class: "ed-pick", text: `${source.path} · ${Math.ceil(source.text.length / 1024)} KB` }),
        h("button", { type: "button", class: "ed-tool ed-danger", "aria-label": `Remove ${source.path}`, "data-tip": "Remove", onclick: () => { sources.splice(index, 1); paint(); } }, icon("remove")))));
    };
    const picker = h("input", { type: "file", multiple: true, accept: ".cpp,.h,.hpp,.c,.ino,.ini,.md,.txt,.yaml,.yml,.json", class: "cs-hidden" });
    const said = h("p", { class: "ed-quiet", role: "status" });
    picker.addEventListener("change", async () => {
      for (const file of picker.files) {
        const path = file.name.replace(/[^A-Za-z0-9_.\-]/g, "_");
        if (file.size > D.LIMITS.source) { said.textContent = `${file.name} is larger than ${D.LIMITS.source / 1024} KB and was not attached.`; continue; }
        if (sources.length >= D.LIMITS.sources) { said.textContent = `A design carries at most ${D.LIMITS.sources} files.`; break; }
        const content = await file.text();
        sources = sources.filter((source) => source.path !== path).concat([{ path, text: content }]);
      }
      picker.value = "";
      paint();
    });
    const box = dialog("notes", "Name, notes and files", field("name", "Name", name), field("summary", "One sentence about it", summary), field("author", "Your name (kept with the design, optional)", author), field("notes", "Notes", notes),
      h("h3", { text: "Your source files (optional)" }),
      h("p", { class: "ed-quiet", text: "Text files that travel with the design and its exports. They are kept as text and never run. Leave passwords and keys out: a project file is meant to be passed on." }),
      files, picker, said,
      h("div", { class: "ed-actions" }, h("button", { type: "button", class: "ed-button", text: "Attach files…", onclick: () => picker.click() }),
        h("button", { type: "button", class: "ed-button", text: "Cancel", onclick: () => box.close() }),
        h("button", { type: "button", class: "ed-button ed-primary", "data-key": "apply", text: "Apply", onclick: () => {
          commit((draft) => { draft.name = name.value.trim() || draft.name; draft.summary = summary.value.trim(); draft.author = author.value.trim(); draft.notes = notes.value; draft.sources = sources; });
          box.close();
        } })));
    paint();
  }

  // ------------------------------------------------------------------------------------------------- export

  function download(name, content, type) {
    const blob = new Blob([content], { type });
    const address = URL.createObjectURL(blob);
    const link = h("a", { href: address, download: name, class: "cs-hidden" });
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(address), 4000);
    state.lastExport = { name, bytes: blob.size, type };
    ui.live.textContent = `${name} was written to your downloads.`;
  }
  function exportFile() {
    const design = state.current;
    if (design) download(`${D.slug(design.name, "design")}.nanokit.json`, D.serialise(design), "application/json");
  }
  async function exportZip() {
    const design = state.current;
    if (!design) return;
    const lib = await library();
    const built = D.project(design, lib.board, lib.parts, { release: release.id || "" });
    const write = () => download(`${built.folder}.zip`, D.zip(built.files, { folder: built.folder }), "application/zip");
    if (built.verdict.blockers.length) {
      confirmBox("Export with things left to fix?", `The checks found ${built.verdict.blockers.length} thing${built.verdict.blockers.length === 1 ? "" : "s"} to fix. The export lists them in its README.md. The starter program switches nothing, but do not power the circuit before they are fixed.`, "Export anyway", write);
    } else write();
  }

  // --------------------------------------------------------------------------------------------- following

  document.addEventListener("cs:view", (event) => { if (event.detail && event.detail.root) attach(event.detail.root); marks(); });
  document.addEventListener("cs:project", (event) => {
    const detail = event.detail || {};
    stopConnecting();
    state.selected = null;
    state.history = [];
    state.future = [];
    const previous = state.current;
    if (previous && state.saved !== "saved" && state.storage !== "none") {       // leaving a design: what it holds goes to storage now
      window.clearTimeout(state.timer);
      storePut(D.sanitise(previous)).then(recoveryClear, () => recoveryWrite(previous));
    }
    if (detail.kind === "local") {
      state.current = state.designs.get(String(detail.path).slice(3)) || null;
      state.official = null;
      state.saved = "saved";
      state.savedAt = null;
      release.release("design");
      if (state.storage === "none") { state.saved = "error"; state.error = "This browser gives the page no storage, so the design only lives until this tab closes. Export it to keep it."; }
      library().then((lib) => { if (state.current) { state.verdict = D.validate(state.current, lib.board, lib.parts); paintBar(); paintHint(); } });
    } else {
      state.current = null;
      state.saved = "saved";
      state.verdict = null;
      state.official = { path: detail.path, id: detail.id, name: detail.name };
      release.release("design");
    }
    paintBar();
    paintHint();
  });
  document.addEventListener("cs:select", (event) => {
    if (!state.current) return;
    const detail = event.detail || {};
    state.selected = detail.kind === "part" && detail.part ? (detail.part.id || null) : null;
    if (!state.connecting) paintHint();
  });
  document.addEventListener("keydown", (event) => {
    if (!state.current || event.defaultPrevented) return;
    const typing = event.target instanceof Element && event.target.closest("input, textarea, select, [contenteditable]");
    if (event.key === "Escape" && state.connecting) { stopConnecting(); paintHint(); return; }
    if (typing || document.querySelector("dialog[open]")) return;
    const key = event.key.toLowerCase();
    if ((event.ctrlKey || event.metaKey) && key === "z") { event.preventDefault(); if (event.shiftKey) redo(); else undo(); }
    else if ((event.ctrlKey || event.metaKey) && key === "y") { event.preventDefault(); redo(); }
    else if ((event.ctrlKey || event.metaKey) && key === "s") { event.preventDefault(); saveNow(); }
  });
  window.addEventListener("beforeunload", (event) => {
    if (state.current && (state.saved === "unsaved" || state.saved === "error")) { recoveryWrite(state.current); event.preventDefault(); event.returnValue = ""; }
  });
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "hidden" && state.current && state.saved === "unsaved") saveNow(); });

  // --------------------------------------------------------------------------------------------------- start

  async function start() {
    buildBar();
    paintBar();
    let stored = [];
    try { state.db = await openDatabase(); stored = await storeAll(); } catch (error) { state.storage = "none"; }
    for (const raw of stored || []) {
      try { const design = D.sanitise(raw); state.designs.set(design.id, design); } catch (error) { /* an entry this version cannot read stays in storage, untouched */ }
    }
    // The last change of a design that had not reached storage when the page went away.
    const recovery = recoveryRead();
    if (recovery && recovery.design) {
      try {
        const design = D.sanitise(recovery.design);
        const kept = state.designs.get(design.id);
        if (!kept || kept.modified < design.modified) {
          state.designs.set(design.id, design);
          let safe = false;
          if (state.storage !== "none") { try { await storePut(design); safe = true; } catch (error) { /* stays in the recovery copy */ } }
          if (safe) recoveryClear();
          release.notice("recovered", `The last changes to "${design.name}" had not been saved when the page closed. They were recovered.`, [{ label: "Dismiss", run: () => release.clearNotice("recovered") }]);
        } else recoveryClear();
      } catch (error) { recoveryClear(); }
    }
    publishList();
    const open = studio.current();
    if (open && open.kind !== "local") state.official = { path: open.path, id: open.id, name: open.name };
    paintBar();
    if (studio.viewRoot) attach(studio.viewRoot());
  }

  window.nanokitEditor = {
    describe,
    state: () => ({ open: state.current ? state.current.id : null, saved: state.saved, error: state.error, storage: state.storage, designs: state.designs.size,
      undo: state.history.length, redo: state.future.length, connecting: state.connecting ? { ...state.connecting } : null,
      blockers: state.verdict ? state.verdict.blockers.length : 0, warnings: state.verdict ? state.verdict.warnings.length : 0, lastExport: state.lastExport || null }),
    design: () => (state.current ? D.clone(state.current) : null),
    busy: () => Boolean(state.connecting),
  };

  start();
})();
