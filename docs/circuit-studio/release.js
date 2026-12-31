// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// NanoKit Circuit Studio - one coherent release.
//
// The published site keeps every file of one deployment in its own directory, r/<release>/ (written by
// tools/site_release.py; the release is the commit the site was built from). The page names that directory in
// its script tags, and every script asks this file where its data lives. So a page always reads the catalog,
// the circuit views, the parts, the code index and the scripts of ONE deployment: either all of them arrive,
// or one is missing and the page knows that it is out of date. It can no longer run an old script on new data,
// which is what emptied the project list on 2026-12-29.
//
// When the page finds that it is out of date it fetches the current page once and reloads, without asking the
// visitor to press F5. It never does that while a design has unsaved changes or the board is being programmed
// or read (see `hold`), never more than once for the same published release, and never when the site cannot be
// reached at all. In those cases it says what happened and offers the next step.
//
// In a local copy (the repository served by a web server) there is no r/ directory and no release: files are
// read from this folder and always asked for fresh.

(() => {
  "use strict";

  const script = document.currentScript;
  const base = new URL(".", script && script.src ? script.src : window.location.href);
  const found = base.pathname.match(/\/r\/([A-Za-z0-9._-]+)\/$/);
  const id = found ? found[1] : "";
  const home = found ? new URL("../../", base) : base;          // the circuit-studio/ folder of the site
  const PREFIX = "nanokit.circuit-studio.";
  const holds = new Map();                                      // reason -> sentence shown to the visitor

  const box = (store) => ({
    get(key) { try { const raw = store().getItem(PREFIX + key); return raw === null ? null : JSON.parse(raw); } catch (error) { return null; } },
    set(key, value) { try { store().setItem(PREFIX + key, JSON.stringify(value)); return true; } catch (error) { return false; } },
    remove(key) { try { store().removeItem(PREFIX + key); } catch (error) { /* storage is switched off */ } },
  });
  const kept = box(() => window.localStorage);                  // survives a restart of the browser
  const session = box(() => window.sessionStorage);             // one tab

  const asset = (path) => new URL(path, base).href;             // a file of this release
  const site = (path) => new URL(path, home).href;              // a file beside the releases (release.json, ../firmware/)

  // ------------------------------------------------------------------------------------------- notices

  // One line above the work area. A notice has an id, so the code that raised it can take it away again.
  function notice(key, text, actions = []) {
    let bar = document.getElementById("cs-notices");
    if (!bar) {
      bar = document.createElement("div");
      bar.id = "cs-notices";
      bar.className = "cs-notices";
      const work = document.querySelector(".cs-bench");
      (work && work.parentNode ? work.parentNode : document.body).insertBefore(bar, work || document.body.firstChild);
    }
    clearNotice(key);
    const line = document.createElement("p");
    line.className = "cs-notice";
    line.dataset.notice = key;
    line.setAttribute("role", "status");
    line.append(document.createTextNode(text));
    for (const action of actions) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = action.label;
      button.addEventListener("click", action.run);
      line.append(" ", button);
    }
    bar.append(line);
    return line;
  }
  function clearNotice(key) {
    const bar = document.getElementById("cs-notices");
    if (bar) bar.querySelectorAll(`[data-notice="${key}"]`).forEach((line) => line.remove());
  }

  // ------------------------------------------------------------------------------------------ the server

  // What the site publishes right now. null in a local copy, and when the site cannot be reached.
  async function latest() {
    if (!id) return null;
    try {
      const response = await fetch(site("release.json"), { cache: "no-store" });
      if (!response.ok) return null;
      const info = await response.json();
      return info && typeof info.release === "string" && info.release ? info : null;
    } catch (error) {
      return null;
    }
  }

  // The page, or a file it needs, is not what the site publishes now. Decides what is safe to do about it.
  //   "current"    the site publishes this release: a reload would change nothing
  //   "unknown"    the site cannot be reached: nothing to reload from
  //   "held"       a newer release exists, but work is in progress; a notice offers the reload
  //   "tried"      this tab already reloaded for that release and still got the old page
  //   "reloading"  the current page was fetched and the tab is reloading
  async function recover() {
    const info = await latest();
    if (!info) return id ? "unknown" : "current";
    if (info.release === id) return "current";
    const reload = async () => {
      session.set("reloaded-for", info.release);
      try { await fetch(window.location.pathname + window.location.search, { cache: "reload" }); } catch (error) { /* the reload below still tries */ }
      window.location.reload();
    };
    if (holds.size) {
      notice("release", `A newer version of Circuit Studio was published. ${[...holds.values()][0]} Reload when you are ready.`,
        [{ label: "Reload now", run: reload }]);
      return "held";
    }
    if (session.get("reloaded-for") === info.release) {
      notice("release", "A newer version of Circuit Studio was published, but this browser still receives the previous page. It usually arrives within ten minutes.",
        [{ label: "Try again", run: () => { session.remove("reloaded-for"); reload(); } }]);
      return "tried";
    }
    await reload();
    return "reloading";
  }

  // ------------------------------------------------------------------------------------------- fetching

  // One file of this release. A failure is tried once more past the browser cache, then reported with a kind:
  // "missing" (HTTP 404: the release is gone from the site), "http", "network" or "parse".
  async function get(path, read) {
    let last = null;
    for (const cache of id ? ["default", "reload"] : ["no-cache", "no-cache"]) {
      try {
        const response = await fetch(asset(path), { cache });
        if (!response.ok) {
          const error = new Error(`HTTP ${response.status}`);
          error.kind = response.status === 404 ? "missing" : "http";
          throw error;
        }
        return await read(response);
      } catch (error) {
        if (!error.kind) error.kind = error instanceof SyntaxError ? "parse" : "network";
        last = error;
      }
    }
    throw last;
  }
  const getJSON = (path) => get(path, (response) => response.json());
  const getText = (path) => get(path, (response) => response.text());

  // Work that a reload would destroy: an unsaved design, an upload, an open Serial monitor.
  function hold(reason, sentence) { holds.set(reason, sentence); }
  function release(reason) { holds.delete(reason); }

  window.nanokitRelease = {
    id, published: Boolean(id), base: base.href, home: home.href,
    asset, site, getJSON, getText, latest, recover, hold, release, holding: () => [...holds.keys()],
    notice, clearNotice, kept, session,
  };

  // A page that reloaded and is now current drops its marker, so a later release may reload once again.
  if (id && session.get("reloaded-for") === id) session.remove("reloaded-for");
})();
