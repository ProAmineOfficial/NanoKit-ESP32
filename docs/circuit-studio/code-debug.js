// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// NanoKit Circuit Studio - Code panel, Guided Debug and Live Trace.
//
// The panel shows the real firmware source of the open project next to its circuit and links the two in both
// directions: select a part, a wire or a pad and the lines that use it are marked; select a marked line and its
// part and wires light up. The data comes from tools/source_index.py (code/<project>/code.json).
//
// Three rules keep this panel honest. They are checked by the browser test of the repository tools.
//   1. This file never opens, reads or writes a serial port and never sends a request to a board. Live Trace
//      receives the lines that the Serial monitor of board-tools.js already reads. Nothing here can move an actuator.
//   2. Guided Debug replays a written scenario on the real source with illustrative values. It does not execute
//      the firmware, and it says so wherever a value is shown. "Back" shows the previous step again; it undoes nothing.
//   3. Live Trace shows what the firmware reported, with the time this computer received it. A report is not
//      physical feedback, and a line of source is named only when the program on the board is known to be this build.
// Breakpoints, stepping and watching variables inside the processor need a debug probe and are not offered here.

(() => {
  "use strict";

  const root = document.getElementById("cd-root");
  const split = document.getElementById("cs-split");
  const codeButton = document.getElementById("cs-code");
  if (!root || !split || !window.circuitStudio) return;

  const REPOSITORY = "https://github.com/ProAmineOfficial/NanoKit-ESP32";
  const HARDWARE_DEBUG_GUIDE = `${REPOSITORY}/blob/main/docs/software/hardware-debugging.md`;
  const PLAY_INTERVAL_MS = 2800;
  const LIVE_EVENTS = 400;                       // events kept; older ones leave the list
  const KEYWORDS = new Set(("alignas auto bool break case catch char class const constexpr continue default delete do double else enum "
    + "explicit extern false float for friend if inline int long namespace new noexcept nullptr operator private protected public return "
    + "short signed sizeof static static_cast struct switch template this throw true try typedef typename union unsigned using virtual void "
    + "volatile while uint8_t uint16_t uint32_t uint64_t int8_t int16_t int32_t int64_t size_t String").split(" "));
  const STATUS_WORDS = { confirmed: "confirmed", proposed: "proposed, not tested on the bench", blocked: "blocked, not decided" };
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const state = {
    index: undefined,        // code/index.json; null when this copy of the Studio has none
    data: null,              // code.json of the open project
    project: null,           // {path, name}
    request: 0,
    open: false,
    tab: "source",           // source | guided | live
    view: "code",            // which panel a narrow screen shows: circuit | code | trace
    target: 0, file: 0,
    lines: [],               // <li> of the listing, index = line - 1
    focus: null,             // {link} chosen in the listing, or null
    selection: null,         // last selection announced by the circuit
    scenario: 0, step: -1, timer: 0, stops: new Set(), answers: new Map(),
    live: { monitor: "closed", build: null, events: [], other: 0, paused: null, chosen: null, rules: [] },
  };
  const ui = {};

  function h(tag, properties = {}, ...children) {
    const element = document.createElement(tag);
    for (const [key, value] of Object.entries(properties)) {
      if (value === undefined || value === null || value === false) continue;
      if (key === "class") element.className = value;
      else if (key === "text") element.textContent = value;
      else if (key.startsWith("on")) element.addEventListener(key.slice(2), value);
      else if (key in element && typeof value !== "string") element[key] = value;
      else element.setAttribute(key, value === true ? "" : value);
    }
    element.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
    return element;
  }

  // A pane is drawn again whenever its content changes. The control that had the focus is found again by its
  // data-key, so a keyboard user who presses "Next event" stays on "Next event".
  function redraw(pane, draw, fallback = []) {
    const active = document.activeElement;
    const key = active instanceof HTMLElement && pane.contains(active) ? active.dataset.key || "" : null;
    pane.replaceChildren();
    draw();
    if (key === null) return;
    for (const wanted of [key, ...fallback]) {
      const again = wanted && [...pane.querySelectorAll("[data-key]")].find((element) => element.dataset.key === wanted && !element.disabled);
      if (again) { again.focus({ preventScroll: true }); return; }
    }
  }

  // ------------------------------------------------------------------------------------------ source text

  // Colours C++ just enough to read it: comments, strings, numbers, keywords, preprocessor. Text nodes only.
  function paint(line, inBlock) {
    const parts = [];
    let rest = line;
    const push = (kind, text) => { if (text) parts.push(kind ? h("span", { class: `cd-${kind}`, text }) : document.createTextNode(text)); };
    while (rest) {
      if (inBlock) {
        const end = rest.indexOf("*/");
        if (end < 0) { push("comment", rest); rest = ""; break; }
        push("comment", rest.slice(0, end + 2));
        rest = rest.slice(end + 2);
        inBlock = false;
        continue;
      }
      const match = /(\/\/.*$)|(\/\*)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(^\s*#\s*\w+)|\b(0[xX][0-9a-fA-F]+|\d[\d.]*[fFuUlL]*)\b|\b([A-Za-z_]\w*)\b/.exec(rest);
      if (!match) { push("", rest); break; }
      push("", rest.slice(0, match.index));
      const text = match[0];
      if (match[1]) push("comment", text);
      else if (match[2]) { inBlock = true; rest = rest.slice(match.index); continue; }
      else if (match[3]) push("string", text);
      else if (match[4]) push("macro", text);
      else if (match[5]) push("number", text);
      else push(KEYWORDS.has(text) ? "keyword" : /^[A-Z][A-Z0-9_]{2,}$/.test(text) ? "constant" : "", text);
      rest = rest.slice(match.index + text.length);
    }
    return { parts, inBlock };
  }

  const currentTarget = () => (state.data ? state.data.targets[state.target] : null);
  const currentFile = () => { const target = currentTarget(); return target ? target.files[state.file] : null; };
  const pinName = (number) => window.circuitStudio.pinName(number);

  function linksAt(line) {
    const target = currentTarget();
    const file = currentFile();
    if (!target || !file) return [];
    return state.data.links.filter((link) => link.target === target.id
      && link.places.some((place) => place.file === file.path && line >= place.line && line <= place.end));
  }

  function renderSource() {
    const file = currentFile();
    ui.lines.replaceChildren();
    state.lines = [];
    if (!file) return;
    let inBlock = false;
    const fragment = document.createDocumentFragment();
    file.text.replace(/\n$/, "").split("\n").forEach((text, index) => {
      const number = index + 1;
      const painted = paint(text, inBlock);
      inBlock = painted.inBlock;
      const linked = linksAt(number);
      const gutter = linked.length
        ? h("button", { type: "button", class: "cd-no", text: String(number), "aria-label": `Line ${number}: ${linked.map((link) => link.title).join("; ")}. Show in the circuit.` })
        : h("span", { class: "cd-no", text: String(number), "aria-hidden": "true" });
      const item = h("li", { class: linked.length ? "cd-line cd-linked" : "cd-line", "data-line": String(number) }, gutter, h("code", {}, ...painted.parts));
      if (linked.length) item.addEventListener("click", () => chooseLine(number));
      state.lines.push(item);
      fragment.append(item);
    });
    ui.lines.append(fragment);
    ui.listing.setAttribute("aria-label", `Source of ${file.path}, read-only`);
    markLines();
  }

  function openPlace(targetId, place, { quiet } = {}) {
    const targetIndex = state.data.targets.findIndex((target) => target.id === targetId);
    if (targetIndex < 0) return;
    const fileIndex = state.data.targets[targetIndex].files.findIndex((file) => file.path === place.file);
    if (fileIndex < 0) return;
    if (targetIndex !== state.target || fileIndex !== state.file) {
      state.target = targetIndex;
      state.file = fileIndex;
      renderPickers();
      renderSource();
    }
    const item = state.lines[place.line - 1];
    // Only the listing scrolls: scrollIntoView would also move the page under the visitor's hands.
    if (item && !quiet) {
      const top = Math.max(0, item.offsetTop - ui.listing.clientHeight / 2 + ((place.end - place.line + 1) * item.offsetHeight) / 2);
      // A short move glides so the eye can follow it; a jump to another function is shown at once.
      const far = Math.abs(top - ui.listing.scrollTop) > ui.listing.clientHeight * 1.5;
      ui.listing.scrollTo({ top, behavior: reducedMotion || far ? "auto" : "smooth" });
    }
  }

  // Which lines carry a mark right now: the guided step or a chosen live event (now), the chosen line and the
  // lines of the circuit selection (related), and the stops of the guided playback.
  function markLines() {
    const target = currentTarget();
    const file = currentFile();
    if (!target || !file) return;
    const now = new Set();
    const related = new Set();
    const range = (set, place) => { for (let line = place.line; line <= place.end; line += 1) set.add(line); };
    const mine = (targetId, place) => targetId === target.id && place.file === file.path;
    const step = currentStep();
    if (state.tab === "guided" && step) {
      const anchor = state.data.anchors[step.at];
      if (mine(anchor.target, anchor)) range(now, anchor);
    } else if (state.tab === "live" && state.live.chosen && state.live.chosen.shown) {
      const anchor = state.data.anchors[state.live.chosen.anchor];
      if (anchor && mine(anchor.target, anchor)) range(now, anchor);
    } else if (state.focus) {
      for (const place of state.focus.link.places) if (mine(state.focus.link.target, place)) range(now, place);
    }
    for (const link of selectionLinks()) for (const place of link.places) if (mine(link.target, place)) range(related, place);
    const stops = new Set();
    if (state.tab === "guided") {
      const scenario = currentScenario();
      if (scenario) for (const index of state.stops) {
        const anchor = state.data.anchors[scenario.steps[index].at];
        if (anchor && mine(anchor.target, anchor)) stops.add(anchor.line);
      }
    }
    state.lines.forEach((item, index) => {
      const line = index + 1;
      item.classList.toggle("cd-now", now.has(line));
      item.classList.toggle("cd-rel", related.has(line) && !now.has(line));
      item.classList.toggle("cd-stop", stops.has(line));
    });
  }

  // ------------------------------------------------------------------------- code to circuit, circuit to code

  function chooseLine(number) {
    stopPlaying();
    const links = linksAt(number);
    if (!links.length) return;
    // Several links on one line (a table that names four pins): each click moves to the next one.
    const position = state.focus && state.focus.line === number ? (links.indexOf(state.focus.link) + 1) % links.length : 0;
    state.focus = { line: number, link: links[position], count: links.length };
    if (state.tab !== "source") setTab("source");
    window.circuitStudio.highlight(links[position].parts, links[position].title);
    markLines();
    renderSourcePane();
  }

  function selectionLinks(selection = state.selection) {
    if (!selection || !state.data || selection.origin === "code") return [];
    const matches = (link) => link.parts.some((part) => {
      if (selection.kind === "part") return part.component === selection.part.id && (!selection.part.board || !part.target || part.target === selection.part.board);
      return selection.wires.some((wire) => (!wire.board || !part.target || wire.board === part.target)
        && ((part.gpio !== null && part.gpio !== undefined && wire.gpio === part.gpio)
          || (part.component === wire.part && (part.pin === null || part.pin === wire.label))));
    });
    return state.data.links.filter(matches);
  }

  function placeButton(link, place) {
    const label = `${place.file}:${place.line}${place.end > place.line ? `-${place.end}` : ""}`;
    return h("button", { type: "button", class: "cd-place", text: label, "data-key": `place:${link.id}:${place.file}:${place.line}`, title: place.role === "definition" ? "Where the constant is defined" : "",
      onclick: () => { setOpen(true); openPlace(link.target, place); state.focus = { line: place.line, link, count: 1 }; setTab("source"); markLines(); renderSourcePane(); } },
      place.role === "definition" ? h("small", { text: " defined" }) : null);
  }

  function linkBlock(link) {
    const block = h("div", { class: "cd-link" }, h("h4", { text: link.title }));
    if (link.symbol) {
      const where = link.board_pin ? `${pinName(link.board_pin)}` : `GPIO${link.gpio}`;
      block.append(h("p", { class: "cd-quiet" }, h("code", { text: link.symbol }), ` is ${where}. Wiring status: ${STATUS_WORDS[link.status] || link.status}.`));
      if (link.note) block.append(h("p", { class: "cd-quiet", text: link.note }));
    }
    const places = h("div", { class: "cd-places" });
    for (const place of link.places) places.append(placeButton(link, place));
    block.append(places);
    return block;
  }

  function renderSourcePane() { redraw(ui.panes.source, drawSourcePane); }
  function drawSourcePane() {
    const pane = ui.panes.source;
    if (!state.data) return;
    if (state.focus) {
      pane.append(h("h3", { text: "This line in the circuit" }), linkBlock(state.focus.link));
      if (state.focus.count > 1) pane.append(h("p", { class: "cd-quiet", text: `This line belongs to ${state.focus.count} connections. Select it again for the next one.` }));
    }
    const fromCircuit = selectionLinks();
    if (fromCircuit.length) {
      pane.append(h("h3", { text: "The selection in the code" }));
      for (const link of fromCircuit) pane.append(linkBlock(link));
    } else if (!state.focus) {
      const linked = state.data.links.length;
      pane.append(h("p", { class: "cd-quiet", text: linked
        ? "Select a part, a wire or a pad in the circuit to see the lines that use it. Or select a line with a dot: its part and wires light up."
        : "This project's manifest names no firmware constant for its pins, so no line is linked yet." }));
    }
    const target = currentTarget();
    pane.append(h("p", { class: "cd-note" }, "Read-only. This is the source the published firmware was built from; a change typed in a browser would not reach the board. ",
      h("a", { href: `${REPOSITORY}/tree/main/${target.root}`, target: "_blank", rel: "noreferrer", text: "Open the folder on GitHub" }),
      " or open it in PlatformIO to change and build it."));
    const debug = state.data.hardware_debug;
    const conflicts = (debug.conflicts && debug.conflicts[target.id]) || [];
    const pins = Object.entries(debug.jtag_pins).map(([gpio, name]) => `${gpio} (${name})`).join(", ");
    pane.append(h("details", { class: "cd-hardware" }, h("summary", { text: "Breakpoints and stepping" }),
      h("p", { text: "Stopping the processor at a line, stepping and watching variables need a JTAG probe and PlatformIO on a computer. The USB port of the board is a serial link and cannot do that, so Circuit Studio does not offer these controls." }),
      h("p", { text: `JTAG pins of the ESP32: ${pins}.` }),
      conflicts.length
        ? h("ul", {}, ...conflicts.map((text) => h("li", { text })))
        : h("p", { text: "This project's wiring leaves the four JTAG pins free. That is a statement about the manifest; no debug session was tested." }),
      h("p", {}, h("a", { href: HARDWARE_DEBUG_GUIDE, target: "_blank", rel: "noreferrer", text: "Hardware debugging with PlatformIO" }))));
  }

  // The "Selection" panel of the Studio names the constant of the selected pin and jumps into the code.
  function decorateDetail(selection) {
    const detail = document.getElementById("cs-detail");
    if (!detail || !state.data || !selection || selection.origin === "code") return;
    const links = selectionLinks(selection);
    if (!links.length) return;
    const box = h("div", { class: "cd-in-code" }, h("p", { class: "cs-quiet", text: "In the code:" }));
    for (const link of links.slice(0, 6)) {
      const first = link.places.find((place) => place.role !== "definition") || link.places[0];
      box.append(h("p", {}, link.symbol ? h("code", { text: link.symbol }) : h("span", { text: link.title }), " ", placeButton(link, first)));
    }
    detail.append(box);
  }

  // -------------------------------------------------------------------------------------------- guided debug

  const currentScenario = () => (state.data && state.data.scenarios[state.scenario]) || null;
  const currentStep = () => { const scenario = currentScenario(); return scenario && state.step >= 0 ? scenario.steps[state.step] : null; };

  function stopPlaying() {
    if (!state.timer) return;
    window.clearInterval(state.timer);
    state.timer = 0;
    if (ui.play) { ui.play.textContent = "Play"; ui.play.setAttribute("aria-pressed", "false"); }
    announce();
  }

  // The one timer of a lesson. The Play button of the panel and the six controls above the dock both start and
  // stop this one, so the two can never disagree about where the lesson is.
  function startPlaying() {
    const scenario = currentScenario();
    if (!scenario) return;
    stopPlaying();
    state.ended = false;
    showStep(state.step >= scenario.steps.length - 1 ? 0 : state.step + 1);
    if (ui.play) { ui.play.textContent = "Pause"; ui.play.setAttribute("aria-pressed", "true"); }
    state.timer = window.setInterval(() => {
      const step = currentStep();
      const waiting = step && step.ask && !state.answers.has(`${state.scenario}:${state.step}`);
      if (state.step >= scenario.steps.length - 1) { state.ended = true; stopPlaying(); }
      else if (state.stops.has(state.step) || waiting) stopPlaying();
      else showStep(state.step + 1);
    }, PLAY_INTERVAL_MS);
    announce();
  }

  // Where the lesson is, in the words the dock shows. `available: false` comes with the reason, so the dock can
  // explain instead of offering controls that would play nothing.
  function guidedState() {
    const scenario = currentScenario();
    if (!scenario) {
      const local = Boolean(state.project && state.project.kind === "local");
      return { available: false, reason: local ? "design" : !state.project ? "no-project" : state.index === null ? "no-index" : state.data ? "no-lesson" : state.failed ? "failed" : "loading",
        project: state.project ? state.project.name : "" };
    }
    const last = scenario.steps.length - 1;
    const playing = Boolean(state.timer);
    const step = currentStep();
    return { available: true, project: state.project.name, lesson: scenario.title, lessons: state.data.scenarios.length, step: state.step, steps: scenario.steps.length, playing,
      phase: playing ? "playing" : state.step < 0 ? "ready" : state.ended && state.step === last ? "finished" : "paused",
      event: step ? state.data.anchors[step.at].title : "",
      can: { restart: true, previous: state.step > 0, play: !playing, pause: playing, next: state.step < last, stop: playing || state.step >= 0 } };
  }

  // The six actions of a lesson. They move through the events of a written scenario and nothing else: this module
  // has no way to a port or a board, so no action here can reset a board, write to it or start an upload.
  function control(action) {
    const scenario = currentScenario();
    if (!scenario) return guidedState();
    const can = guidedState().can;
    if (action === "restart") { stopPlaying(); state.step = -1; startPlaying(); }               // back to the first event, and play
    else if (action === "previous" && can.previous) { stopPlaying(); state.ended = false; showStep(state.step - 1); }
    else if (action === "play" && can.play) startPlaying();
    else if (action === "pause" && can.pause) stopPlaying();                                       // freezes; what is lit stays lit
    else if (action === "next" && can.next) { stopPlaying(); state.ended = false; showStep(state.step + 1); }
    else if (action === "stop" && can.stop) { stopPlaying(); state.ended = false; showStep(-1); }  // ends the replay and clears what the lesson lit
    return guidedState();
  }

  function showStep(index) {
    const scenario = currentScenario();
    if (!scenario) return;
    state.step = Math.max(-1, Math.min(scenario.steps.length - 1, index));
    state.focus = null;
    paintMini();
    const step = currentStep();
    if (step) {
      const anchor = state.data.anchors[step.at];
      openPlace(anchor.target, anchor);
      window.circuitStudio.highlight(step.parts, anchor.title);
    } else {
      window.circuitStudio.clear();
    }
    markLines();
    renderGuidedPane();
    announce();
  }

  // On a narrow screen only one of circuit, code and steps is visible. This bar stays above all three while a
  // guided scenario is open, so the step is never lost when the visitor switches to the circuit and back.
  function paintMini() {
    const scenario = currentScenario();
    const show = Boolean(state.open && state.tab === "guided" && scenario);
    ui.mini.hidden = !show;
    if (!show) return;
    const step = currentStep();
    ui.miniText.textContent = step ? `Event ${state.step + 1} of ${scenario.steps.length}: ${state.data.anchors[step.at].title}` : `${scenario.title}: not started`;
    ui.miniPrevious.disabled = state.step <= 0;
    ui.miniNext.disabled = state.step >= scenario.steps.length - 1;
  }

  function valueText(value) { return typeof value === "boolean" ? (value ? "true" : "false") : String(value); }

  function renderGuidedPane() { redraw(ui.panes.guided, drawGuidedPane, ["previous", "next"]); }
  function drawGuidedPane() {
    const pane = ui.panes.guided;
    if (!state.data) return;
    const scenarios = state.data.scenarios;
    if (!scenarios.length) {
      pane.append(h("p", { class: "cd-quiet", text: "No guided scenario has been written for this project yet. The Source tab still links every pin constant to its part." }));
      return;
    }
    const scenario = currentScenario();
    const step = currentStep();
    const picker = h("select", { id: "cd-scenario", "data-key": "scenario", onchange: (event) => { stopPlaying(); state.scenario = Number(event.target.value); state.stops.clear(); showStep(-1); } },
      ...scenarios.map((item, index) => h("option", { value: String(index), text: item.title, selected: index === state.scenario })));
    pane.append(h("label", { class: "cd-field" }, h("span", { text: "Scenario" }), picker));

    ui.play = h("button", { type: "button", "data-key": "play", text: state.timer ? "Pause" : "Play", "aria-pressed": String(Boolean(state.timer)), onclick: () => (state.timer ? stopPlaying() : startPlaying()) });
    const last = scenario.steps.length - 1;
    pane.append(h("div", { class: "cd-controls", role: "group", "aria-label": "Step through the scenario" },
      h("button", { type: "button", "data-key": "restart", text: "Restart", disabled: state.step < 0, onclick: () => { stopPlaying(); showStep(-1); } }),
      h("button", { type: "button", "data-key": "previous", text: "Previous event", disabled: state.step <= 0, onclick: () => { stopPlaying(); showStep(state.step - 1); } }),
      h("button", { type: "button", "data-key": "next", class: "cd-primary", text: state.step < 0 ? "First event" : "Next event", disabled: state.step >= last, onclick: () => { stopPlaying(); showStep(state.step + 1); } }),
      ui.play));
    pane.append(h("p", { class: "cd-badge", text: "Illustrative values on the real source. The firmware is not running here and nothing was measured." }));

    if (!step) {
      pane.append(h("h3", { text: scenario.title }), h("p", { text: scenario.summary }), h("p", { class: "cd-quiet", text: `Start: ${scenario.start}` }));
      pane.append(exportButton("Export this walkthrough", () => exportGuided(scenario)));
      return;
    }
    const anchor = state.data.anchors[step.at];
    pane.append(h("p", { class: "cd-count", text: `Event ${state.step + 1} of ${scenario.steps.length}` }),
      h("h3", { text: anchor.title }),
      h("p", { class: "cd-where" }, h("code", { text: `${anchor.file}:${anchor.line}${anchor.end > anchor.line ? `-${anchor.end}` : ""}` })),
      h("p", { class: "cd-say", "aria-live": "polite", text: step.say }));

    if (step.ask) {
      const key = `${state.scenario}:${state.step}`;
      const given = state.answers.get(key);
      const question = h("fieldset", { class: "cd-ask" }, h("legend", { text: step.ask.question }));
      step.ask.options.forEach((option, index) => {
        const chosen = given === index;
        question.append(h("button", { type: "button", "data-key": `answer:${index}`, text: option, "aria-pressed": String(chosen),
          class: given === undefined ? "" : index === step.ask.answer ? "cd-right" : chosen ? "cd-wrong" : "",
          onclick: () => { state.answers.set(key, index); renderGuidedPane(); } }));
      });
      if (given !== undefined) question.append(h("p", { class: "cd-why", text: `${given === step.ask.answer ? "Yes." : "Not quite."} ${step.ask.why}` }));
      pane.append(question);
    }

    for (const signal of step.signals) {
      pane.append(h("p", { class: "cd-signal" }, h("b", { text: signal.level }), ` on ${signal.pin || signal.component}`,
        signal.gpio !== null && signal.gpio !== undefined ? ` (GPIO${signal.gpio})` : "", " - written by the firmware in this scenario, not measured."));
    }

    const names = Object.keys(step.values);
    if (names.length) {
      const table = h("table", { class: "cd-values" }, h("caption", { text: "Values at this step (illustrative)" }),
        h("thead", {}, h("tr", {}, h("th", { scope: "col", text: "Name" }), h("th", { scope: "col", text: "Value" }), h("th", { scope: "col", text: "Meaning" }))));
      const body = h("tbody");
      for (const name of names) {
        const info = state.data.variables[name] || { unit: "", note: "" };
        const changed = step.changed.includes(name);
        body.append(h("tr", { class: changed ? "cd-changed" : "" }, h("th", { scope: "row", text: name }),
          h("td", {}, valueText(step.values[name]), info.unit ? h("small", { text: ` ${info.unit}` }) : null, changed ? h("span", { class: "cd-hidden", text: " (changed at this step)" }) : null),
          h("td", { text: info.note })));
      }
      table.append(body);
      pane.append(table);
    }

    const stop = h("input", { type: "checkbox", "data-key": "stop", checked: state.stops.has(state.step), onchange: (event) => { if (event.target.checked) state.stops.add(state.step); else state.stops.delete(state.step); markLines(); } });
    pane.append(h("label", { class: "cd-check" }, stop, h("span", { text: "Stop at this event when playing" })));
    if (state.step === last && scenario.outcome) pane.append(h("p", { class: "cd-outcome" }, h("b", { text: "Outcome. " }), scenario.outcome));
    pane.append(exportButton("Export this walkthrough", () => exportGuided(scenario)));
  }

  // ---------------------------------------------------------------------------------------------- live trace

  const clock = (time) => { const date = new Date(time); return `${date.toLocaleTimeString([], { hour12: false })}.${String(date.getMilliseconds()).padStart(3, "0")}`; };
  const fill = (template, groups) => template.replace(/\{(\w+)\}/g, (whole, name) => (groups[name] === undefined ? "" : groups[name]));
  // "known": this page uploaded this project in this session and the published source belongs to the same commit.
  // "mismatch": it uploaded the project, but the source shown here is from another commit. "unknown": anything else.
  function buildState() {
    const build = state.live.build;
    if (!build || !state.project || build.project !== state.project.path) return "unknown";
    const shown = state.data && state.data.revision.commit;
    if (!shown || !build.commit) return "unknown";
    return shown === build.commit ? "known" : "mismatch";
  }
  const buildKnown = () => buildState() === "known";
  const RESET_LINE = /^rst:0x[0-9a-f]+ \((\w+)\)/i;        // first line the ESP32 ROM prints after every reset

  function addEvent(event) {
    const live = state.live;
    live.events.push(event);
    if (live.events.length > LIVE_EVENTS) live.events.splice(0, live.events.length - LIVE_EVENTS);
    if (!live.paused && state.open && state.tab === "live") renderLivePane();
    else if (live.paused && ui.liveReturn) ui.liveReturn.textContent = returnLabel();     // the list is held; only the count moves
  }

  function marker(text) { addEvent({ kind: "marker", received: Date.now(), title: text, text: "", line: "" }); }

  function onLine(detail) {
    if (!state.data || !detail || typeof detail.line !== "string") return;
    const line = detail.line.replace(/\s+$/, "");
    if (!line) return;
    const reset = RESET_LINE.exec(line);
    if (reset) return marker(`The board restarted (${reset[1]}). Values of the program start again.`);
    for (const rule of state.live.rules) {
      const match = rule.expression.exec(line);
      if (!match) continue;
      const groups = match.groups || {};
      let parts = [];
      if (rule.part) {
        const byName = rule.part.by ? rule.part.pins[groups[rule.part.by]] : null;
        parts = [byName || { component: rule.part.component, pin: null, gpio: null, target: rule.part.target }];
      }
      addEvent({ kind: "report", received: detail.received || Date.now(), rule: rule.id, title: rule.title, text: fill(rule.text, groups),
        stateText: rule.state ? groups[rule.state] || "" : "", evidence: rule.evidence, anchor: rule.anchor || null, parts, line, partial: Boolean(detail.partial) });
      return;
    }
    state.live.other += 1;
    if (!state.live.paused && state.open && state.tab === "live") ui.liveOther.textContent = otherText();
  }

  const otherText = () => (state.live.other ? `${state.live.other} other line${state.live.other === 1 ? "" : "s"} arrived that this project's trace rules do not describe. They are in the Serial monitor.` : "");

  function chooseEvent(event) {
    state.live.chosen = { ...event, shown: false };
    if (event.parts && event.parts.length) window.circuitStudio.highlight(event.parts, event.title);
    if (event.anchor && buildKnown()) showEventSource();
    markLines();
    renderLivePane();
  }

  function showEventSource() {
    const chosen = state.live.chosen;
    const anchor = chosen && chosen.anchor ? state.data.anchors[chosen.anchor] : null;
    if (!anchor) return;
    chosen.shown = true;
    openPlace(anchor.target, anchor);
    markLines();
  }

  const returnLabel = () => { const held = state.live.paused ? state.live.events.length - state.live.paused.count : 0; return `Return to live${held ? ` (${held} new)` : ""}`; };
  function renderLivePane() { redraw(ui.panes.live, drawLivePane, ["pause", "return"]); }
  function drawLivePane() {
    const pane = ui.panes.live;
    const live = state.live;
    if (!state.data) return;
    const supported = "serial" in navigator;
    const monitorText = {
      open: "Reading the lines that the Serial monitor receives.",
      closed: supported ? "The Serial monitor is closed. Open it with Monitor in the dock; Live Trace reads what it shows. This panel never connects, resets or uploads by itself."
        : "This browser has no Web Serial, so no board can be read here. Guided Debug works without a board; Live Trace needs Chrome or Edge on a computer.",
      lost: "The connection to the board was lost. The events below were recorded before that.",
      upload: "An upload is using the port. The trace continues when the Serial monitor opens again.",
      restart: "Reading the lines that the Serial monitor receives.",
    }[live.monitor];
    pane.append(h("p", { class: "cd-live-state", "data-monitor": live.monitor, role: "status", text: monitorText }));
    if (!live.rules.length) {
      pane.append(h("p", { class: "cd-quiet", text: "No trace rule has been written for this project's Serial messages yet. The Serial monitor shows everything the board prints." }));
      return;
    }
    const build = buildState();
    const known = build === "known";
    pane.append(h("p", { class: known ? "cd-build cd-known" : "cd-build", "data-build": build, text: known
      ? `This page uploaded ${state.project.name} to the board in this session (commit ${live.build.commit.slice(0, 7)}), and the source shown here is from the same commit. Events are shown at their place in this source.`
      : build === "mismatch"
        ? `This page uploaded commit ${live.build.commit.slice(0, 7)} to the board, but the source shown here is from commit ${state.data.revision.commit.slice(0, 7)}. Events are shown as reports; a source line is shown only when you ask for it, and it may not match.`
        : "The program on the board is not known to be this build: this page did not upload it in this session, or the source shown here carries no commit. Events are shown as reports; a source line is shown only when you ask for it, and it may not match." }));

    const paused = Boolean(live.paused);
    ui.liveReturn = paused ? h("button", { type: "button", "data-key": "return", class: "cd-primary", text: returnLabel(), onclick: () => { live.paused = null; renderLivePane(); } }) : null;
    pane.append(h("div", { class: "cd-controls", role: "group", "aria-label": "Live trace" },
      paused
        ? ui.liveReturn
        : h("button", { type: "button", "data-key": "pause", text: "Pause view", disabled: !live.events.length, onclick: () => { live.paused = { count: live.events.length }; renderLivePane(); } }),
      h("button", { type: "button", "data-key": "clear", text: "Clear", disabled: !live.events.length, onclick: () => { live.events = []; live.other = 0; live.paused = null; live.chosen = null; markLines(); renderLivePane(); } })));
    if (paused) pane.append(h("p", { class: "cd-quiet", text: "The view is paused. The board keeps running and new events keep being recorded." }));

    const shown = paused ? live.events.slice(0, live.paused.count) : live.events;
    if (!shown.length) {
      pane.append(h("p", { class: "cd-quiet", text: "No event yet. This project's rules read lines such as:" }),
        h("ul", { class: "cd-samples" }, ...live.rules.slice(0, 4).map((rule) => h("li", {}, h("code", { text: rule.examples[0] || "" })))));
    } else {
      const list = h("ol", { class: "cd-events", "aria-label": "Events reported by the firmware, oldest first" });
      for (const event of shown.slice(-120)) {
        const chosen = live.chosen && live.chosen.received === event.received && live.chosen.line === event.line;
        if (event.kind === "marker") { list.append(h("li", { class: "cd-marker" }, h("time", { text: clock(event.received) }), h("span", { text: event.title }))); continue; }
        list.append(h("li", {}, h("button", { type: "button", "data-key": `event:${event.received}:${event.line}`, "aria-current": chosen ? "true" : undefined, onclick: () => chooseEvent(event) },
          h("time", { text: clock(event.received), title: "Time this computer received the line" }),
          h("b", { text: event.title }), h("span", { text: event.text }))));
      }
      pane.append(list);
      if (shown.length > 120) pane.append(h("p", { class: "cd-quiet", text: `Showing the last 120 of ${shown.length} events. The export holds all of them.` }));
    }
    ui.liveOther = h("p", { class: "cd-quiet", text: otherText() });
    pane.append(ui.liveOther);

    const chosen = live.chosen;
    if (chosen && chosen.kind === "report") {
      const anchor = chosen.anchor ? state.data.anchors[chosen.anchor] : null;
      const box = h("div", { class: "cd-event" }, h("h3", { text: chosen.title }), h("p", { text: chosen.text }),
        h("p", { class: "cd-quiet" }, "Line received at ", h("time", { text: clock(chosen.received) }), " (clock of this computer): ", h("code", { text: chosen.line })),
        h("p", { class: "cd-badge", text: `Firmware report. ${chosen.evidence}` }));
      if (chosen.parts && chosen.parts.length) box.append(h("p", { class: "cd-quiet", text: "The part lit in the circuit is inferred from the words of the report. Nothing was measured at the pin." }));
      if (anchor && !chosen.shown) {
        box.append(h("p", { class: "cd-quiet", text: `In this repository the message is printed in ${anchor.file}. The program on the board may be a different build.` }),
          h("button", { type: "button", "data-key": "show-place", text: "Show that place in this source (not verified)", onclick: () => { showEventSource(); renderLivePane(); } }));
      } else if (anchor) {
        box.append(h("p", { class: "cd-where" }, h("code", { text: `${anchor.file}:${anchor.line}${anchor.end > anchor.line ? `-${anchor.end}` : ""}` }), known ? "" : " - not verified against the board"));
      }
      pane.append(box);
    }
    pane.append(exportButton("Export the trace", exportLive, !live.events.length));
  }

  // -------------------------------------------------------------------------------------------------- export

  function exportButton(text, action, disabled) { return h("button", { type: "button", class: "cd-export", "data-key": "export", text, disabled: Boolean(disabled), onclick: action }); }

  function download(name, text) {
    const link = h("a", { href: URL.createObjectURL(new Blob([text], { type: "text/markdown" })), download: name });
    document.body.append(link);
    link.click();
    window.setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 1000);
  }

  const revisionText = () => { const revision = state.data.revision; return revision.commit ? `commit ${revision.commit}` : `source digest ${revision.sources} (no commit recorded: local copy)`; };
  const cell = (text) => String(text).replace(/\|/g, "\\|").replace(/\n/g, " ");
  const redact = (line) => line.replace(/((?:pass(?:word)?|pwd|secret|token|key)\s*[:=]\s*)\S+/gi, "$1[redacted]");
  const slug = () => state.data.project.split("/").pop();

  function exportGuided(scenario) {
    const lines = [`# ${state.data.name} - ${scenario.title}`, "",
      `Guided walkthrough from NanoKit Circuit Studio. Source revision: ${revisionText()}.`, "",
      "**Evidence label: illustrative.** The values below were chosen to show each decision of the firmware. They were not measured and are not experimental results. Record your own measurements separately.", "",
      `Start: ${scenario.start}`, "", "| Step | Source | What the firmware does | Values after the step |", "|---:|---|---|---|"];
    scenario.steps.forEach((step, index) => {
      const anchor = state.data.anchors[step.at];
      const values = step.changed.map((name) => `${name} = ${valueText(step.values[name])}`).join(", ");
      lines.push(`| ${index + 1} | \`${anchor.file}:${anchor.line}\` ${cell(anchor.title)} | ${cell(step.say)} | ${cell(values || "-")} |`);
    });
    if (scenario.outcome) lines.push("", `Outcome: ${scenario.outcome}`);
    lines.push("", "© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir · NanoKit ESP32 repository, GNU AGPL-3.0-only", "");
    download(`${slug()}-${scenario.id}-walkthrough.md`, lines.join("\n"));
  }

  function exportLive() {
    const live = state.live;
    const lines = [`# ${state.data.name} - Live Trace`, "",
      `Recorded with NanoKit Circuit Studio on ${new Date().toISOString()}. Source revision of this page: ${revisionText()}.`,
      buildKnown() ? "The program on the board was uploaded from this page in the same session, from the same commit as this source." : "The program on the board is not known to be the build of this source.", "",
      "**Evidence labels.** Every row is a line the firmware printed on Serial (a firmware report). Times are the clock of the recording computer at receipt, not device time. A report does not prove that a relay, a motor or a lamp did what the firmware asked.", "",
      "| Received | Event | Report | Raw line |", "|---|---|---|---|"];
    for (const event of live.events) {
      lines.push(event.kind === "marker" ? `| ${clock(event.received)} | *${cell(event.title)}* | | |`
        : `| ${clock(event.received)} | ${cell(event.title)} | ${cell(redact(event.text))} | \`${cell(redact(event.line))}\` |`);
    }
    if (live.other) lines.push("", `${live.other} other line(s) were received and are not in this table.`);
    lines.push("", "© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir · NanoKit ESP32 repository, GNU AGPL-3.0-only", "");
    download(`${slug()}-live-trace.md`, lines.join("\n"));
  }

  // ------------------------------------------------------------------------------------------------ the panel

  function renderPickers() {
    const data = state.data;
    ui.target.replaceChildren(...(data ? data.targets.map((target, index) => h("option", { value: String(index), text: target.name || target.id, selected: index === state.target })) : []));
    ui.targetField.hidden = !data || data.targets.length < 2;
    const target = currentTarget();
    ui.file.replaceChildren(...(target ? target.files.map((file, index) => h("option", { value: String(index), text: file.path, selected: index === state.file })) : []));
  }

  function setTab(tab) {
    const before = state.tab;
    state.tab = tab;
    if (tab !== "guided") stopPlaying();
    // What another tab lit in the circuit does not belong to this one.
    if (before !== tab && state.selection && state.selection.origin === "code") { state.focus = null; window.circuitStudio.clear(); }
    for (const [name, button] of Object.entries(ui.tabs)) {
      button.setAttribute("aria-selected", String(name === tab));
      button.tabIndex = name === tab ? 0 : -1;
      ui.panes[name].hidden = name !== tab;
    }
    ui.views.trace.textContent = { source: "Links", guided: "Steps", live: "Events" }[tab];
    if (tab === "source") renderSourcePane();
    else if (tab === "guided" && state.step >= 0) showStep(state.step);
    else if (tab === "guided") renderGuidedPane();
    else renderLivePane();
    markLines();
    paintMini();
    announce();
  }

  function announce() {
    if (codeButton) codeButton.setAttribute("aria-pressed", String(state.open));
    document.dispatchEvent(new CustomEvent("cs:debug-state", { detail: { open: state.open && state.tab !== "source", tab: state.tab, guided: guidedState() } }));
  }

  function setOpen(open, tab) {
    if (open === state.open && !tab) return;
    state.open = open;
    root.hidden = !open;
    ui.grip.hidden = !open;
    split.classList.toggle("cd-open", open);
    document.body.classList.toggle("cd-open", open);
    if (!open) { stopPlaying(); state.focus = null; announce(); return; }
    if (state.index === undefined) loadIndex();
    else if (state.project && state.project.kind === "local") loadProject(state.project);   // what is said about a design depends on its wiring now
    setTab(tab || state.tab);
  }

  function setView(view) {
    state.view = view;
    split.dataset.view = view;
    for (const [name, button] of Object.entries(ui.views)) button.setAttribute("aria-pressed", String(name === view));
  }

  function message(text, ...extra) {
    ui.message.replaceChildren(text, ...extra);
    ui.message.hidden = !text;
    ui.body.hidden = Boolean(text);
  }

  async function loadIndex() {
    try {
      state.index = await window.nanokitRelease.getJSON("code/index.json");
    } catch (error) {
      state.index = null;
    }
    if (state.project) loadProject(state.project);
  }

  async function loadProject(project) {
    const request = ++state.request;
    stopPlaying();
    Object.assign(state, { project, data: null, target: 0, file: 0, focus: null, selection: null, scenario: 0, step: -1, ended: false, failed: false });
    state.stops.clear();
    state.answers.clear();
    const live = state.live;
    if (live.events.length) Object.assign(live, { events: [], other: 0, paused: null, chosen: null });
    live.rules = [];
    announce();                                    // the lesson of the previous project is gone
    if (!state.open) return;                       // loaded when the panel is opened
    if (state.index === undefined) return loadIndex();
    if (!state.index) return message("This copy of Circuit Studio has no source index. On the published site it is generated with every deployment; for a local copy run ", h("code", { text: "python tools/source_index.py" }), " in the repository and reload the page.");
    if (project.kind === "local") {
      // A design has no published source. A copy says where it came from; once its wiring differs from the original,
      // the source links and lessons of the original are stale for it and are never applied to it.
      const own = window.nanokitEditor && window.nanokitEditor.describe ? window.nanokitEditor.describe(project.path) : null;
      const official = own && own.parent && window.circuitStudio.data() ? window.circuitStudio.data().projects.find((item) => item.id === own.parent.id) : null;
      const link = official ? h("button", { type: "button", class: "cs-linklike", "data-key": "open-original", text: `Open ${own.parent.name}`, onclick: () => window.circuitStudio.open(official.path) }) : null;
      const say = (...pieces) => message(...pieces.filter((piece) => piece !== null && piece !== ""));
      if (own && own.parent && own.stale) return say(h("strong", { "data-key": "stale", text: "Stale for this design. " }), `The wiring of this copy now differs from ${own.parent.name}, so the source links and lessons of the original no longer describe it and are not applied here. `, link, link ? ". " : "", "Export the design for PlatformIO & Circuit Studio to get starter code for your wiring.");
      if (own && own.parent) return say(`This is your copy of ${own.parent.name}, with the same wiring so far. The source and the lessons belong to the official project: `, link, link ? ". " : "", "They become stale for this copy as soon as you change a wire.");
      return message("This is your own design. It has no published source: the Code panel shows the firmware of the repository's projects. Export the design for PlatformIO & Circuit Studio to get its starter code.");
    }
    if (!state.index.projects[project.path]) return message("No source is published for this project.");
    message(`Loading the source of ${project.name}.`);
    try {
      const data = await window.nanokitRelease.getJSON(`code/${project.path}/code.json`);
      if (request !== state.request) return;
      state.data = data;
    } catch (error) {
      if (request !== state.request) return;
      const again = h("button", { type: "button", text: "Try again", onclick: () => loadProject(project) });
      message("The source of this project did not load. ", again);
      state.failed = true;
      announce();
      return;
    }
    live.rules = state.data.live.map((rule) => { try { return { ...rule, expression: new RegExp(rule.match) }; } catch (error) { return null; } }).filter(Boolean);
    const firstLinked = state.data.targets.map((target, t) => target.files.findIndex((file) => state.data.links.some((link) => link.target === target.id && link.places.some((place) => place.file === file.path))));
    const main = state.data.targets[0].files.findIndex((file) => /(^|\/)main\.(cpp|ino)$/.test(file.path));
    state.file = Math.max(0, main >= 0 ? main : firstLinked[0]);
    message("");
    const revision = state.data.revision;
    ui.revision.textContent = revision.commit ? `commit ${revision.commit.slice(0, 7)}` : "local copy";
    ui.revision.title = `Source digest ${revision.sources}`;
    ui.tabs.guided.textContent = state.data.scenarios.length ? `Guided debug (${state.data.scenarios.length})` : "Guided debug";
    renderPickers();
    renderSource();
    setTab(state.tab);
    announce();
  }

  function build() {
    const tab = (name, text) => {
      const button = h("button", { type: "button", role: "tab", id: `cd-tab-${name}`, "aria-controls": `cd-pane-${name}`, "aria-selected": "false", text, onclick: () => setTab(name) });
      ui.tabs[name] = button;
      return button;
    };
    const pane = (name) => { ui.panes[name] = h("section", { class: "cd-pane", role: "tabpanel", id: `cd-pane-${name}`, "aria-labelledby": `cd-tab-${name}`, hidden: true }); return ui.panes[name]; };
    const view = (name, text) => { ui.views[name] = h("button", { type: "button", text, "aria-pressed": "false", onclick: () => setView(name) }); return ui.views[name]; };
    ui.tabs = {}; ui.panes = {}; ui.views = {};
    ui.target = h("select", { id: "cd-target", onchange: (event) => { state.target = Number(event.target.value); state.file = 0; state.focus = null; renderPickers(); renderSource(); renderSourcePane(); } });
    ui.file = h("select", { id: "cd-file", onchange: (event) => { state.file = Number(event.target.value); state.focus = null; renderSource(); renderSourcePane(); } });
    ui.targetField = h("label", { class: "cd-field" }, h("span", { text: "Board" }), ui.target);
    ui.revision = h("small", { class: "cd-revision" });
    ui.lines = h("ol", { class: "cd-lines" });
    ui.listing = h("div", { class: "cd-source", tabindex: "0", role: "region" }, ui.lines);
    ui.message = h("p", { class: "cd-message", role: "status", hidden: true });
    ui.miniText = h("span", { class: "cd-mini-text", "aria-live": "polite" });
    ui.miniPrevious = h("button", { type: "button", text: "Previous event", onclick: () => { stopPlaying(); showStep(state.step - 1); } });
    ui.miniNext = h("button", { type: "button", class: "cd-primary", text: "Next event", onclick: () => { stopPlaying(); showStep(state.step + 1); } });
    ui.mini = h("div", { class: "cd-mini", role: "group", "aria-label": "Guided debug step", hidden: true }, ui.miniText, ui.miniPrevious, ui.miniNext);
    ui.body = h("div", { class: "cd-body" }, ui.listing, h("div", { class: "cd-side" }, pane("source"), pane("guided"), pane("live")));
    root.append(
      h("header", { class: "cd-head" },
        h("div", { class: "cd-views", role: "group", "aria-label": "Panel shown on a narrow screen" }, view("circuit", "Circuit"), view("code", "Code"), view("trace", "Steps")),
        h("h2", { text: "Code" }), ui.revision, ui.targetField, h("label", { class: "cd-field" }, h("span", { text: "File" }), ui.file),
        h("div", { class: "cd-tabs", role: "tablist", "aria-label": "What the panel shows" }, tab("source", "Source"), tab("guided", "Guided debug"), tab("live", "Live trace")),
        h("button", { type: "button", class: "cd-close", text: "Close", "aria-label": "Close the Code panel", onclick: () => setOpen(false) })),
      ui.mini, ui.message, ui.body);

    // The bar between the circuit and the code: drag it, or use the arrow keys while it has the focus.
    ui.grip = document.getElementById("cd-grip");
    const resize = (share) => {
      const value = Math.max(0.28, Math.min(0.72, share));
      split.style.setProperty("--cd-share", `${(value * 100).toFixed(1)}%`);
      ui.grip.setAttribute("aria-valuenow", String(Math.round(value * 100)));
      try { window.localStorage.setItem("nanokit-studio-code-share", String(value)); } catch (error) { /* private mode */ }
    };
    const shareAt = (clientX) => { const box = split.getBoundingClientRect(); return (clientX - box.left) / box.width; };
    ui.grip.addEventListener("pointerdown", (event) => {
      ui.grip.setPointerCapture(event.pointerId);
      const move = (moved) => resize(shareAt(moved.clientX));
      const up = () => { ui.grip.removeEventListener("pointermove", move); ui.grip.removeEventListener("pointerup", up); };
      ui.grip.addEventListener("pointermove", move);
      ui.grip.addEventListener("pointerup", up);
    });
    ui.grip.addEventListener("keydown", (event) => {
      const now = Number(ui.grip.getAttribute("aria-valuenow") || 50) / 100;
      if (event.key === "ArrowLeft") { resize(now - 0.04); event.preventDefault(); }
      else if (event.key === "ArrowRight") { resize(now + 0.04); event.preventDefault(); }
    });
    let stored = 0.5;
    try { stored = Number(window.localStorage.getItem("nanokit-studio-code-share")) || 0.5; } catch (error) { /* private mode */ }
    resize(stored);
    setView("code");
    // Side by side needs room. The measured width decides, so a small window behaves like a phone.
    if ("ResizeObserver" in window) {
      new ResizeObserver(() => {
        split.dataset.narrow = String(split.clientWidth < 700);
        root.dataset.wide = String(root.clientWidth >= 880);
      }).observe(split);
    } else {
      split.dataset.narrow = String(window.innerWidth < 820);
    }

    root.addEventListener("keydown", (event) => {
      if (state.tab !== "guided" || event.altKey || event.ctrlKey || event.metaKey) return;
      if (event.target instanceof Element && event.target.closest("select, input, [role=tab]")) return;
      const handled = () => { event.preventDefault(); event.stopPropagation(); };     // the wiring stepper of the Studio must not hear it too
      if (event.key === "ArrowRight") { handled(); stopPlaying(); showStep(state.step + 1); }
      else if (event.key === "ArrowLeft") { handled(); stopPlaying(); showStep(Math.max(0, state.step - 1)); }
      else if (event.key === "Home") { handled(); stopPlaying(); showStep(-1); }
    });
    ui.tabs.source.parentElement.addEventListener("keydown", (event) => {
      const order = ["source", "guided", "live"];
      const move = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
      if (!move) return;
      const next = order[(order.indexOf(state.tab) + move + order.length) % order.length];
      setTab(next);
      ui.tabs[next].focus();
      event.preventDefault();
      event.stopPropagation();
    });
  }

  // ----------------------------------------------------------------------------------------------- start

  build();
  if (codeButton) codeButton.addEventListener("click", () => setOpen(!state.open, state.open ? undefined : "source"));
  // The Debug tool of the dock: opens the panel on the trace that fits (live while the monitor reads, guided
  // otherwise), and closes it again. It works without a board and without Web Serial.
  document.addEventListener("cs:debug-toggle", () => {
    if (state.open && state.tab !== "source") return setOpen(false);
    setOpen(true, state.live.monitor === "open" ? "live" : "guided");
    if (state.project && !state.data && state.index !== undefined) loadProject(state.project);
    // Closing Debug paused the lesson and kept its event: opening it again shows that event in the code and the circuit.
    else if (state.data && state.tab === "guided" && state.step >= 0) showStep(state.step);
  });
  document.addEventListener("cs:project", (event) => { if (event.detail && event.detail.path) loadProject({ path: event.detail.path, name: event.detail.name, kind: event.detail.kind || "official" }); });
  // A design was edited: what the panel says about it (same wiring as its original, or stale) may have changed.
  document.addEventListener("cs:design", () => { if (state.project && state.project.kind === "local") loadProject(state.project); });
  document.addEventListener("cs:select", (event) => {
    state.selection = event.detail;
    if (!state.data || !state.open) return;
    if (event.detail && event.detail.origin !== "code") {
      state.focus = null;
      const links = selectionLinks();
      const first = links[0] && (links[0].places.find((place) => place.role !== "definition") || links[0].places[0]);
      if (first && state.tab === "source") openPlace(links[0].target, first);
    }
    markLines();
    if (state.tab === "source") renderSourcePane();
  });
  document.addEventListener("cs:detail", (event) => decorateDetail(event.detail));
  document.addEventListener("cs:serial-line", (event) => onLine(event.detail));
  document.addEventListener("cs:serial-state", (event) => {
    const live = state.live;
    const next = event.detail && event.detail.state;
    if (!next) return;
    if (next === "restart") marker("Board restarted from the Serial monitor");
    else if (next === "open") marker("Serial monitor opened");
    else if (next === "closed") marker("Serial monitor closed");
    else if (next === "upload") { live.build = null; marker("Upload started: the port is in use"); }
    else if (next === "lost") { live.build = null; marker("Connection to the board lost"); }
    live.monitor = next === "restart" ? "open" : next;
    if (state.open && state.tab === "live" && !live.paused) renderLivePane();
  });
  document.addEventListener("cs:uploaded", (event) => { state.live.build = event.detail || null; if (state.open && state.tab === "live") renderLivePane(); });

  const open = window.circuitStudio.current();
  if (open) state.project = { path: open.path, name: open.name, kind: open.kind || "official" };
  // Reachable for the browser test of the repository tools: it reads the state, it cannot change the board.
  window.nanokitCodeDebug = { state, setOpen, setTab, showStep, control, guided: guidedState };
})();
