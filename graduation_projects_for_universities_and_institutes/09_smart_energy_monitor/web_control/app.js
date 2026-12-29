// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
// Page logic of the energy monitor. Sampling, integration and the overcurrent trip run on the board;
// this page shows them and sends requests that the board may refuse.
"use strict";

const $ = (id) => document.getElementById(id);
const HISTORY = 120;                       // 120 readings of 1 s = two minutes
const powerHistory = [];
let limitTouched = false;

function pill(element, text, kind) { element.textContent = text; element.className = "pill " + kind; }

function show(data) {
  $("volts").textContent = data.valid ? data.volts.toFixed(2) : "--";
  $("amps").textContent = data.valid ? data.amps.toFixed(3) : "--";
  $("watts").textContent = data.valid ? data.watts.toFixed(2) : "--";
  $("peak").textContent = data.peakWatts.toFixed(2);
  $("wh").textContent = data.wh.toFixed(4);
  $("whRectangle").textContent = data.whRectangle.toFixed(4);
  $("samples").textContent = data.samples;
  $("dropped").textContent = data.dropped;
  pill($("load"), data.load ? "Connected" : "Disconnected", data.load ? "good" : "");
  pill($("trip"), data.tripped ? "Tripped" : "Ready", data.tripped ? "bad" : "good");
  $("onButton").disabled = data.load || data.tripped;
  $("tripButton").disabled = !data.tripped;
  if (!limitTouched) $("limit").value = data.limit;
  const messages = [];
  if (!data.valid) messages.push("The sensor gives no valid reading: check its wiring and the voltage range.");
  if (data.tripped) messages.push("Overcurrent: the load was disconnected. Find the cause before resetting the trip.");
  $("banner").textContent = messages.join(" ");
  $("banner").hidden = messages.length === 0;
  NanoKit.push(powerHistory, data.valid ? data.watts : NaN, HISTORY);
  NanoKit.chart($("chart"), [{ values: powerHistory, color: "#ff9f0a", label: "Power" }], { min: 0, unit: "W" });
}

async function send(url, fields) {
  const answer = await NanoKit.post(url, fields);
  if (answer.ok) show(answer);
  else { $("banner").textContent = "The board refused: " + answer.error; $("banner").hidden = false; }
}

$("onButton").addEventListener("click", () => send("/api/load", { on: 1 }));
$("offButton").addEventListener("click", () => send("/api/load", { on: 0 }));
$("tripButton").addEventListener("click", () => send("/api/reset", { what: "trip" }));
$("energyButton").addEventListener("click", () => send("/api/reset", { what: "energy" }));
$("limit").addEventListener("input", () => { limitTouched = true; });
$("limitForm").addEventListener("submit", (event) => {
  event.preventDefault();
  limitTouched = false;
  send("/api/limit", { amps: $("limit").value });
});

NanoKit.poll("/api/state", 1000, show, (linked) => NanoKit.link($("link"), linked));
