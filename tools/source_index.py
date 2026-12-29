#!/usr/bin/env python3
# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Source index of Circuit Studio: which lines of a project's firmware belong to which part of its circuit.

For every project with a nanokit.yaml this tool reads the PlatformIO source roots of each firmware target and writes
one data file that the Code panel, Guided Debug and Live Trace of Circuit Studio read:

    python tools/source_index.py                      write docs/circuit-studio/code/ (not committed)
    python tools/source_index.py --out _site/circuit-studio/code --commit <sha>      what the deploy workflow runs
    python tools/source_index.py --check              validate only; exit 1 on a stale or ambiguous mapping
    python tools/source_index.py --project <folder>   one project

Where the links come from, so that no line number is ever written by hand:

1. The manifest. Every pin with a `symbol:` is searched in the sources: the line that defines the constant and every
   line that uses it are linked to that pin, its component and its wire. Genius already proves that the constant
   holds the GPIO of the manifest.
2. The trace file `nanokit.trace.yaml` next to the manifest (optional). It names places in the source by their
   text (`find:`), never by number. This tool turns each into a line range and fails when the text is missing or
   occurs more than once. The same file holds the guided scenarios and the patterns of the Serial messages that
   the firmware really prints.

Only files that belong to the repository (tracked by Git, or new and not ignored), with a source suffix and without a
secret-looking name, are published. A project that
builds on another one (`hardware_from:`) uses that project's trace file, so both show the same mapping.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "genius"))
import manifest_reference  # noqa: E402  (hardware shared between two projects)

VERSION = "1.0.0"
MANIFEST_NAME = "nanokit.yaml"
TRACE_NAME = "nanokit.trace.yaml"
REGISTRY = ROOT / "registry" / "nanokit-esp32.yaml"
DEFAULT_OUT = ROOT / "docs" / "circuit-studio" / "code"
COVERAGE = ROOT / "docs" / "circuit-studio" / "coverage.md"
AREAS = (
    ("examples_on_platformio_and_circuit_studio", "Examples on PlatformIO & Circuit Studio"),
    ("applications_on_platformio_and_circuit_studio", "Applications on PlatformIO & Circuit Studio"),
    ("open_source_projects_on_platformio_and_circuit_studio", "Open Source Projects on PlatformIO & Circuit Studio"),
    ("graduation_projects_for_universities_and_institutes", "Graduation Projects for Universities and Institutes"),
)
SOURCE_SUFFIXES = {".cpp", ".h", ".hpp", ".c", ".ino"}
PRIVATE_NAME = re.compile(r"secret|credential|password|private|\.local\.", re.IGNORECASE)
MAX_FILE_BYTES = 200_000
JTAG_PINS = {12: "MTDI", 13: "MTCK", 14: "MTMS", 15: "MTDO"}      # ESP32 JTAG signals and their GPIO
CREDIT = "© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir"


class Problems(list):
    """Errors of one project. A project with any error is not published and fails --check."""

    def add(self, where: str, message: str) -> None:
        self.append(f"{where}: {message}")


def _yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def tracked_files() -> set[str] | None:
    """Repository-relative names of the files that belong to the repository, or None outside a Git checkout.

    That is what Git tracks plus what it would add: a new project is indexed before its first commit, and a file
    that .gitignore keeps out (a local secrets.h, a build folder) is never published.
    """
    try:
        listed = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return {name for name in listed.stdout.decode("utf-8", "replace").split("\0") if name}


def discover(only: list[str] | None = None) -> list[Path]:
    if only:
        return [(ROOT / item).resolve() for item in only]
    folders: list[Path] = []
    for area, _ in AREAS:
        folders.extend(sorted(p.parent for p in (ROOT / area).rglob(MANIFEST_NAME)))
    return folders


def area_title(relative: str) -> str:
    return next((title for area, title in AREAS if relative.startswith(area + "/")), "Other projects")


# ------------------------------------------------------------------------------------------------- sources

def read_sources(base: Path, roots: list[str], tracked: set[str] | None) -> list[dict[str, Any]]:
    """The publishable source files of one firmware target, in a stable order, with LF line ends."""
    files: list[dict[str, Any]] = []
    for root in roots:
        folder = base / root
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*")):
            relative = path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else ""
            if (not path.is_file() or path.suffix.lower() not in SOURCE_SUFFIXES or PRIVATE_NAME.search(path.name)
                    or not relative or (tracked is not None and relative not in tracked) or path.stat().st_size > MAX_FILE_BYTES):
                continue
            text = path.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
            files.append({"path": path.relative_to(base).as_posix(), "repository": relative,
                          "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(), "text": text})
    return files


def code_part(line: str) -> str:
    """The line without its // comment, so that a name mentioned in a comment is not taken for a use."""
    return line.split("//", 1)[0]


def symbol_places(files: list[dict[str, Any]], symbol: str) -> list[dict[str, Any]]:
    name = symbol.split("[", 1)[0]
    pattern = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])")
    definition = re.compile(r"(#\s*define\s+" + re.escape(name) + r"\b|\b" + re.escape(name) + r"\s*(\[[^\]]*\])?\s*(=|\{))")
    places: list[dict[str, Any]] = []
    for file in files:
        for number, line in enumerate(file["text"].split("\n"), start=1):
            code = code_part(line)
            if pattern.search(code):
                role = "definition" if definition.search(code) and not any(p["role"] == "definition" for p in places) else "use"
                places.append({"file": file["path"], "line": number, "end": number, "role": role})
    return places


# ------------------------------------------------------------------------------------------------ manifest

def board_pins() -> dict[int, int]:
    """GPIO -> header pin number, from the board registry."""
    table: dict[int, int] = {}
    for pin in (_yaml(REGISTRY) or {}).get("pins") or []:
        number = pin.get("pin", pin.get("header", pin.get("number")))
        if pin.get("gpio") is not None and number is not None:
            table[int(pin["gpio"])] = int(number)
    return table


def firmware_targets(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return list(manifest.get("firmware") or []) or [{"id": "main", "path": ".", "code_roots": ["src", "include"]}]


def pin_owners(manifest: dict[str, Any], default_target: str) -> list[dict[str, Any]]:
    """Every manifest pin that reaches the board: components directly, bus pins through each device on the bus."""
    rows: list[dict[str, Any]] = []
    components = manifest.get("components") or []
    for component in components:
        for pin in component.get("pins") or []:
            if pin.get("gpio") is None:
                continue
            rows.append({"target": str(component.get("firmware") or default_target), "component": str(component["id"]),
                         "name": str(component.get("name") or component["id"]), "status": str(component.get("status", "confirmed")),
                         "pin": str(pin.get("pin")), "gpio": int(pin["gpio"]), "direction": str(pin.get("dir", "")),
                         "type": str(pin.get("type", "")), "symbol": pin.get("symbol"), "note": str(pin.get("note") or "")})
    for bus in manifest.get("buses") or []:
        users = [c for c in components if c.get("bus") == bus.get("id")]
        for pin in bus.get("pins") or []:
            if pin.get("gpio") is None:
                continue
            rows.append({"target": str(bus.get("firmware") or default_target), "component": str(bus["id"]),
                         "name": f"{str(bus.get('type', 'bus')).upper()} bus {bus['id']}", "status": str(bus.get("status", "confirmed")),
                         "pin": str(pin.get("role")), "gpio": int(pin["gpio"]), "direction": "bidir", "type": str(bus.get("type", "")),
                         "symbol": pin.get("symbol"), "note": str(pin.get("note") or ""),
                         "shared_by": [str(c["id"]) for c in users]})
    return rows


def parse_part(reference: str, manifest: dict[str, Any], problems: Problems, where: str) -> dict[str, Any] | None:
    """`component` or `component.Pin name` -> what the circuit view needs to find the card and the wire."""
    component_id, _, pin_name = str(reference).partition(".")
    component = next((c for c in manifest.get("components") or [] if str(c.get("id")) == component_id), None)
    if component is None:
        problems.add(where, f"part {reference!r}: no component {component_id!r} in the manifest.")
        return None
    if not pin_name:
        return {"component": component_id, "pin": None, "gpio": None, "target": str(component.get("firmware") or "")}
    pin = next((p for p in component.get("pins") or [] if str(p.get("pin")) == pin_name), None)
    if pin is None:
        known = ", ".join(str(p.get("pin")) for p in component.get("pins") or [])
        problems.add(where, f"part {reference!r}: component {component_id!r} has no pin {pin_name!r} (it has: {known}).")
        return None
    return {"component": component_id, "pin": pin_name, "gpio": pin.get("gpio"), "target": str(component.get("firmware") or "")}


# ---------------------------------------------------------------------------------------------- trace file

def resolve_anchor(anchor_id: str, anchor: dict[str, Any], targets: dict[str, dict[str, Any]], default_target: str,
                   manifest: dict[str, Any], problems: Problems) -> dict[str, Any] | None:
    where = f"anchor {anchor_id}"
    target_id = str(anchor.get("target") or default_target)
    target = targets.get(target_id)
    if target is None:
        problems.add(where, f"unknown firmware target {target_id!r}.")
        return None
    file = next((f for f in target["files"] if f["path"] == anchor.get("file")), None)
    if file is None:
        problems.add(where, f"file {anchor.get('file')!r} is not a published source file of target {target_id!r}.")
        return None
    wanted = str(anchor.get("find") or "")
    if not wanted.strip() or "\n" in wanted:
        problems.add(where, "`find` must be one line of source text.")
        return None
    lines = file["text"].split("\n")
    hits = [number for number, line in enumerate(lines, start=1) if wanted in line]
    occurrence = anchor.get("occurrence")
    if not hits:
        problems.add(where, f"text not found in {file['path']}: {wanted!r}. The source changed; update `find`.")
        return None
    if occurrence is None and len(hits) > 1:
        problems.add(where, f"text occurs {len(hits)} times in {file['path']} (lines {', '.join(map(str, hits[:6]))}): make `find` longer or add `occurrence`.")
        return None
    if occurrence is not None and not 1 <= int(occurrence) <= len(hits):
        problems.add(where, f"`occurrence: {occurrence}` but the text occurs {len(hits)} times in {file['path']}.")
        return None
    start = hits[int(occurrence) - 1] if occurrence is not None else hits[0]
    end = start
    if anchor.get("through"):
        closing = next((n for n in range(start, len(lines) + 1) if str(anchor["through"]) in lines[n - 1]), None)
        if closing is None:
            problems.add(where, f"`through` text not found after line {start} of {file['path']}: {anchor['through']!r}.")
            return None
        end = closing
    elif anchor.get("lines"):
        end = min(len(lines), start + int(anchor["lines"]) - 1)
    parts = [p for p in (parse_part(r, manifest, problems, where) for r in anchor.get("parts") or []) if p]
    return {"target": target_id, "file": file["path"], "line": start, "end": end,
            "title": str(anchor.get("title") or anchor_id), "parts": parts}


def js_pattern_to_python(pattern: str) -> str:
    """The trace file writes regular expressions as a browser reads them; Python names groups differently."""
    return re.sub(r"\(\?<(?![=!])", "(?P<", pattern)


def resolve_trace(trace: dict[str, Any], targets: dict[str, dict[str, Any]], default_target: str, manifest: dict[str, Any],
                  problems: Problems) -> dict[str, Any]:
    anchors: dict[str, dict[str, Any]] = {}
    for anchor_id, anchor in (trace.get("anchors") or {}).items():
        resolved = resolve_anchor(str(anchor_id), anchor or {}, targets, default_target, manifest, problems)
        if resolved:
            anchors[str(anchor_id)] = resolved

    variables = {str(name): {"unit": str((info or {}).get("unit") or ""), "note": str((info or {}).get("note") or "")}
                 for name, info in (trace.get("variables") or {}).items()}

    scenarios: list[dict[str, Any]] = []
    for scenario in trace.get("scenarios") or []:
        where = f"scenario {scenario.get('id')}"
        snapshot: dict[str, Any] = dict(scenario.get("start_values") or {})
        steps: list[dict[str, Any]] = []
        # What the scenario is about. A step shows its own parts, else those of its place in the code, else these,
        # so the circuit never goes blank in the middle of a walkthrough.
        about = [p for p in (parse_part(r, manifest, problems, where) for r in scenario.get("parts") or []) if p]
        for number, step in enumerate(scenario.get("steps") or [], start=1):
            here = f"{where} step {number}"
            if step.get("at") not in anchors:
                problems.add(here, f"`at: {step.get('at')}` is not a resolved anchor.")
                continue
            changed = sorted((step.get("set") or {}).keys())
            snapshot = {**snapshot, **(step.get("set") or {})}
            for name in snapshot:
                if name not in variables:
                    problems.add(here, f"value {name!r} is not described under `variables`.")
            parts = [p for p in (parse_part(r, manifest, problems, here) for r in step.get("parts") or []) if p]
            signals = []
            for reference, level in (step.get("signal") or {}).items():
                part = parse_part(reference, manifest, problems, here)
                if part:
                    signals.append({**part, "level": str(level)})
            entry: dict[str, Any] = {"at": str(step["at"]), "say": str(step.get("say") or "").strip(), "values": dict(snapshot),
                                     "changed": [str(c) for c in changed], "parts": parts or anchors[step["at"]]["parts"] or about, "signals": signals}
            if step.get("ask"):
                ask = step["ask"]
                options = [str(o) for o in ask.get("options") or []]
                if len(options) < 2 or not 0 <= int(ask.get("answer", -1)) < len(options):
                    problems.add(here, "`ask` needs at least two options and an `answer` index that names one of them.")
                else:
                    entry["ask"] = {"question": str(ask.get("question") or ""), "options": options, "answer": int(ask["answer"]),
                                    "why": str(ask.get("why") or "").strip()}
            steps.append(entry)
        if not steps:
            problems.add(where, "has no usable step.")
            continue
        scenarios.append({"id": str(scenario["id"]), "title": str(scenario.get("title") or scenario["id"]),
                          "summary": str(scenario.get("summary") or "").strip(), "start": str(scenario.get("start") or "").strip(),
                          "outcome": str(scenario.get("outcome") or "").strip(), "data": "illustrative", "steps": steps})

    live: list[dict[str, Any]] = []
    for rule in trace.get("live") or []:
        where = f"live rule {rule.get('id')}"
        pattern = str(rule.get("match") or "")
        try:
            compiled = re.compile(js_pattern_to_python(pattern))
        except re.error as error:
            problems.add(where, f"pattern does not compile: {error}.")
            continue
        examples = [str(e) for e in rule.get("examples") or []]
        if not examples:
            problems.add(where, "needs at least one `examples` line copied from the firmware's Serial output.")
        for example in examples:
            if not compiled.search(example):
                problems.add(where, f"example does not match its own pattern: {example!r}.")
        if rule.get("anchor") and rule["anchor"] not in anchors:
            problems.add(where, f"`anchor: {rule['anchor']}` is not a resolved anchor.")
        part = None
        if rule.get("part"):
            spec = rule["part"]
            pins = {}
            for value, pin_name in (spec.get("pins") or {}).items():
                resolved = parse_part(f"{spec.get('component')}.{pin_name}", manifest, problems, where)
                if resolved:
                    pins[str(value)] = resolved
            base = parse_part(str(spec.get("component")), manifest, problems, where)
            part = {"component": str(spec.get("component")), "by": str(spec.get("by") or ""), "pins": pins,
                    "target": (base or {}).get("target", "")}
        live.append({"id": str(rule["id"]), "title": str(rule.get("title") or rule["id"]), "match": pattern,
                     "text": str(rule.get("text") or "").strip(), "anchor": rule.get("anchor"), "part": part,
                     "state": str(rule.get("state") or ""), "evidence": str(rule.get("evidence") or "").strip(), "examples": examples})
    return {"anchors": anchors, "variables": variables, "scenarios": scenarios, "live": live}


# ------------------------------------------------------------------------------------------------- project

def build_project(folder: Path, tracked: set[str] | None, pins_of_board: dict[int, int], commit: str | None) -> tuple[dict[str, Any], Problems]:
    problems = Problems()
    relative = folder.relative_to(ROOT).as_posix()
    manifest, shared_from, errors = manifest_reference.resolve(folder, _yaml(folder / MANIFEST_NAME) or {})
    for message in errors:
        problems.add("manifest", message)
    firmwares = firmware_targets(manifest)
    default_target = str(firmwares[0].get("id", "main"))

    targets: dict[str, dict[str, Any]] = {}
    for firmware in firmwares:
        base = manifest_reference.sources_folder(folder, firmware)
        files = read_sources(base, [str(r) for r in firmware.get("code_roots") or ["src", "include"]], tracked)
        targets[str(firmware.get("id", "main"))] = {
            "id": str(firmware.get("id", "main")), "name": str(firmware.get("name") or ""),
            "build": (folder / str(firmware.get("path") or ".")).resolve().relative_to(ROOT).as_posix(),
            "root": base.relative_to(ROOT).as_posix() if base.is_relative_to(ROOT) else "", "files": files}

    links: list[dict[str, Any]] = []
    for owner in pin_owners(manifest, default_target):
        target = targets.get(owner["target"])
        if not owner.get("symbol") or target is None:
            continue
        places = symbol_places(target["files"], str(owner["symbol"]))
        if not places:
            continue                      # Genius reports a symbol that is missing from the sources
        links.append({"id": f"pin:{owner['component']}:{owner['pin']}", "origin": "manifest", "target": owner["target"],
                      "title": f"{owner['name']} · {owner['pin']}", "symbol": str(owner["symbol"]), "gpio": owner["gpio"],
                      "board_pin": pins_of_board.get(owner["gpio"]), "status": owner["status"], "direction": owner["direction"],
                      "note": owner["note"],
                      "parts": [{"component": owner["component"], "pin": owner["pin"], "gpio": owner["gpio"], "target": owner["target"]}]
                      + [{"component": user, "pin": None, "gpio": owner["gpio"], "target": owner["target"]} for user in owner.get("shared_by", [])],
                      "places": places})

    trace_file = folder / TRACE_NAME
    if not trace_file.is_file() and shared_from:
        trace_file = shared_from[0].parent / TRACE_NAME          # the project this one builds on
    trace: dict[str, Any] = {"anchors": {}, "variables": {}, "scenarios": [], "live": []}
    if trace_file.is_file():
        raw = _yaml(trace_file) or {}
        if raw.get("trace") != 1:
            problems.add(TRACE_NAME, "`trace: 1` is required at the top.")
        trace = resolve_trace(raw, targets, default_target, manifest, problems)
        for anchor_id, anchor in trace["anchors"].items():
            if anchor["parts"]:
                links.append({"id": f"anchor:{anchor_id}", "origin": "trace", "target": anchor["target"], "title": anchor["title"],
                              "parts": anchor["parts"],
                              "places": [{"file": anchor["file"], "line": anchor["line"], "end": anchor["end"], "role": "behaviour"}]})

    jtag: dict[str, list[str]] = {}
    for owner in pin_owners(manifest, default_target):
        if owner["gpio"] in JTAG_PINS:
            jtag.setdefault(owner["target"], []).append(
                f"{JTAG_PINS[owner['gpio']]} (Pin {pins_of_board.get(owner['gpio'], '?')} / GPIO{owner['gpio']}) is used by {owner['name']} · {owner['pin']}")

    digest = hashlib.sha256()
    for target in targets.values():
        for file in target["files"]:
            digest.update(f"{target['id']}/{file['path']}:{file['sha256']}\n".encode("utf-8"))
    data = {
        "project": relative, "name": str(manifest.get("name") or folder.name), "area": area_title(relative),
        "status": str(manifest.get("status") or ""),
        "revision": {"commit": commit, "sources": digest.hexdigest()[:16]},
        "trace_file": trace_file.relative_to(ROOT).as_posix() if trace_file.is_file() else None,
        "targets": list(targets.values()), "links": links, **trace,
        "hardware_debug": {"jtag_pins": {f"GPIO{gpio}": f"{name} · Pin {pins_of_board.get(gpio, '?')}" for gpio, name in JTAG_PINS.items()},
                           "conflicts": jtag},
    }
    return data, problems


def summary(data: dict[str, Any]) -> dict[str, Any]:
    files = sum(len(t["files"]) for t in data["targets"])
    steps = sum(len(s["steps"]) for s in data["scenarios"])
    return {"name": data["name"], "area": data["area"], "targets": len(data["targets"]), "files": files,
            "pin_links": sum(1 for l in data["links"] if l["origin"] == "manifest"), "anchors": len(data["anchors"]),
            "scenarios": len(data["scenarios"]), "steps": steps, "live_rules": len(data["live"]),
            "jtag_conflicts": sum(len(v) for v in data["hardware_debug"]["conflicts"].values()),
            "sources": data["revision"]["sources"]}


def coverage_text(rows: dict[str, dict[str, Any]]) -> str:
    lines = ["# Code, Guided Debug and Live Trace - Coverage", "", f"**{CREDIT}**", "",
             "Generated by `python tools/source_index.py`. Do not edit: the tool writes this file from the sources, and `--check` fails when it is out of date.",
             "",
             "What each column means: **Source** is the number of published source files of all firmware targets. **Pin links** are links between a "
             "manifest pin and the lines that define or use its constant, found automatically. **Anchors** are places named in the project's "
             "`nanokit.trace.yaml`. **Guided** is the number of guided scenarios and their steps; their values are illustrative, never measured. "
             "**Live** is the number of Serial messages of the firmware that Live Trace understands. **JTAG pins** says whether the four JTAG pins "
             "of the ESP32 (GPIO12 to GPIO15) are free in the project's wiring; it is a statement about the manifest, not a tested debug session.",
             ""]
    for _, title in AREAS:
        mine = [(path, row) for path, row in rows.items() if row["area"] == title]
        if not mine:
            continue
        lines += [f"## {title}", "", "| Project | Targets | Source | Pin links | Anchors | Guided | Live | JTAG pins |", "|---|---:|---:|---:|---:|---|---:|---|"]
        for path, row in mine:
            guided = f"{row['scenarios']} ({row['steps']} steps)" if row["scenarios"] else "-"
            jtag = "free" if not row["jtag_conflicts"] else f"{row['jtag_conflicts']} in use"
            lines.append(f"| [{row['name']}](../../{path}/README.md) | {row['targets']} | {row['files']} | {row['pin_links']} | "
                         f"{row['anchors'] or '-'} | {guided} | {row['live_rules'] or '-'} | {jtag} |")
        lines.append("")
    lines += ["Hardware debugging (breakpoints, stepping, watch) is not part of Circuit Studio: see "
              "[Hardware debugging with PlatformIO](../software/hardware-debugging.md).", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project", action="append", help="project folder, relative to the repository (repeatable)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="folder for the data files")
    parser.add_argument("--commit", default=None, help="commit the data is built from (the deploy workflow passes it)")
    parser.add_argument("--check", action="store_true", help="validate and compare coverage.md; write nothing")
    arguments = parser.parse_args()

    tracked = tracked_files()
    pins_of_board = board_pins()
    rows: dict[str, dict[str, Any]] = {}
    failed = 0
    out = arguments.out if arguments.out.is_absolute() else (Path.cwd() / arguments.out)
    for folder in discover(arguments.project):
        if not (folder / MANIFEST_NAME).is_file():
            print(f"[FAIL] {folder}: no {MANIFEST_NAME}")
            failed += 1
            continue
        data, problems = build_project(folder, tracked, pins_of_board, arguments.commit)
        row = summary(data)
        if problems:
            failed += 1
            print(f"[FAIL] {data['project']}: {len(problems)} problem(s)")
            for problem in problems:
                print(f"    {problem}")
            continue
        rows[data["project"]] = row
        print(f"[OK] {data['project']}: {row['targets']} target(s), {row['files']} source file(s), {row['pin_links']} pin link(s), "
              f"{row['anchors']} anchor(s), {row['scenarios']} scenario(s), {row['live_rules']} live rule(s)")
        if not arguments.check:
            target = out / data["project"] / "code.json"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")

    everything = not arguments.project
    if everything:
        text = coverage_text(rows)
        current = COVERAGE.read_text(encoding="utf-8").replace("\r\n", "\n") if COVERAGE.exists() else ""
        if arguments.check:
            if current != text:
                failed += 1
                print(f"[FAIL] {COVERAGE.relative_to(ROOT).as_posix()} is out of date: run python tools/source_index.py")
        elif current != text:
            COVERAGE.write_text(text, encoding="utf-8", newline="\n")
    if not arguments.check:
        index = {"generator": f"source_index {VERSION}", "commit": arguments.commit,
                 "generated": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "projects": rows}
        out.mkdir(parents=True, exist_ok=True)
        if everything or not (out / "index.json").exists():
            (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(rows)} project(s) indexed, {failed} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
