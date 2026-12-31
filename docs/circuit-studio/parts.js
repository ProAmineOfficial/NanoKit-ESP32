// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// NanoKit Circuit Studio - what a part looks like.
//
// Rest the pointer anywhere on a component card (its header, a pin row or the empty space) and the model of
// that part comes out of the card: it floats over the circuit without a backdrop, the wires and pads of the part
// light up, and the picture underneath stays where it is. Pin it to turn it, zoom it or let it move.
//
//   pointer   rest on the card for a moment; move onto the model to keep it; leave both and it goes back
//   touch     tap the card: the preview opens pinned, with a close button
//   keyboard  Tab to a card, Enter or Space; arrow keys turn the model, + and - zoom, Escape closes
//
// The models come from the shared parts library (registry/parts.yaml -> parts.json, tools/parts3d). Each one says
// whether it is an illustration or the model of a real part. A part that is on the NanoKit board itself has no
// model: the preview shows the board and marks the place. One preview is open at a time; a model is fetched when
// it is first needed; nothing is drawn while nothing changes; without WebGL the still picture is shown instead.
// Nothing here touches a board: this file has no access to the board tools and sends no request but for its files.

(() => {
  "use strict";

  const release = window.nanokitRelease;
  const viewerKit = window.nanokitPartsViewer;
  const INTENT_MS = 320;        // how long the pointer must rest on a card
  const LEAVE_MS = 280;         // time to cross from the card to the preview
  const OPEN_MS = 420, CLOSE_MS = 260;
  const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const state = {
    library: null,              // parts.json, by id
    board: null,                // board.json
    loading: null,              // promise of the two files
    failed: false,
    models: new Map(),          // part id -> parsed model (a few are kept)
    open: null,                 // {card, component, section, part, pinned, request}
    timerIn: 0, timerOut: 0, animation: 0, request: 0,
    noWebGL: false,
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
    element.append(...children.filter((child) => child !== null && child !== undefined));
    return element;
  }

  // ---------------------------------------------------------------------------------------------- the data

  function loadLibrary() {
    if (state.loading) return state.loading;
    state.loading = Promise.all([release.getJSON("parts.json"), release.getJSON("board.json")]).then(([parts, board]) => {
      if (release.published && parts.release && parts.release !== release.id) throw Object.assign(new Error("another release"), { kind: "mixed" });
      state.library = new Map((parts.parts || []).map((part) => [part.id, part]));
      state.board = board;
      state.failed = false;
      document.dispatchEvent(new CustomEvent("cs:parts", { detail: { parts: state.library.size } }));
      return state.library;
    }).catch((error) => {
      state.loading = null;                 // the next card tries again
      state.failed = true;
      if (release.published && (error.kind === "missing" || error.kind === "mixed")) release.recover();
      return null;
    });
    return state.loading;
  }

  // Which part a card of the open project shows. The project says it (`parts` in the catalog, or the design).
  function partOf(componentId, node) {
    const current = window.circuitStudio.current();
    if (!current) return null;
    const rows = current.parts || [];
    return rows.find((row) => row.component === componentId && (!node || !row.node || row.node === node))
      || rows.find((row) => row.component === componentId) || null;
  }

  async function loadModel(part) {
    if (state.models.has(part.id)) return state.models.get(part.id);
    const response = await fetch(release.asset(part.asset.model), { cache: release.published ? "default" : "no-cache" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const model = viewerKit.parse(await response.arrayBuffer());
    if (state.models.size >= 12) state.models.delete(state.models.keys().next().value);
    state.models.set(part.id, model);
    return model;
  }

  // ------------------------------------------------------------------------------------------- the preview

  function build() {
    ui.canvas = h("canvas", { class: "pv-canvas", "aria-hidden": "true" });
    ui.image = h("img", { class: "pv-image", alt: "", hidden: true });
    ui.board = h("div", { class: "pv-board", hidden: true });
    ui.note = h("p", { class: "pv-wait", role: "status" });
    ui.stage = h("div", { class: "pv-stage", tabindex: "0", role: "img" }, ui.canvas, ui.image, ui.board, ui.note);
    ui.title = h("strong", { class: "pv-title" });
    ui.badge = h("span", { class: "pv-badge" });
    const tool = (key, label, glyph, action) => h("button", { type: "button", class: "pv-tool", "data-key": key, "aria-label": label, title: label, onclick: action }, icon(glyph));
    ui.pin = tool("pin", "Keep this preview open", "pin", () => setPinned(!state.open.pinned));
    ui.close = tool("close", "Close the preview", "close", () => close({ focusCard: true }));
    ui.left = tool("left", "Turn left", "left", () => ui.viewer && ui.viewer.turn(-0.35, 0));
    ui.right = tool("right", "Turn right", "right", () => ui.viewer && ui.viewer.turn(0.35, 0));
    ui.zoomOut = tool("zoom-out", "Zoom out", "minus", () => ui.viewer && ui.viewer.zoom(1 / 1.25));
    ui.zoomIn = tool("zoom-in", "Zoom in", "plus", () => ui.viewer && ui.viewer.zoom(1.25));
    ui.reset = tool("reset", "Back to the first view", "reset", () => ui.viewer && ui.viewer.reset());
    ui.motion = h("button", { type: "button", class: "pv-motion", "data-key": "motion", "aria-pressed": "false", onclick: () => setMotion(!(ui.viewer && ui.viewer.playing)) });
    ui.controls = h("div", { class: "pv-controls", role: "group", "aria-label": "Turn and zoom the model" }, ui.left, ui.right, ui.zoomOut, ui.zoomIn, ui.reset, ui.motion);
    ui.what = h("p", { class: "pv-what" });
    ui.facts = h("div", { class: "pv-facts" });
    ui.details = h("div", { class: "pv-details" }, ui.controls, ui.what, ui.facts);
    ui.head = h("div", { class: "pv-head" }, h("span", { class: "pv-names" }, ui.title, ui.badge), ui.pin, ui.close);
    ui.root = h("section", { class: "pv-root", hidden: true, role: "dialog", "aria-modal": "false", "aria-label": "Part preview" }, ui.stage, ui.head, ui.details);
    document.body.append(ui.root);

    ui.root.addEventListener("pointerenter", () => window.clearTimeout(state.timerOut));
    ui.root.addEventListener("pointerleave", (event) => { if (event.pointerType !== "touch") scheduleClose(); });
    ui.root.addEventListener("keydown", onKey);
    // Turning the model: drag on the stage. The page does not scroll under a finger that turns a pinned model.
    let drag = null;
    ui.stage.addEventListener("pointerdown", (event) => {
      if (!ui.viewer || !state.open) return;
      drag = { x: event.clientX, y: event.clientY };
      ui.stage.setPointerCapture(event.pointerId);
      if (!state.open.pinned) setPinned(true);
    });
    ui.stage.addEventListener("pointermove", (event) => {
      if (!drag || !ui.viewer) return;
      ui.viewer.turn((event.clientX - drag.x) * 0.012, (event.clientY - drag.y) * 0.012);
      drag = { x: event.clientX, y: event.clientY };
    });
    const drop = () => { drag = null; };
    ui.stage.addEventListener("pointerup", drop);
    ui.stage.addEventListener("pointercancel", drop);
    ui.stage.addEventListener("wheel", (event) => {
      if (!ui.viewer || !state.open || !state.open.pinned) return;   // an unpinned preview never takes the wheel from the page
      event.preventDefault();
      ui.viewer.zoom(event.deltaY < 0 ? 1.12 : 1 / 1.12);
    }, { passive: false });
  }

  function icon(name) {
    const paths = {
      pin: "M9 3h6l-1 6 3 3v2h-5v6l-1 1-1-1v-6H5v-2l3-3z",
      close: "M6 6l12 12M18 6L6 18",
      left: "M14 6l-6 6 6 6M9 12h9",
      right: "M10 6l6 6-6 6M15 12H6",
      minus: "M6 12h12",
      plus: "M6 12h12M12 6v12",
      reset: "M5 12a7 7 0 1 0 2.2-5.1M5 5v4h4",
    };
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", paths[name]);
    svg.append(path);
    return svg;
  }

  function ensureViewer() {
    if (ui.viewer || state.noWebGL) return ui.viewer || null;
    try { ui.viewer = viewerKit.create(ui.canvas); } catch (error) { ui.viewer = null; }
    if (!ui.viewer) { state.noWebGL = true; return null; }
    ui.viewer.onchange = () => { state.noWebGL = true; if (state.open) showStill(state.open.part); };   // the graphics context was lost
    return ui.viewer;
  }

  function showStill(part) {
    ui.canvas.hidden = true;
    ui.board.hidden = true;
    ui.controls.hidden = true;
    ui.image.hidden = false;
    ui.image.alt = `${part.name}: still picture`;
    ui.image.onerror = () => { ui.image.hidden = true; ui.note.textContent = "The picture of this part did not load."; };
    ui.image.src = release.asset(part.asset.preview);
    ui.note.textContent = "";
  }

  // A part that is on the board: the board picture with the place marked, or the Pin when the place is not recorded.
  function showOnBoard(part, wires) {
    ui.canvas.hidden = true;
    ui.image.hidden = true;
    ui.controls.hidden = true;
    ui.board.hidden = false;
    ui.board.replaceChildren();
    const art = state.board.artwork;
    const spot = (art.onboard || {})[part.locate];
    const pin = wires[0] ? wires[0].pin : (state.board.pins.find((item) => item.builtin_led) || {}).pin;
    const pad = pin ? art.pads[String(pin)] : null;
    // What to show: the recorded place, else the pad of the Pin the part is on.
    let box = null, label = "";
    if (Array.isArray(spot) && spot.length === 4) { box = spot; label = "here, under the metal lid of the module"; }
    else if (Array.isArray(spot) && spot.length === 2) { box = [spot[0] - 26, spot[1] - 26, spot[0] + 26, spot[1] + 26]; label = "here on the board"; }
    else if (pad) { box = [pad[0] - 22, pad[1] - 22, pad[0] + 22, pad[1] + 22]; label = `its signal is on ${window.circuitStudio.pinName(pin)}; where the part itself sits on the board is not recorded yet`; }
    const margin = 150;
    const cx = box ? (box[0] + box[2]) / 2 : art.width / 2, cy = box ? (box[1] + box[3]) / 2 : art.height / 3;
    const span = box ? Math.max(box[2] - box[0], box[3] - box[1]) + margin * 2 : art.width;
    const frame = h("div", { class: "pv-frame" });
    const scale = 240 / span;
    const image = h("img", { src: release.asset(art.image), alt: "" });
    image.style.width = `${art.width * scale}px`;
    image.style.left = `${120 - cx * scale}px`;
    image.style.top = `${95 - cy * scale}px`;
    frame.append(image);
    if (box) {
      const mark = h("span", { class: "pv-mark" });
      mark.style.left = `${120 + (box[0] - cx) * scale}px`;
      mark.style.top = `${95 + (box[1] - cy) * scale}px`;
      mark.style.width = `${(box[2] - box[0]) * scale}px`;
      mark.style.height = `${(box[3] - box[1]) * scale}px`;
      frame.append(mark);
    }
    ui.board.append(frame);
    ui.stage.setAttribute("aria-label", `${part.name}: ${label || "on the NanoKit board"}`);
    ui.note.textContent = "";
    return label;
  }

  function fillText(part, row, wires, where) {
    ui.title.textContent = part ? part.name : (state.open.card.dataset.name || state.open.component);
    const count = row && row.quantity > 1 ? ` · ${row.quantity} in this card` : "";
    ui.badge.textContent = !part ? "No picture yet" : part.representation === "onboard" ? "On the NanoKit board"
      : `${part.fidelity === "nominal" ? "Model of the real part" : "Illustrative model"}${count}`;
    ui.badge.title = part && part.verification ? part.verification : "";
    ui.what.textContent = part ? part.what : "";
    ui.facts.replaceChildren();
    if (!part) return;
    if (where) ui.facts.append(h("p", { class: "pv-where", text: `Where: ${where}.` }));
    if (wires.length) {
      const list = h("ul", { class: "pv-wires" });
      for (const wire of wires) list.append(h("li", {}, h("b", { text: wire.label }), ` to ${window.circuitStudio.pinName(wire.pin)}`));
      ui.facts.append(h("p", { class: "pv-label", text: "In this project" }), list);
    }
    for (const caution of part.cautions || []) ui.facts.append(h("p", { class: "pv-caution", text: caution }));
    if (row && row.also && row.also.length) {
      const extras = h("p", { class: "pv-also" }, "This card also needs: ");
      row.also.forEach((id, index) => {
        const extra = state.library.get(id);
        if (index) extras.append(", ");
        extras.append(extra ? h("button", { type: "button", class: "pv-link", text: extra.name, onclick: () => showPart(extra, null, []) }) : id);
      });
      ui.facts.append(extras);
    }
    if (part.representation === "model") {
      ui.facts.append(h("p", { class: "pv-quiet", text: part.verification }));
      if (part.motion) ui.facts.append(h("p", { class: "pv-quiet", text: `Motion: ${part.motion} It is an illustration, not a measurement.` }));
    } else if (part.verification) {
      ui.facts.append(h("p", { class: "pv-quiet", text: part.verification }));
    }
  }

  async function showPart(part, row, wires) {
    const request = ++state.request;
    if (!state.open) return;
    state.open.part = part;
    if (ui.viewer) ui.viewer.play(false);
    ui.motion.hidden = true;
    let where = "";
    if (part && part.representation === "onboard") where = showOnBoard(part, wires);
    fillText(part, row, wires, where);
    if (!part || part.representation === "none") {
      ui.canvas.hidden = true; ui.image.hidden = true; ui.board.hidden = true; ui.controls.hidden = true;
      ui.note.textContent = part ? "This part has no picture." : "No picture has been made for this part yet.";
      return;
    }
    if (part.representation !== "model") return;
    ui.stage.setAttribute("aria-label", `${part.name}: 3D model. Arrow keys turn it, plus and minus zoom.`);
    const viewer = ensureViewer();
    if (!viewer) return showStill(part);
    ui.image.hidden = true; ui.board.hidden = true; ui.canvas.hidden = false; ui.controls.hidden = !state.open.pinned;
    ui.note.textContent = state.models.has(part.id) ? "" : "Loading the model.";
    try {
      const model = await loadModel(part);
      if (request !== state.request || !state.open) return;       // another card, or closed, meanwhile
      viewer.reset();
      viewer.setModel(model);
      ui.note.textContent = "";
      ui.motion.hidden = !model.animations.length;
      setMotion(false);
      runOpening();
    } catch (error) {
      if (request !== state.request || !state.open) return;
      showStill(part);                                            // the model did not arrive: the still picture does the job
    }
  }

  function setMotion(on) {
    if (ui.viewer) ui.viewer.play(on);
    const playing = Boolean(ui.viewer && ui.viewer.playing);
    ui.motion.setAttribute("aria-pressed", String(playing));
    ui.motion.textContent = playing ? "Stop the motion" : "Show it moving";
  }

  function runOpening() {
    window.cancelAnimationFrame(state.animation);
    if (!ui.viewer) return;
    if (reduced()) { ui.viewer.opening(1); return; }
    const started = performance.now();
    const step = (now) => {
      const progress = Math.min(1, (now - started) / OPEN_MS);
      ui.viewer.opening(progress);
      if (progress < 1 && state.open) state.animation = window.requestAnimationFrame(step);
    };
    ui.viewer.opening(0);
    state.animation = window.requestAnimationFrame(step);
  }

  // Beside the card, on the side with more room, inside the window. The origin of the opening movement is the card.
  function place() {
    if (!state.open) return;
    const card = state.open.card.getBoundingClientRect();
    const width = ui.root.offsetWidth, height = ui.root.offsetHeight;
    const gap = 14, edge = 8;
    const roomRight = window.innerWidth - card.right, roomLeft = card.left;
    let left = roomRight >= width + gap || roomRight >= roomLeft ? card.right + gap : card.left - gap - width;
    left = Math.max(edge, Math.min(window.innerWidth - width - edge, left));
    let top = card.top + card.height / 2 - Math.min(height / 2, 130);
    top = Math.max(edge, Math.min(window.innerHeight - height - edge, top));
    ui.root.style.left = `${Math.round(left)}px`;
    ui.root.style.top = `${Math.round(top)}px`;
    const fromX = card.left + card.width / 2 - left, fromY = card.top + card.height / 2 - top;
    ui.root.style.transformOrigin = `${Math.round(fromX)}px ${Math.round(fromY)}px`;
  }

  function setPinned(pinned) {
    if (!state.open) return;
    state.open.pinned = pinned;
    window.clearTimeout(state.timerOut);
    ui.root.classList.toggle("pv-pinned", pinned);
    ui.pin.setAttribute("aria-pressed", String(pinned));
    ui.pin.setAttribute("aria-label", pinned ? "Let this preview close by itself again" : "Keep this preview open");
    ui.pin.title = ui.pin.getAttribute("aria-label");
    ui.controls.hidden = !pinned || ui.canvas.hidden;
    place();
  }

  function open(card, { pinned = false, focus = false } = {}) {
    window.clearTimeout(state.timerIn);
    window.clearTimeout(state.timerOut);
    const sections = [...card.ownerSVGElement.querySelectorAll(".section")];
    const section = Math.max(0, sections.indexOf(card.closest(".section")));
    const node = (card.closest(".section") || {}).dataset ? card.closest(".section").dataset.node : "";
    const component = card.dataset.component;
    if (state.open && state.open.card === card) { if (pinned) setPinned(true); if (focus) ui.stage.focus(); return; }
    if (!ui.root) build();
    state.open = { card, component, section, part: null, pinned };
    const row = partOf(component, node);
    const wires = window.circuitStudio.wires().filter((wire) => wire.part === component && (!node || !wire.board || wire.board === node));
    ui.root.hidden = false;
    ui.root.classList.remove("pv-closing");
    ui.root.classList.toggle("pv-pinned", pinned);
    ui.pin.setAttribute("aria-pressed", String(pinned));
    ui.title.textContent = card.dataset.name || component;
    ui.badge.textContent = "";
    ui.what.textContent = "";
    ui.facts.replaceChildren();
    ui.note.textContent = "Loading.";
    ui.canvas.hidden = true; ui.image.hidden = true; ui.board.hidden = true; ui.controls.hidden = true;
    place();
    if (!reduced()) { ui.root.classList.remove("pv-in"); void ui.root.offsetWidth; }
    ui.root.classList.add("pv-in");
    window.circuitStudio.peek({ id: component, section });
    card.setAttribute("aria-expanded", "true");
    loadLibrary().then((library) => {
      if (!state.open || state.open.card !== card) return;
      if (!library) { ui.note.textContent = "The parts library did not load. Move away and back to try again."; return; }
      const part = row && row.part ? library.get(row.part) || null : null;
      showPart(part, row, wires).then(() => { place(); if (focus) ui.stage.focus(); });
    });
    if (focus) ui.stage.focus();
  }

  function close({ focusCard = false } = {}) {
    window.clearTimeout(state.timerIn);
    window.clearTimeout(state.timerOut);
    window.cancelAnimationFrame(state.animation);
    if (!state.open) return;
    const closing = state.open;
    state.open = null;
    state.request += 1;                               // a model that is still on its way is dropped when it arrives
    closing.card.removeAttribute("aria-expanded");
    window.circuitStudio.peek(null);
    if (ui.viewer) ui.viewer.play(false);
    const finish = () => {
      if (state.open) return;                         // another card opened meanwhile
      ui.root.hidden = true;
      ui.root.classList.remove("pv-in", "pv-closing", "pv-pinned");
      if (ui.viewer) { ui.viewer.setModel(null); ui.viewer.stop(); }
    };
    if (reduced()) finish();
    else { ui.root.classList.add("pv-closing"); ui.root.classList.remove("pv-in"); window.setTimeout(finish, CLOSE_MS); }
    if (focusCard && closing.card.isConnected) closing.card.focus();
  }

  function scheduleClose() {
    window.clearTimeout(state.timerOut);
    if (!state.open || state.open.pinned) return;
    state.timerOut = window.setTimeout(() => { if (state.open && !state.open.pinned) close(); }, LEAVE_MS);
  }

  function onKey(event) {
    if (!state.open) return;
    if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); close({ focusCard: true }); return; }
    if (!ui.viewer || event.target !== ui.stage) return;
    const turns = { ArrowLeft: [-0.2, 0], ArrowRight: [0.2, 0], ArrowUp: [0, -0.15], ArrowDown: [0, 0.15] };
    if (turns[event.key]) { event.preventDefault(); event.stopPropagation(); ui.viewer.turn(...turns[event.key]); }
    else if (event.key === "+" || event.key === "=") { event.preventDefault(); ui.viewer.zoom(1.25); }
    else if (event.key === "-") { event.preventDefault(); ui.viewer.zoom(1 / 1.25); }
    else if (event.key === "0") { event.preventDefault(); ui.viewer.reset(); }
  }

  // ----------------------------------------------------------------------------------------- the circuit

  // A terminal row of a design is for wiring (editor.js), so it opens nothing; nor does anything open while a wire is drawn.
  let wiring = false;
  document.addEventListener("cs:editing", (event) => { wiring = Boolean(event.detail && event.detail.active); if (wiring) { window.clearTimeout(state.timerIn); if (state.open && !state.open.pinned) close(); } });
  const cardOf = (target) => (!wiring && target instanceof Element && !target.closest(".row[data-terminal]") ? target.closest(".card[data-component]") : null);

  function attach(root) {
    if (root.pvAttached) return;
    root.pvAttached = true;
    root.addEventListener("pointerover", (event) => {
      if (event.pointerType === "touch") return;
      const card = cardOf(event.target);
      if (!card) return;
      window.clearTimeout(state.timerOut);
      if (state.open && state.open.card === card) return;
      if (state.open && state.open.pinned) return;                 // a pinned preview stays until it is closed
      window.clearTimeout(state.timerIn);
      state.timerIn = window.setTimeout(() => open(card), INTENT_MS);
    });
    root.addEventListener("pointerout", (event) => {
      const card = cardOf(event.target);
      if (!card || (event.relatedTarget instanceof Node && card.contains(event.relatedTarget))) return;
      window.clearTimeout(state.timerIn);
      if (state.open && state.open.card === card) scheduleClose();
    });
    root.addEventListener("pointerup", (event) => {
      if (event.pointerType !== "touch") return;
      const card = cardOf(event.target);
      if (card) open(card, { pinned: true });                      // a tap: no hover to keep it open, so it opens pinned
    });
    root.addEventListener("keydown", (event) => {
      const card = cardOf(event.target);
      if (!card) return;
      if (event.key === "Enter" || event.key === " ") open(card, { pinned: true, focus: true });
      else if (event.key === "Escape" && state.open) { event.stopPropagation(); close({ focusCard: true }); }
    });
  }

  // Takes the preview away at once, without the closing movement: its card no longer exists.
  function drop() {
    window.cancelAnimationFrame(state.animation);
    state.open = null;
    state.request += 1;
    window.circuitStudio.peek(null);
    if (!ui.root) return;
    ui.root.hidden = true;
    ui.root.classList.remove("pv-in", "pv-closing", "pv-pinned");
    if (ui.viewer) { ui.viewer.setModel(null); ui.viewer.stop(); }
  }

  document.addEventListener("cs:view", (event) => {
    window.clearTimeout(state.timerIn);
    // A new picture replaced the old one: the card the preview belonged to is gone, and so is any model on its way.
    if (state.open && !state.open.card.isConnected) drop();
    if (event.detail && event.detail.root) attach(event.detail.root);
  });
  document.addEventListener("cs:project", () => { window.clearTimeout(state.timerIn); if (state.open) { state.open.pinned = false; close(); } });
  document.addEventListener("keydown", (event) => { if (event.key === "Escape" && state.open && !event.defaultPrevented) close({ focusCard: ui.root.contains(document.activeElement) }); });
  document.addEventListener("pointerdown", (event) => {
    // A click outside a pinned preview and outside its card closes it.
    if (!state.open || !state.open.pinned || ui.root.contains(event.target)) return;
    const path = event.composedPath ? event.composedPath() : [];
    if (path.includes(state.open.card)) return;
    close();
  }, true);
  window.addEventListener("resize", () => { if (state.open) place(); });
  window.addEventListener("scroll", () => { if (!state.open) return; if (state.open.pinned) place(); else close(); }, true);

  if (window.circuitStudio && window.circuitStudio.viewRoot) attach(window.circuitStudio.viewRoot());

  // For the editor (the library and the board) and for the browser tests (what is open and whether anything runs).
  window.nanokitParts = {
    library: () => loadLibrary().then(() => ({ parts: state.library, board: state.board })),
    state: () => ({
      open: state.open ? { component: state.open.component, part: state.open.part ? state.open.part.id : null, pinned: state.open.pinned } : null,
      mode: !state.open ? "closed" : !ui.canvas.hidden ? "model" : !ui.image.hidden ? "picture" : !ui.board.hidden ? "board" : "text",
      drawing: Boolean(ui.viewer && ui.viewer.running), playing: Boolean(ui.viewer && ui.viewer.playing),
      view: ui.viewer ? ui.viewer.view() : null, models: state.models.size, webgl: !state.noWebGL,
    }),
    close,
  };
})();
