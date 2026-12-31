// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// NanoKit Circuit Studio - the project catalog.
//
// Turns studio-data.json into the list the page shows. It knows a project by its category id and its stable
// id, never by the name of a directory, so a renamed directory cannot empty the list:
//
//   - the page shipped before 2026-12-31 kept the four directory names in its own code and listed only projects
//     whose path started with one of them. When the directories were renamed, a visitor whose browser still
//     held that page received the new data, no path matched, and the list said "No project matches";
//   - here the categories come with the data (registry/catalog.yaml), a category this page has never heard of
//     is listed under its own heading, and data of an older or a newer layout is recognised for what it is.
//
// The file has no access to the page: it is plain functions over plain data, so the repository's tests run it
// with Node against old and new data (tools/tests/test_circuit_studio_catalog.py).

(function (root) {
  "use strict";

  const SUPPORTED_SCHEMA = 2;
  // Titles of the categories this page knows, for data that does not carry them (schema 1, before 2026-12-31).
  const KNOWN = [
    ["example", "Examples on PlatformIO & Circuit Studio"],
    ["application", "Applications on PlatformIO & Circuit Studio"],
    ["open_source", "Open Source Projects on PlatformIO & Circuit Studio"],
    ["graduation", "Graduation Projects for Universities and Institutes"],
  ];

  class CatalogError extends Error {
    constructor(kind, message) { super(message); this.name = "CatalogError"; this.kind = kind; }
  }

  const text = (value) => (typeof value === "string" ? value : "");
  const words = (value) => text(value).replace(/[-_]+/g, " ").replace(/\s+/g, " ").trim();
  const titleCase = (value) => words(value).replace(/\b[a-z]/g, (letter) => letter.toUpperCase());

  // One list of projects, however the data was laid out. Throws CatalogError("incompatible") for data this page
  // must not draw: no project list at all, or a schema newer than the page.
  function normalise(data) {
    if (!data || typeof data !== "object" || !Array.isArray(data.projects)) throw new CatalogError("incompatible", "The project data has no project list.");
    const schema = Number.isInteger(data.schema) ? data.schema : 1;
    if (schema > SUPPORTED_SCHEMA) throw new CatalogError("incompatible", `The project data uses layout ${schema}; this page understands layout ${SUPPORTED_SCHEMA}.`);

    const categories = [];
    const add = (id, title, folder, former) => {
      if (!id || categories.some((category) => category.id === id)) return;
      categories.push({ id, title: title || titleCase(id), folder: folder || "", former: former || [] });
    };
    if (Array.isArray(data.categories)) {
      for (const category of data.categories) {
        if (category && typeof category === "object") add(text(category.id), text(category.title), text(category.folder), (category.former_folders || []).map(text).filter(Boolean));
      }
    }
    for (const [id, title] of KNOWN) add(id, title, "", []);       // keeps the usual order when the data names none

    const byFolder = new Map();
    for (const category of categories) {
      if (category.folder) byFolder.set(category.folder, category.id);
      for (const former of category.former) byFolder.set(former, category.id);
    }

    const projects = [];
    const seen = new Set();
    for (const entry of data.projects) {
      if (!entry || typeof entry !== "object" || !text(entry.path) || seen.has(entry.path)) continue;
      seen.add(entry.path);
      const [folder, ...below] = entry.path.split("/");
      const slug = below.join("/") || folder;
      // The category the project states wins; the directory is only the fallback for data without categories.
      const stated = text(entry.category);
      const category = stated || byFolder.get(folder) || "";
      projects.push({
        ...entry,
        name: text(entry.name) || titleCase(slug.split("/").pop()),
        summary: text(entry.summary),
        category,
        known: categories.some((item) => item.id === category),
        folder,
        slug,
        id: text(entry.id) || `${category || "other"}/${slug}`,
        parts: Array.isArray(entry.parts) ? entry.parts : [],
      });
    }
    return { schema, release: text(data.release), categories, projects, board: data.board || { pins: [], power: {} } };
  }

  // The headings of the list with their projects. Every project of the model is in exactly one group when the
  // query is empty: a category the page does not know gets a heading of its own, it is never dropped.
  function groups(model, query) {
    const needle = text(query).trim().toLowerCase();
    const matches = (project) => !needle || `${project.name} ${project.summary}`.toLowerCase().includes(needle);
    const result = [];
    for (const category of model.categories) {
      const projects = model.projects.filter((project) => project.category === category.id && matches(project));
      if (projects.length) result.push({ id: category.id, title: category.title, projects, unknown: false });
    }
    const strangers = new Map();
    for (const project of model.projects) {
      if (project.known || !matches(project)) continue;
      const key = project.category || project.folder;
      if (!strangers.has(key)) strangers.set(key, []);
      strangers.get(key).push(project);
    }
    for (const [key, projects] of strangers) {
      result.push({ id: `other:${key}`, title: `Other projects: ${titleCase(key)}`, projects, unknown: true });
    }
    return result;
  }

  // Why the list is empty, in the three cases a visitor can do something different about.
  function listState(model, query) {
    if (!model.projects.length) return "empty";
    return groups(model, query).length ? "ok" : "no-match";
  }

  // The project an address means: its stable id, its path, a path with a directory name used before, or the
  // project folder alone when only one project has it. `canonical` is the path the address bar should show.
  function resolve(model, address) {
    let wanted = text(address).replace(/^#\/?/, "").replace(/\/+$/, "");
    try { wanted = decodeURIComponent(wanted); } catch (error) { /* keep it as written */ }
    if (!wanted) return null;
    const direct = model.projects.find((project) => project.path === wanted || project.id === wanted);
    if (direct) return { project: direct, canonical: direct.path, how: direct.path === wanted ? "path" : "id" };
    const [first, ...rest] = wanted.split("/");
    const below = rest.join("/");
    for (const category of model.categories) {
      if (!category.former.includes(first) && category.folder !== first && category.id !== first) continue;
      const moved = model.projects.find((project) => project.category === category.id && project.slug === below);
      if (moved) return { project: moved, canonical: moved.path, how: "migrated" };
    }
    const tail = model.projects.filter((project) => project.slug === (below || first) || project.slug.split("/").pop() === wanted.split("/").pop());
    if (tail.length === 1) return { project: tail[0], canonical: tail[0].path, how: "folder" };
    return null;
  }

  const api = { SUPPORTED_SCHEMA, CatalogError, normalise, groups, listState, resolve };
  root.nanokitCatalog = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
