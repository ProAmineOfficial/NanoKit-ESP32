// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
// Small helpers shared by the pages of this interface: polling the board, posting a command and drawing charts.
// Everything is served by the board itself; no file is loaded from the internet.
"use strict";

const NanoKit = {
  // Ask `url` every `periodMs`. onData(json) runs on success, onLink(true|false) when the connection changes.
  poll(url, periodMs, onData, onLink) {
    let linked = null;
    const setLink = (state) => { if (state !== linked) { linked = state; onLink(state); } };
    const tick = async () => {
      try {
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), Math.max(1500, periodMs * 3));
        const response = await fetch(url, { cache: "no-store", signal: controller.signal });
        clearTimeout(timer);
        if (!response.ok) throw new Error(String(response.status));
        onData(await response.json());
        setLink(true);
      } catch (error) {
        setLink(false);
      }
      setTimeout(tick, periodMs);
    };
    tick();
  },

  // Send a command. Resolves to the JSON answer, or to { ok: false, error } when the board did not accept it.
  async post(url, fields) {
    try {
      const body = fields instanceof URLSearchParams || typeof fields === "string" ? fields : new URLSearchParams(fields || {});
      const response = await fetch(url, { method: "POST", body });
      const text = await response.text();
      let data = {};
      try { data = JSON.parse(text); } catch (ignored) { data = { message: text }; }
      if (!response.ok) return Object.assign({ ok: false, error: data.error || text || String(response.status) }, data);
      return Object.assign({ ok: true }, data);
    } catch (error) {
      return { ok: false, error: "no connection to the board" };
    }
  },

  // Show the connection state in a .pill element.
  link(element, linked) {
    element.textContent = linked ? "Connected" : "No connection";
    element.className = "pill " + (linked ? "good" : "bad");
    if (window.NanoKitApp) window.NanoKitApp.connected(linked);   // The Web Control App notice follows the real link.
  },

  // Line chart. series: [{ values: [...], color: "#hex", label: "text" }]; all series share one vertical scale.
  chart(canvas, series, options) {
    const opts = Object.assign({ min: null, max: null, unit: "" }, options);
    const ratio = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    const g = canvas.getContext("2d");
    g.scale(ratio, ratio);
    g.clearRect(0, 0, width, height);
    const all = series.flatMap((s) => s.values).filter((v) => Number.isFinite(v));
    const ink = getComputedStyle(canvas).color;
    g.font = "12px -apple-system, Segoe UI, sans-serif";
    if (all.length === 0) { g.fillStyle = ink; g.globalAlpha = 0.6; g.fillText("Waiting for data", 12, 24); g.globalAlpha = 1; return; }
    let low = opts.min !== null ? opts.min : Math.min(...all);
    let high = opts.max !== null ? opts.max : Math.max(...all);
    if (high - low < 1e-9) { high += 1; low -= 1; }
    const left = 46, right = 10, top = 12, bottom = 22;
    const decimals = high - low < 0.1 ? 3 : high - low < 10 ? 2 : 0;   // Enough digits that two grid lines never share a label.
    const x = (i, n) => left + (width - left - right) * (n <= 1 ? 0 : i / (n - 1));
    const y = (v) => top + (height - top - bottom) * (1 - (v - low) / (high - low));
    g.strokeStyle = ink; g.fillStyle = ink; g.lineWidth = 1;
    for (let k = 0; k <= 4; k += 1) {
      const value = low + (high - low) * k / 4;
      g.globalAlpha = 0.12; g.beginPath(); g.moveTo(left, y(value)); g.lineTo(width - right, y(value)); g.stroke();
      g.globalAlpha = 0.7; g.fillText(value.toFixed(decimals), 4, y(value) + 4);
    }
    g.globalAlpha = 1;
    series.forEach((s, index) => {
      g.strokeStyle = s.color; g.lineWidth = 2; g.lineJoin = "round"; g.beginPath();
      let started = false;
      s.values.forEach((v, i) => {
        if (!Number.isFinite(v)) return;
        if (started) g.lineTo(x(i, s.values.length), y(v)); else { g.moveTo(x(i, s.values.length), y(v)); started = true; }
      });
      g.stroke();
      g.fillStyle = s.color; g.fillText(s.label + (opts.unit ? " (" + opts.unit + ")" : ""), left + 8 + index * 150, height - 6);
    });
  },

  // Bar chart for a spectrum or a histogram. values: numbers; highlight: index drawn in the accent colour.
  bars(canvas, values, highlight, color) {
    const ratio = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    const g = canvas.getContext("2d");
    g.scale(ratio, ratio);
    g.clearRect(0, 0, width, height);
    const top = Math.max(...values, 1e-9);
    const step = (width - 8) / Math.max(values.length, 1);
    values.forEach((v, i) => {
      const h = (height - 10) * v / top;
      g.fillStyle = i === highlight ? "#ff9f0a" : color;
      g.fillRect(4 + i * step, height - 4 - h, Math.max(step - 1, 1), h);
    });
  },

  // Keep the newest `limit` values of a history array.
  push(history, value, limit) {
    history.push(value);
    while (history.length > limit) history.shift();
  },
};
