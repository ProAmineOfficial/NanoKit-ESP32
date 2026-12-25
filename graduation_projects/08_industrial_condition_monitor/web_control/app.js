// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
// Page logic of the condition monitor. The board samples and analyses; this page only draws the result.
"use strict";

const $ = (id) => document.getElementById(id);
const LEVELS = ["No baseline", "Normal", "Watch", "Alarm"];
const AXES = ["X", "Y", "Z"];
const HISTORY = 120;
const rmsHistory = [];
const baselineHistory = [];

function show(data) {
  $("level").textContent = data.learning > 0 ? "Learning" : LEVELS[data.level];
  $("level").style.color = data.level === 3 ? "var(--bad)" : data.level === 2 ? "var(--warn)" : data.level === 1 ? "var(--good)" : "";
  $("baseline").textContent = data.baseline > 0 ? data.baseline.toFixed(4) : "--";
  $("rms").textContent = data.sensor ? data.rms.toFixed(4) : "--";
  $("x").textContent = data.x.toFixed(4); $("y").textContent = data.y.toFixed(4); $("z").textContent = data.z.toFixed(4);
  $("dominant").textContent = data.sensor ? data.dominant.toFixed(1) : "--";
  $("crest").textContent = data.crest.toFixed(2);
  $("axis").textContent = AXES[data.axis];
  $("temperature").textContent = data.temperature === null ? "--" : data.temperature.toFixed(1);
  $("span").textContent = Math.round(data.binHz * (data.spectrum.length - 1));
  $("learnButton").disabled = data.learning > 0 || !data.sensor;
  const messages = [];
  if (!data.sensor) messages.push("The accelerometer does not answer: check its wiring.");
  if (data.temperature === null) messages.push("Temperature probe open or shorted.");
  if (data.learning > 0) messages.push("Learning the baseline: keep the motor in its normal state (" + data.learning + " windows left).");
  $("banner").textContent = messages.join(" ");
  $("banner").hidden = messages.length === 0;
  const strongest = data.spectrum.indexOf(Math.max(...data.spectrum));
  NanoKit.bars($("spectrum"), data.spectrum, strongest, "#0a84ff");
  NanoKit.push(rmsHistory, data.sensor ? data.rms : NaN, HISTORY);
  NanoKit.push(baselineHistory, data.baseline > 0 ? data.baseline : NaN, HISTORY);
  NanoKit.chart($("trend"), [
    { values: rmsHistory, color: "#ff9f0a", label: "RMS" },
    { values: baselineHistory, color: "#8e8e93", label: "Baseline" },
  ], { min: 0, unit: "g" });
}

$("learnButton").addEventListener("click", async () => {
  const answer = await NanoKit.post("/api/baseline", {});
  if (answer.ok) show(answer);
  else { $("banner").textContent = "The board refused: " + answer.error; $("banner").hidden = false; }
});

NanoKit.poll("/api/state", 1000, show, (linked) => NanoKit.link($("link"), linked));
