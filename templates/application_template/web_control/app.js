// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
// Starting point of the page logic. The firmware decides; the page shows the state and sends requests.
// Routes assumed here: GET /api/state -> { "uptime": seconds }, POST /api/stop. Replace them with the project's own.
"use strict";

const $ = (id) => document.getElementById(id);

function show(data) {
  $("uptime").textContent = data.uptime + " s";
}

$("stopButton").addEventListener("click", async () => {
  const answer = await NanoKit.post("/api/stop", {});
  $("banner").hidden = answer.ok;
  if (!answer.ok) $("banner").textContent = "The board did not accept the stop request: " + answer.error;
});

// The connection pill follows real answers of the board, never the browser's idea of being online.
NanoKit.poll("/api/state", 1000, show, (linked) => NanoKit.link($("link"), linked));
