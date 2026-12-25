// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
// Page logic of the CNC digital twin. The board checks the job and computes the planned motion;
// this page sends the job text, draws the accepted path and shows the planned tool point.
"use strict";

const $ = (id) => document.getElementById(id);
const STATES = ["No job", "Ready", "Running", "Hold", "Done", "Emergency stop"];
const KINDS = ["", "good", "good", "warn", "good", "bad"];
let path = null;                 // { envelope: [x0,y0,z0,x1,y1,z1], points: [[x,y,z,rapid], ...] }
let state = null;

// Isometric projection of a machine point onto the canvas.
function projector(canvas, envelope) {
  const [x0, y0, z0, x1, y1, z1] = envelope;
  const corners = [];
  [x0, x1].forEach((x) => [y0, y1].forEach((y) => [z0, z1].forEach((z) => corners.push([x, y, z]))));
  const raw = ([x, y, z]) => [(x - y) * 0.866, (x + y) * 0.5 + z];   // Z points up on the screen.
  const flat = corners.map(raw);
  const minU = Math.min(...flat.map((p) => p[0])), maxU = Math.max(...flat.map((p) => p[0]));
  const minV = Math.min(...flat.map((p) => p[1])), maxV = Math.max(...flat.map((p) => p[1]));
  const width = canvas.clientWidth, height = canvas.clientHeight, margin = 24;
  const scale = Math.min((width - 2 * margin) / (maxU - minU), (height - 2 * margin) / (maxV - minV));
  return (point) => {
    const [u, v] = raw(point);
    return [margin + (u - minU) * scale + (width - 2 * margin - (maxU - minU) * scale) / 2,
            height - margin - (v - minV) * scale - (height - 2 * margin - (maxV - minV) * scale) / 2];
  };
}

function draw() {
  const canvas = $("view");
  const ratio = window.devicePixelRatio || 1;
  canvas.width = canvas.clientWidth * ratio;
  canvas.height = canvas.clientHeight * ratio;
  const g = canvas.getContext("2d");
  g.scale(ratio, ratio);
  g.clearRect(0, 0, canvas.clientWidth, canvas.clientHeight);
  const ink = getComputedStyle(canvas).color;
  if (!path) { g.fillStyle = ink; g.globalAlpha = 0.6; g.fillText("Check a job to see its path", 16, 28); return; }
  const project = projector(canvas, path.envelope);
  const [x0, y0, z0, x1, y1, z1] = path.envelope;
  const line = (a, b) => { const p = project(a), q = project(b); g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.stroke(); };
  g.strokeStyle = ink; g.lineWidth = 1; g.globalAlpha = 0.25; g.setLineDash([]);
  [[z0], [z1]].forEach(([z]) => {                                   // Bottom and top rectangle of the envelope.
    line([x0, y0, z], [x1, y0, z]); line([x1, y0, z], [x1, y1, z]); line([x1, y1, z], [x0, y1, z]); line([x0, y1, z], [x0, y0, z]);
  });
  [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].forEach(([x, y]) => line([x, y, z0], [x, y, z1]));
  g.globalAlpha = 0.5; line([x0, y0, 0], [x1, y0, 0]); line([x0, y0, 0], [x0, y1, 0]);   // X and Y axes at Z = 0.
  g.globalAlpha = 1; g.lineWidth = 2;
  for (let i = 1; i < path.points.length; i += 1) {
    const rapid = path.points[i][3] === 1;
    g.strokeStyle = rapid ? "#8e8e93" : "#0a84ff";
    g.setLineDash(rapid ? [5, 5] : []);
    line(path.points[i - 1], path.points[i]);
  }
  g.setLineDash([]);
  if (state) {
    const tool = project([state.x, state.y, state.z]);
    const shadow = project([state.x, state.y, 0]);
    g.strokeStyle = "#ff9f0a"; g.globalAlpha = 0.6; g.beginPath(); g.moveTo(tool[0], tool[1]); g.lineTo(shadow[0], shadow[1]); g.stroke();
    g.globalAlpha = 1; g.fillStyle = "#ff9f0a"; g.beginPath(); g.arc(tool[0], tool[1], 6, 0, 2 * Math.PI); g.fill();
  }
}

function show(data) {
  state = data;
  $("state").textContent = STATES[data.state];
  $("state").className = "pill " + KINDS[data.state];
  $("x").textContent = data.x.toFixed(2) + " mm";
  $("y").textContent = data.y.toFixed(2) + " mm";
  $("z").textContent = data.z.toFixed(2) + " mm";
  $("line").textContent = data.line > 0 ? data.line : "--";
  $("time").textContent = data.elapsed.toFixed(1) + " / " + data.total.toFixed(1) + " s";
  $("runButton").disabled = !(data.state === 1 || data.state === 4);
  $("holdButton").textContent = data.state === 3 ? "Resume" : "Hold";
  $("holdButton").disabled = !(data.state === 2 || data.state === 3);
  $("checkButton").disabled = data.state === 2 || data.state === 3;
  if (data.state === 5) { $("banner").textContent = "Emergency stop pressed: the planned motion is frozen. Release it, then choose Stop."; $("banner").hidden = false; }
  draw();
}

async function command(url) {
  const answer = await NanoKit.post(url, {});
  if (answer.ok) { $("banner").hidden = true; show(answer); }
  else { $("banner").textContent = "The board refused: " + answer.error; $("banner").hidden = false; }
}

async function loadPath() {
  try { path = await (await fetch("/api/path", { cache: "no-store" })).json(); } catch (error) { path = null; }
  draw();
}

$("checkButton").addEventListener("click", async () => {
  const answer = await NanoKit.post("/api/job", $("job").value);     // The job travels as plain text.
  if (!answer.ok) { $("result").textContent = "The board refused: " + answer.error; return; }
  if (answer.accepted) {
    $("result").textContent = "Accepted: " + answer.segments + " moves, planned time " + answer.seconds.toFixed(1) + " s.";
    await loadPath();
  } else {
    const list = answer.errors.map((e) => "line " + e.line + ": " + e.text).join("; ");
    $("result").textContent = "Rejected with " + answer.errorCount + " error(s) - " + (list || "the job contains no move") + ".";
  }
});
$("runButton").addEventListener("click", () => command("/api/run"));
$("holdButton").addEventListener("click", () => command(state && state.state === 3 ? "/api/resume" : "/api/hold"));
$("stopButton").addEventListener("click", () => command("/api/stop"));
window.addEventListener("resize", draw);

loadPath();
NanoKit.poll("/api/state", 200, show, (linked) => NanoKit.link($("link"), linked));
