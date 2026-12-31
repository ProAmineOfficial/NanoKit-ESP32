// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// NanoKit Circuit Studio - the six controls of a guided lesson.
//
// Debug in the board dock opens Guided Debug; this strip then unfolds just above the dock, anchored to Debug:
//
//     Restart   Previous   Play   Pause   Next   Stop          always in this order, left to right
//
// The strip is a second set of hands on the lesson that the Code panel shows. It keeps no state of its own: every
// press goes to nanokitCodeDebug.control(), and what it shows comes back in the cs:debug-state event, so the panel,
// the code line, the lit wires and the strip always agree, and there is one timer (in code-debug.js).
//
// A lesson is a written replay with illustrative values. It is not the board: this file has no way to a port, sends
// nothing anywhere and asks the board tools for nothing, so no control here can reset a board, write to it, start an
// upload or operate hardware. Stepping the real processor needs a debug probe and is a different thing altogether.

(() => {
  "use strict";

  const ACTIONS = [
    { key: "restart", label: "Restart", hint: "Back to the first event, and play", icon: "M6.500 5.500v5h5M7 10.500A7 7 0 1 1 5.800 15" },
    { key: "previous", label: "Previous", hint: "Pause and step back one event", icon: "M7 6v12M18 6.500v11L9.500 12z", solid: true },
    { key: "play", label: "Play", hint: "Play the lesson", icon: "M8 5.500v13L19 12z", solid: true },
    { key: "pause", label: "Pause", hint: "Freeze here; what is lit stays lit", icon: "M8.500 6v12M15.500 6v12", thick: true },
    { key: "next", label: "Next", hint: "Pause and step forward one event", icon: "M17 6v12M6 6.500v11l8.500-5.500z", solid: true },
    { key: "stop", label: "Stop", hint: "End the replay and clear what it lit", icon: "M7 7h10v10H7z", solid: true },
  ];
  const WORDS = { ready: "Ready", playing: "Playing", paused: "Paused", finished: "Finished" };
  const WHY = {
    "no-lesson": (name) => `${name} has no guided lesson yet. The Source tab still links every pin constant to its part.`,
    design: () => "Your own design has no guided lesson: lessons are written for the official projects.",
    loading: () => "Loading the lesson of this project.",
    failed: () => "The lesson of this project did not load. Use Try again in the Code panel.",
    "no-index": () => "This copy of Circuit Studio has no source index, so no lesson can be shown.",
    "no-project": () => "Choose a project first.",
  };
  const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const state = { shown: false, guided: null, built: false };
  const ui = { buttons: {} };

  function svgIcon(action) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", action.icon);
    if (action.solid) path.setAttribute("class", "dd-solid");
    if (action.thick) path.setAttribute("class", "dd-thick");
    svg.append(path);
    return svg;
  }
  const el = (tag, cls, text) => { const node = document.createElement(tag); if (cls) node.className = cls; if (text) node.textContent = text; return node; };

  function build() {
    const root = document.getElementById("bt-root");
    if (!root || state.built) return Boolean(state.built);
    ui.root = root;
    ui.strip = el("div", "dd-strip");
    ui.strip.hidden = true;
    ui.strip.dir = "ltr";                                   // the order of the six is the same in every language
    ui.strip.setAttribute("role", "toolbar");
    ui.strip.setAttribute("aria-label", "Guided Debug: replay of a written lesson. It does not act on the board.");
    ui.progress = el("div", "dd-progress");
    ui.progress.setAttribute("aria-hidden", "true");
    ui.count = el("span", "dd-count");
    ui.phase = el("span", "dd-phase");
    ui.status = el("div", "dd-status");
    ui.status.setAttribute("role", "status");
    ui.status.setAttribute("aria-live", "polite");
    ui.status.append(ui.count, ui.phase);
    ui.info = el("div", "dd-info");
    ui.info.append(el("span", "dd-kind", "Guided Debug"), ui.progress, ui.status);
    ui.row = el("div", "dd-row");
    for (const action of ACTIONS) {
      const button = el("button", "dd-button");
      button.type = "button";
      button.dataset.action = action.key;
      button.setAttribute("aria-label", `${action.label}: ${action.hint}`);
      const face = el("span", "dd-face");
      face.append(svgIcon(action));
      const tip = el("span", "dd-tip", action.label);
      tip.setAttribute("aria-hidden", "true");
      button.append(face, tip);
      button.addEventListener("click", () => press(action.key));
      ui.buttons[action.key] = button;
      ui.row.append(button);
    }
    ui.why = el("p", "dd-why");
    ui.why.setAttribute("role", "status");
    ui.strip.append(ui.info, ui.row, ui.why);
    root.insertBefore(ui.strip, root.firstChild);

    // The Dock feel: the control under the pointer grows and lifts, its neighbours a little. Only the face moves;
    // the button itself, which is what a press hits, stays where it is.
    ui.row.addEventListener("pointermove", (event) => { if (event.pointerType === "mouse") magnify(event.clientX); });
    ui.row.addEventListener("pointerleave", () => magnify(null));
    ui.row.addEventListener("focusin", (event) => { const box = event.target.getBoundingClientRect(); if (event.target.matches(":focus-visible")) magnify(box.left + box.width / 2); });
    ui.row.addEventListener("focusout", () => magnify(null));
    ui.strip.addEventListener("keydown", (event) => {
      const buttons = ACTIONS.map((action) => ui.buttons[action.key]);
      const at = buttons.indexOf(document.activeElement);
      if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); closeDebug(); return; }
      if (at < 0) return;
      // Arrow keys go to the next control that can act now; one that is disabled cannot take the focus.
      const able = buttons.filter((button) => !button.disabled);
      const here = able.indexOf(document.activeElement);
      let to = null;
      if (event.key === "ArrowRight") to = able[Math.min(able.length - 1, here + 1)];
      else if (event.key === "ArrowLeft") to = able[Math.max(0, here - 1)];
      else if (event.key === "Home") to = able[0];
      else if (event.key === "End") to = able[able.length - 1];
      if (to) { event.preventDefault(); event.stopPropagation(); to.focus(); }
    });
    window.addEventListener("resize", anchor);
    state.built = true;
    return true;
  }

  function magnify(clientX) {
    for (const action of ACTIONS) {
      const button = ui.buttons[action.key];
      const face = button.firstChild;
      if (clientX === null || reduced()) { face.style.transform = ""; continue; }
      const box = button.getBoundingClientRect();
      const weight = Math.max(0, 1 - Math.abs(clientX - (box.left + box.width / 2)) / 92);
      const eased = weight * weight * (3 - 2 * weight);
      face.style.transform = eased > 0.01 ? `translateY(${(-7 * eased).toFixed(2)}px) scale(${(1 + 0.3 * eased).toFixed(3)})` : "";
    }
  }

  // Under the strip sits the Debug tool of the dock: the strip is centred on it, as far as the dock allows.
  function anchor() {
    if (!state.shown || !ui.strip) return;
    const debug = ui.root.querySelector('.bt-tool[data-tool="debug"]');
    const dock = ui.root.querySelector(".bt-dock") || ui.root;
    ui.strip.style.marginLeft = "";
    if (!debug || window.matchMedia("(max-width: 820px)").matches) return;       // a phone: a tray as wide as the dock
    const area = ui.root.getBoundingClientRect(), within = dock.getBoundingClientRect(), tool = debug.getBoundingClientRect();
    const width = ui.strip.offsetWidth;                     // its real width, also while it is still unfolding
    const centre = tool.left + tool.width / 2;
    const left = Math.max(within.left, Math.min(within.right - width, centre - width / 2));
    ui.strip.style.marginLeft = `${Math.round(left - area.left)}px`;
  }

  function closeDebug() {
    document.dispatchEvent(new CustomEvent("cs:debug-toggle", { detail: {} }));
    const debug = ui.root && ui.root.querySelector('.bt-tool[data-tool="debug"]');
    if (debug) debug.focus();
  }

  function press(key) {
    const api = window.nanokitCodeDebug;
    if (!api || !api.control) return;
    paint(api.control(key));
  }

  function paint(guided) {
    state.guided = guided;
    if (!ui.strip) return;
    const ok = Boolean(guided && guided.available);
    ui.strip.dataset.mode = ok ? "lesson" : "note";
    ui.row.hidden = !ok;
    ui.info.hidden = !ok;
    ui.why.hidden = ok;
    if (!ok) {
      const reason = (guided && guided.reason) || "loading";
      ui.why.textContent = (WHY[reason] || WHY.loading)((guided && guided.project) || "This project");
      ui.strip.dataset.phase = "none";
      return;
    }
    for (const action of ACTIONS) {
      const button = ui.buttons[action.key];
      const off = !guided.can[action.key];
      if (off && document.activeElement === button) { const next = ACTIONS.map((item) => ui.buttons[item.key]).find((item) => guided.can[item.dataset.action]); if (next) next.focus(); }
      button.disabled = off;
      button.classList.toggle("dd-on", (action.key === "play" && guided.playing) || (action.key === "pause" && guided.phase === "paused"));
    }
    ui.strip.dataset.phase = guided.phase;
    ui.phase.textContent = WORDS[guided.phase] || "";
    ui.count.textContent = guided.step < 0 ? `${guided.steps} event${guided.steps === 1 ? "" : "s"}` : `Event ${guided.step + 1} of ${guided.steps}`;
    ui.status.title = guided.event ? `${guided.lesson}: ${guided.event}` : guided.lesson;
    // One segment per event while they fit; one bar for a long lesson.
    const done = guided.step + 1;
    if (guided.steps <= 12) {
      if (ui.progress.childElementCount !== guided.steps || ui.progress.dataset.kind !== "segments") {
        ui.progress.dataset.kind = "segments";
        ui.progress.replaceChildren(...Array.from({ length: guided.steps }, () => el("i")));
      }
      [...ui.progress.children].forEach((segment, index) => segment.classList.toggle("dd-done", index < done));
    } else {
      if (ui.progress.dataset.kind !== "bar") { ui.progress.dataset.kind = "bar"; ui.progress.replaceChildren(el("b")); }
      ui.progress.firstChild.style.width = `${Math.round((done / guided.steps) * 100)}%`;
    }
  }

  function show(on) {
    if (on && !build()) return;
    if (!ui.strip || state.shown === on) { if (on) anchor(); return; }
    state.shown = on;
    if (on) {
      const dock = ui.root.querySelector(".bt-dock");            // directly above the dock, under any open sheet
      if (dock && ui.strip.nextElementSibling !== dock) ui.root.insertBefore(ui.strip, dock);
      ui.strip.hidden = false;
      anchor();
      if (reduced()) ui.strip.classList.add("dd-open");
      else window.requestAnimationFrame(() => ui.strip.classList.add("dd-open"));
    } else {
      magnify(null);
      ui.strip.classList.remove("dd-open");
      ui.strip.hidden = true;                     // the compact dock is back; the lesson keeps its event (code-debug.js paused it)
    }
    document.body.classList.toggle("dd-shown", on);
  }

  document.addEventListener("cs:debug-state", (event) => {
    const detail = event.detail || {};
    const on = Boolean(detail.open && detail.tab === "guided");        // the six belong to Guided Debug only, never to Live Trace
    show(on);
    if (on) { paint(detail.guided || null); anchor(); }
    else state.guided = detail.guided || null;
  });

  // For the browser tests.
  window.nanokitDebugDock = { state: () => ({ shown: state.shown, guided: state.guided, order: ui.row ? [...ui.row.children].map((button) => button.dataset.action) : [] }) };
})();
