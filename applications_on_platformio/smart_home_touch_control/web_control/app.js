// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar
// SPDX-License-Identifier: AGPL-3.0-only
//
// Smart Home page logic. The board is the single source of truth: the page asks it for the state once per
// second (GET /api/state) and sends one request per action (POST /api/device, POST /api/all-off).
// A load switched by a touch pad therefore appears here within a second, with no extra code.
"use strict";

const POLL_MS = 1000;        // How often the page asks the board for its state.
const TIMEOUT_MS = 2500;     // A request slower than this counts as "board not reachable".

// One icon per load, drawn as SVG paths so the page needs no image files.
const ICONS = {
  oven: '<rect x="4" y="4" width="24" height="24" rx="3"/><path d="M4 11h24"/><rect x="8.5" y="15" width="15" height="9" rx="1.5"/><path d="M9 7.6h.1M13 7.6h.1M21.5 7.6h2"/>',
  lamp: '<path d="M16 4a8 8 0 0 1 4.8 14.4c-.8.6-1.3 1.5-1.3 2.5V22h-7v-1.1c0-1-.5-1.9-1.3-2.5A8 8 0 0 1 16 4z"/><path d="M12.8 25.5h6.4M14 28.5h4"/>',
  tv: '<rect x="3.5" y="6" width="25" height="16" rx="2.5"/><path d="M11 27h10M16 22v5"/>',
  ac: '<rect x="3.5" y="6" width="25" height="10" rx="3"/><path d="M8 12.5h16M9 20c0 2-1.5 2.5-1.5 4.5M16 20v5M23 20c0 2 1.5 2.5 1.5 4.5"/>',
};

const TEXT = {
  en: {
    title: "Smart Home", connecting: "Connecting", online: "Connected", offline: "Board not reachable", demo: "Preview, no board",
    warning: "220 V mains voltage is hazardous. The loads must be wired by a qualified person, inside a closed enclosure.",
    "of-four": "of 4 loads are on", "all-off": "All off", how: "Two ways to switch",
    "how-touch": "Touch the metal pad of a load: one touch switches it, and the page follows within a second.",
    "how-page": "Use the switches on this page from any phone, tablet or computer on the same network.",
    "how-hold": "Hold any pad for three seconds to switch everything off.",
    "how-oven": "The oven channel switches itself off after 60 minutes.",
    oven: "Oven", lamp: "Lamp", tv: "TV", ac: "Air conditioner",
    on: "On", off: "Off", for: "for", left: "switches off in", min: "min", sec: "s",
    by: { touch: "by touch pad", web: "from the page", timer: "by the safety timer", none: "" },
    pad: { ready: "Touch pad ready", touched: "Touch pad pressed", disabled: "Touch pad not detected" },
    board: (s) => `Firmware ${s.version} · ${s.network.mode === "station" ? "home network" : "own Wi-Fi network"} · ${s.network.ip} · running ${duration(s.uptime, "en")}`,
    other: "العربية",
  },
  ar: {
    title: "المنزل الذكي", connecting: "جارٍ الاتصال", online: "متصل", offline: "اللوحة غير متاحة", demo: "معاينة بدون لوحة",
    warning: "جهد الشبكة 220 فولت خطير. يجب أن يوصّل الأحمال شخص مؤهَّل، داخل علبة مغلقة.",
    "of-four": "من 4 أحمال تعمل الآن", "all-off": "إطفاء الكل", how: "طريقتان للتحكم",
    "how-touch": "المس القطعة المعدنية الخاصة بالحمل: لمسة واحدة تبدّل حالته، وتتبعها الصفحة خلال ثانية.",
    "how-page": "استعمل المفاتيح في هذه الصفحة من أي هاتف أو لوح أو حاسوب على الشبكة نفسها.",
    "how-hold": "اضغط مطوّلًا ثلاث ثوانٍ على أي قطعة لإطفاء كل الأحمال.",
    "how-oven": "قناة الفرن تنطفئ تلقائيًا بعد 60 دقيقة.",
    oven: "الفرن", lamp: "المصباح", tv: "التلفاز", ac: "المكيّف",
    on: "يعمل", off: "متوقف", for: "منذ", left: "ينطفئ بعد", min: "د", sec: "ث",
    by: { touch: "باللمس", web: "من الصفحة", timer: "بمؤقّت الأمان", none: "" },
    pad: { ready: "قطعة اللمس جاهزة", touched: "قطعة اللمس مضغوطة", disabled: "قطعة اللمس غير مكتشفة" },
    board: (s) => `البرنامج ${s.version} · ${s.network.mode === "station" ? "شبكة المنزل" : "شبكة اللوحة الخاصة"} · ${s.network.ip} · يعمل منذ ${duration(s.uptime, "ar")}`,
    other: "English",
  },
};

let language = "en";
let lastState = null;
let linkState = "wait";
// Preview mode: the page was opened from a file or with ?demo, so there is no board to talk to.
const demo = location.protocol === "file:" || new URLSearchParams(location.search).has("demo");

try { language = localStorage.getItem("language") === "ar" ? "ar" : "en"; } catch (error) { /* private mode: keep English */ }

function duration(seconds, lang) {
  const t = TEXT[lang];
  const minutes = Math.floor(seconds / 60);
  return minutes >= 1 ? `${minutes} ${t.min}` : `${seconds} ${t.sec}`;
}

function applyLanguage() {
  const t = TEXT[language];
  document.documentElement.lang = language;
  document.documentElement.dir = language === "ar" ? "rtl" : "ltr";   // Arabic reads right to left.
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    const value = t[node.dataset.i18n];
    if (typeof value === "string") node.textContent = value;
  });
  document.getElementById("language").textContent = t.other;
  setLink(linkState);
  if (lastState) render(lastState);
}

function setLink(state) {
  linkState = state;
  const t = TEXT[language];
  document.getElementById("link").dataset.state = state;
  document.getElementById("link-text").textContent = { wait: t.connecting, on: t.online, off: t.offline, demo: t.demo }[state];
  // The shared Web Control App notice follows the real link: an offline copy of the page is never shown as connected.
  if (window.NanoKitApp && (state === "on" || state === "off")) window.NanoKitApp.connected(state === "on");
}

function buildCard(device) {
  const card = document.createElement("article");
  card.className = "card";
  card.dataset.id = device.id;
  card.innerHTML = `
    <svg class="icon" viewBox="0 0 32 32" aria-hidden="true">${ICONS[device.id] || ICONS.lamp}</svg>
    <div>
      <h3></h3>
      <p class="state"></p>
      <span class="pad"><i></i><span></span></span>
    </div>
    <button class="switch" type="button" role="switch" aria-checked="false"></button>`;
  card.querySelector(".switch").addEventListener("click", () => {
    const current = lastState && lastState.devices.find((item) => item.id === device.id);
    send("/api/device", `id=${encodeURIComponent(device.id)}&state=${current && current.on ? "off" : "on"}`);
  });
  document.getElementById("devices").appendChild(card);
  return card;
}

function render(state) {
  lastState = state;
  const t = TEXT[language];
  let count = 0;
  state.devices.forEach((device) => {
    const card = document.querySelector(`.card[data-id="${device.id}"]`) || buildCard(device);
    const name = t[device.id] || device.id;
    if (device.on) count += 1;
    card.classList.toggle("on", device.on);
    card.querySelector("h3").textContent = name;
    let line = device.on ? `${t.on} · ${t.for} ${duration(device.onSeconds, language)}` : t.off;
    if (device.on && device.remainingSeconds > 0) line += ` · ${t.left} ${duration(device.remainingSeconds, language)}`;
    if (t.by[device.source]) line += ` · ${t.by[device.source]}`;
    card.querySelector(".state").textContent = line;
    const pad = card.querySelector(".pad");
    pad.dataset.pad = device.pad;
    pad.lastElementChild.textContent = t.pad[device.pad] || "";
    const button = card.querySelector(".switch");
    button.setAttribute("aria-checked", String(device.on));
    button.setAttribute("aria-label", name);
  });
  document.getElementById("count").textContent = String(count);
  document.getElementById("board").textContent = t.board(state);
}

// ---- Talking to the board -----------------------------------------------------------------------------------------
async function request(path, options) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const response = await fetch(path, { cache: "no-store", signal: controller.signal, ...options });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return await response.json();
  } finally {
    clearTimeout(timer);
  }
}

async function refresh() {
  if (demo) return render(demoStep());
  try {
    render(await request("/api/state"));
    setLink("on");
  } catch (error) {
    setLink("off");                                   // Keep the last known state on screen, but say it may be stale.
  }
}

async function send(path, body) {
  if (demo) return render(demoStep(path, body));
  try {
    render(await request(path, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body }));
    setLink("on");
  } catch (error) {
    setLink("off");
  }
}

// ---- Preview without a board ------------------------------------------------------------------------------------
const demoState = {
  version: "1.0.0", uptime: 0, network: { mode: "access-point", ip: "192.168.4.1" },
  devices: ["oven", "lamp", "tv", "ac"].map((id) => ({
    id, on: id === "lamp", source: id === "lamp" ? "touch" : "none", onSeconds: id === "lamp" ? 95 : 0,
    autoOffMinutes: id === "oven" ? 60 : 0, remainingSeconds: 0, pad: "ready", padValue: 40, padRest: 42,
  })),
};

function demoStep(path, body) {
  if (path === "/api/all-off") demoState.devices.forEach((device) => { device.on = false; device.source = "web"; device.onSeconds = 0; });
  if (path === "/api/device") {
    const args = new URLSearchParams(body);
    const device = demoState.devices.find((item) => item.id === args.get("id"));
    if (device) { device.on = args.get("state") === "on"; device.source = "web"; device.onSeconds = 0; }
  }
  if (!path) {
    demoState.uptime += 1;
    demoState.devices.forEach((device) => { if (device.on) device.onSeconds += 1; });
  }
  demoState.devices.forEach((device) => {
    device.remainingSeconds = device.on && device.autoOffMinutes ? Math.max(0, device.autoOffMinutes * 60 - device.onSeconds) : 0;
  });
  return demoState;
}

// ---- Start ------------------------------------------------------------------------------------------------------
document.getElementById("language").addEventListener("click", () => {
  language = language === "en" ? "ar" : "en";
  try { localStorage.setItem("language", language); } catch (error) { /* not stored: the choice lasts until reload */ }
  applyLanguage();
});
document.getElementById("all-off").addEventListener("click", () => send("/api/all-off", ""));

applyLanguage();
if (demo) setLink("demo");
refresh();
setInterval(refresh, POLL_MS);
