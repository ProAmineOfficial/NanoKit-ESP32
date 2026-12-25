// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
// Page logic of the greenhouse dashboard. The board decides everything about the pump;
// this page only shows the state and sends requests that the board may refuse.
"use strict";

const $ = (id) => document.getElementById(id);
const BLOCKS = ["", "Tank empty or float switch unplugged: the pump is blocked.",
  "Soil probe reading is not plausible: automatic watering is blocked.", "The pump is resting between two runs."];
const HISTORY = 150;                       // 150 readings of 2 s = 5 minutes
const moistureHistory = [];
const humidityHistory = [];
let state = null;
let formTouched = false;

function pill(element, text, kind) { element.textContent = text; element.className = "pill " + kind; }

function show(data) {
  state = data;
  $("temperature").textContent = data.airValid ? data.temperature.toFixed(1) : "--";
  $("humidity").textContent = data.airValid ? data.humidity.toFixed(1) : "--";
  $("moisture").textContent = data.soilValid ? data.moisture.toFixed(0) : "--";
  $("soilRaw").textContent = data.soilRaw;
  pill($("pump"), data.pump ? "Running" : "Off", data.pump ? "good" : "");
  pill($("water"), data.water ? "Water available" : "Empty", data.water ? "good" : "bad");
  $("mode").textContent = data.automatic ? "Automatic" : "Manual";
  $("modeButton").textContent = data.automatic ? "Switch to manual" : "Switch to automatic";
  $("runButton").disabled = data.automatic || data.pump;
  $("dry").textContent = data.dry;
  $("wet").textContent = data.wet;
  const messages = [];
  if (!data.airValid) messages.push("Air sensor does not answer.");
  if (data.block > 0) messages.push(BLOCKS[data.block]);
  $("banner").textContent = messages.join(" ");
  $("banner").hidden = messages.length === 0;
  if (!formTouched) {                      // Do not overwrite numbers the person is typing.
    $("start").value = data.start; $("stop").value = data.stop; $("run").value = data.run; $("rest").value = data.rest;
  }
  NanoKit.push(moistureHistory, data.soilValid ? data.moisture : NaN, HISTORY);
  NanoKit.push(humidityHistory, data.airValid ? data.humidity : NaN, HISTORY);
  NanoKit.chart($("chart"), [
    { values: moistureHistory, color: "#30a46c", label: "Soil moisture" },
    { values: humidityHistory, color: "#0a84ff", label: "Air humidity" },
  ], { min: 0, max: 100, unit: "%" });
}

async function send(url, fields) {
  const answer = await NanoKit.post(url, fields);
  if (answer.ok) show(answer);
  else { $("banner").textContent = "The board refused: " + answer.error; $("banner").hidden = false; }
}

$("modeButton").addEventListener("click", () => send("/api/mode", { mode: state && state.automatic ? "manual" : "auto" }));
$("runButton").addEventListener("click", () => send("/api/pump", { on: 1 }));
$("stopButton").addEventListener("click", () => send(state && state.automatic ? "/api/mode" : "/api/pump",
  state && state.automatic ? { mode: "manual" } : { on: 0 }));   // Stop always ends in manual mode with the pump off.
$("dryButton").addEventListener("click", () => send("/api/calibrate", { point: "dry" }));
$("wetButton").addEventListener("click", () => send("/api/calibrate", { point: "wet" }));
$("settings").addEventListener("input", () => { formTouched = true; });
$("settings").addEventListener("submit", (event) => {
  event.preventDefault();
  formTouched = false;
  send("/api/settings", { start: $("start").value, stop: $("stop").value, run: $("run").value, rest: $("rest").value });
});

NanoKit.poll("/api/state", 2000, show, (linked) => NanoKit.link($("link"), linked));
