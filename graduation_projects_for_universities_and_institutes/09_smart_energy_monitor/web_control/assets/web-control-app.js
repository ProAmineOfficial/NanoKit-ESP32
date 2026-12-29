// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Web Control App - shared by every NanoKit web interface, identical in every project.
// One interface, two ways to open it: in the browser (Web Control) or as an installed app (Web Control App).
// This file adds a small "App" control with both choices, registers the service worker where the browser
// allows one, and says plainly when the page shown is an offline copy. It never stands between the user and
// the interface: without it, or when installing is not possible, the page works exactly the same.
//
// Use: <link rel="stylesheet" href="assets/web-control-app.css"> and <script src="assets/web-control-app.js" defer></script>.
// Put <span data-web-control-app></span> where the control should sit; without it the control floats in a corner.
// A page may call NanoKitApp.connected(true | false) when it knows whether the board answers.
(function () {
  "use strict";

  const state = { prompt: null, installed: false, worker: "checking", offlineCopy: false, boardAnswers: null };
  const ui = {};

  const standalone = () => window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;

  function make(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text) element.textContent = text;
    return element;
  }

  // Which words to use for "add this page to the device". Menus differ between browsers and change over time,
  // so the text names the usual command and does not promise a result.
  function platform() {
    const agent = navigator.userAgent || "";
    const touchMac = /Macintosh/.test(agent) && navigator.maxTouchPoints > 1;       // iPadOS reports itself as a Mac.
    if (/iPhone|iPad|iPod/.test(agent) || touchMac) return "ios";
    if (/Android/.test(agent)) return "android";
    return "desktop";
  }

  const SHORTCUT_STEPS = {
    ios: "On iPhone or iPad: open this page in Safari, choose Share, then Add to Home Screen.",
    android: "On Android: open the browser menu and choose Add to Home screen (or Install app when it is offered).",
    desktop: "On a computer: use the install or shortcut command of your browser (in Chrome and Edge: menu, Save and share), or add a bookmark.",
  };

  // ---- service worker: only where the browser treats the address as secure -------------------------------------
  function startWorker() {
    // Plain http://192.168.4.1 lands here: on an address that is not secure the browser hides the service worker entirely.
    if (!window.isSecureContext) { state.worker = "insecure"; return; }
    if (!("serviceWorker" in navigator)) { state.worker = "unsupported"; return; }
    navigator.serviceWorker.addEventListener("message", (event) => {
      if (event.data && event.data.type === "nanokit-offline-copy") { state.offlineCopy = true; refresh(); }
    });
    navigator.serviceWorker.register("service-worker.js", { scope: "./" })
      .then(() => { state.worker = "on"; refresh(); })
      .catch(() => { state.worker = "failed"; refresh(); });
    probe();
    document.addEventListener("visibilitychange", () => { if (!document.hidden) probe(); });
  }

  // Is this page talking to the board, or is it the copy kept by the browser? One small request that the service
  // worker never answers itself gives the answer.
  function probe() {
    if (!navigator.serviceWorker.controller) return;       // No service worker in charge: the page came from the board.
    fetch("manifest.json?nanokit-probe=" + Date.now(), { cache: "no-store" })
      .then((response) => { if (!response.ok) throw new Error("no answer"); state.offlineCopy = false; refresh(); })
      .catch(() => { state.offlineCopy = true; refresh(); });
  }

  // ---- install prompt: kept until the user asks for it --------------------------------------------------------
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault();
    state.prompt = event;
    refresh();
  });
  window.addEventListener("appinstalled", () => { state.installed = true; state.prompt = null; refresh(); });

  async function install() {
    if (!state.prompt) return;
    const prompt = state.prompt;
    state.prompt = null;                                  // A prompt can be shown once.
    prompt.prompt();
    try { await prompt.userChoice; } catch (ignored) { /* The browser closed the prompt. */ }
    refresh();
  }

  // ---- the control and its sheet ---------------------------------------------------------------------------------
  function build() {
    ui.button = make("button", "wca-button", "App");
    ui.button.type = "button";
    ui.button.setAttribute("aria-haspopup", "dialog");
    ui.button.setAttribute("aria-label", "Web Control App: open or install");
    ui.button.addEventListener("click", open);
    const mount = document.querySelector("[data-web-control-app]");
    if (mount) mount.appendChild(ui.button);
    else { ui.button.classList.add("wca-floating"); document.body.appendChild(ui.button); }

    ui.sheet = make("dialog", "wca-sheet");
    ui.sheet.setAttribute("aria-labelledby", "wca-title");
    const title = make("h2", "wca-title", document.title || "NanoKit Web Control");
    title.id = "wca-title";
    ui.mode = make("p", "wca-mode");
    ui.openButton = make("button", "wca-action wca-primary", "Open Web Control");
    ui.openButton.type = "button";
    ui.openButton.addEventListener("click", close);
    ui.installButton = make("button", "wca-action", "Install Web Control App");
    ui.installButton.type = "button";
    ui.installButton.addEventListener("click", install);
    ui.help = make("p", "wca-help");
    ui.facts = make("ul", "wca-facts");
    const closeButton = make("button", "wca-close", "Close");
    closeButton.type = "button";
    closeButton.addEventListener("click", close);
    const actions = make("div", "wca-actions");
    actions.append(ui.openButton, ui.installButton);
    ui.sheet.append(title, ui.mode, actions, ui.help, ui.facts, closeButton);
    ui.sheet.addEventListener("click", (event) => { if (event.target === ui.sheet) close(); });   // A click beside the sheet closes it.
    document.body.appendChild(ui.sheet);

    ui.banner = make("div", "wca-banner");
    ui.banner.setAttribute("role", "status");
    ui.banner.hidden = true;
    const retry = make("button", "wca-retry", "Try again");
    retry.type = "button";
    retry.addEventListener("click", () => window.location.reload());
    ui.banner.append(make("span", "", "Offline copy of the interface: it is not connected to the NanoKit board. Commands are not sent or stored."), retry);
    document.body.appendChild(ui.banner);
  }

  function open() {
    refresh();
    if (typeof ui.sheet.showModal === "function") ui.sheet.showModal();
    else ui.sheet.setAttribute("open", "");               // Browsers without <dialog> still show the sheet.
  }

  function close() {
    if (typeof ui.sheet.close === "function" && ui.sheet.open) ui.sheet.close();
    else ui.sheet.removeAttribute("open");
  }

  function refresh() {
    if (!ui.sheet) return;
    const asApp = standalone();
    ui.mode.textContent = asApp ? "You are using the installed Web Control App." : "You are using Web Control in the browser.";
    ui.openButton.textContent = asApp ? "Continue" : "Open Web Control";
    ui.installButton.disabled = !state.prompt;
    ui.installButton.hidden = asApp || state.installed;
    if (asApp || state.installed) ui.help.textContent = "The app and the browser open the same interface at the same address.";
    else if (state.prompt) ui.help.textContent = "This browser can install the interface as an app. It opens the same page at the same address.";
    else if (state.worker === "insecure") {
      ui.help.textContent = "The board serves this page over plain HTTP on the local network. Browsers install full apps only from a secure (HTTPS) address, " +
        "so here you can add a shortcut instead. " + SHORTCUT_STEPS[platform()];
    } else ui.help.textContent = "This browser does not offer to install the page right now. " + SHORTCUT_STEPS[platform()];

    const worker = { on: "Offline copy of the interface: kept by this browser", insecure: "Offline copy of the interface: not available over plain HTTP",
                     unsupported: "Offline copy of the interface: not supported by this browser", failed: "Offline copy of the interface: could not be set up",
                     checking: "Offline copy of the interface: checking" }[state.worker];
    const board = state.boardAnswers === null ? null : (state.boardAnswers ? "NanoKit board: answering" : "NanoKit board: no answer");
    ui.facts.replaceChildren(...[worker, board, "Commands and live values always go straight to the board. Nothing is replayed later."]
      .filter(Boolean).map((line) => make("li", "", line)));
    ui.banner.hidden = !(state.offlineCopy && state.boardAnswers !== true);
  }

  window.NanoKitApp = {
    // A page tells the kit whether the board answers; a live board removes the offline notice.
    connected(answers) {
      state.boardAnswers = Boolean(answers);
      if (answers) state.offlineCopy = false;
      refresh();
    },
    open,
    state: () => Object.assign({ standalone: standalone() }, state, { prompt: Boolean(state.prompt) }),
  };

  function start() { build(); startWorker(); refresh(); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
