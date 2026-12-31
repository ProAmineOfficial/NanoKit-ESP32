#!/usr/bin/env python3
# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The shared parts library: checks it, draws its models and writes what Circuit Studio reads.

Source of truth: registry/parts.yaml (what every type of part is) and the `part:` key of every component in a
project's nanokit.yaml (which type a card stands for). From those this tool writes, under docs/circuit-studio/:

    parts.json             the library for the page: names, terminals, cautions, where each model and preview is
    board.json             the board for the project editor: every Pin with what it can and cannot do, the rails,
                           and where the pads and the on-board parts are on the board picture
    board-top.webp         the board picture itself (a copy of the one the circuit views embed)
    parts/<id>.glb         the 3D model of a part (binary glTF, drawn by tools/parts3d from simple shapes)
    parts/<id>.webp        the same model as a transparent picture, for browsers without WebGL
    parts-coverage.md      which card of which project shows which part, and what is still missing

    python tools/parts_library.py            # write everything
    python tools/parts_library.py --check    # fail when a project or a generated file does not match the library

The models and pictures are binary files kept in Git, so the site needs no 3D software to be published. `--check`
compares a digest of everything they are made from with the one stored in parts.json; it does not redraw them.
Drawing needs numpy and Pillow; checking needs PyYAML only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "genius"))
sys.path.insert(0, str(ROOT / "tools" / "parts3d"))

import generate  # noqa: E402  (projects, registry, catalog)

PARTS_FILE = ROOT / "registry" / "parts.yaml"
STUDIO = ROOT / "docs" / "circuit-studio"
OUT_JSON = STUDIO / "parts.json"
OUT_BOARD = STUDIO / "board.json"
OUT_IMAGE = STUDIO / "board-top.webp"
OUT_DIR = STUDIO / "parts"
COVERAGE = STUDIO / "parts-coverage.md"
SCHEMA = 1
REPRESENTATIONS = {"model", "onboard", "none"}
FIDELITIES = {"illustrative", "nominal"}
PREVIEW_SIZE = (480, 360)
SIGNAL_TYPES = generate.VALID_SIGNAL_TYPES
CREDIT = f"© {generate.COPYRIGHT_YEAR} {generate.COPYRIGHT_HOLDER} · Created & Developed by {generate.AUTHOR}"


def load_library() -> tuple[list[dict[str, Any]], list[str]]:
    """The parts with the defaults filled in, and what is wrong with the file."""
    data = yaml.safe_load(PARTS_FILE.read_text(encoding="utf-8")) or {}
    defaults = data.get("defaults") or {}
    problems: list[str] = []
    parts: list[dict[str, Any]] = []
    seen: set[str] = set()
    aliases: dict[str, str] = {}
    rails = set(generate.load_registry().rails) | {"external"}
    try:
        import models                       # the model names a part may use
        known_models = set(models.MODELS)
    except ImportError:                     # numpy is not installed: names cannot be checked, drawing is impossible anyway
        known_models = None
    for raw in data.get("parts") or []:
        part = {**{k: v for k, v in defaults.items()}, **raw}
        pid = str(part.get("id") or "")
        if not pid or pid in seen or pid == "none" or pid != pid.lower() or " " in pid:
            problems.append(f"part id {pid!r} is missing, repeated or not lower-case-with-dashes")
            continue
        seen.add(pid)
        for key in ("name", "kind", "what", "representation"):
            if not part.get(key):
                problems.append(f"{pid}: `{key}` is required")
        if part.get("kind") not in generate.VALID_KINDS:
            problems.append(f"{pid}: kind {part.get('kind')!r} is not one of {sorted(generate.VALID_KINDS)}")
        representation = part.get("representation")
        if representation not in REPRESENTATIONS:
            problems.append(f"{pid}: representation must be one of {sorted(REPRESENTATIONS)}")
        if representation == "model":
            if part.get("fidelity") not in FIDELITIES:
                problems.append(f"{pid}: fidelity must be one of {sorted(FIDELITIES)}")
            if not part.get("model"):
                problems.append(f"{pid}: a part with a model names its function in tools/parts3d/models.py (`model:`)")
            elif known_models is not None and part["model"] not in known_models:
                problems.append(f"{pid}: model {part['model']!r} is not in tools/parts3d/models.py")
            if not part.get("verification") or not part.get("origin") or not part.get("license"):
                problems.append(f"{pid}: origin, license and verification are required for a model")
        if representation == "onboard" and part.get("locate") not in {"builtin_led", "module"}:
            problems.append(f"{pid}: an on-board part says where it is (`locate: builtin_led` or `module`)")
        for alias in part.get("aliases") or []:
            if alias in aliases:
                problems.append(f"alias {alias!r} is used by {aliases[alias]} and {pid}")
            aliases[alias] = pid
        names: set[str] = set()
        for terminal in part.get("terminals") or []:
            name = str(terminal.get("name") or "")
            if not name or name in names:
                problems.append(f"{pid}: a terminal has no name or repeats one ({name!r})")
            names.add(name)
            if terminal.get("rail"):
                if terminal["rail"] not in rails:
                    problems.append(f"{pid}.{name}: unknown rail {terminal['rail']!r}")
            else:
                if terminal.get("dir") not in generate.VALID_DIRS:
                    problems.append(f"{pid}.{name}: dir must be one of {sorted(generate.VALID_DIRS)}")
                if terminal.get("type", "gpio") not in SIGNAL_TYPES:
                    problems.append(f"{pid}.{name}: unknown type {terminal.get('type')!r}")
        parts.append(part)
    return parts, problems


def digest_of_sources() -> str:
    """Changes when anything a model or a preview is drawn from changes."""
    sha = hashlib.sha256()
    for path in (ROOT / "tools" / "parts3d" / "kit.py", ROOT / "tools" / "parts3d" / "models.py", PARTS_FILE):
        sha.update(path.read_bytes().replace(b"\r\n", b"\n"))
    sha.update(repr(PREVIEW_SIZE).encode())
    return sha.hexdigest()[:16]


def usage(parts: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Every component card of every project with the part it names, and what does not resolve."""
    ids = {part["id"] for part in parts}
    rows: list[dict[str, Any]] = []
    problems: list[str] = []
    registry = generate.load_registry()
    for project in generate.discover_projects(None):
        inherited = bool(project.manifest.get("hardware_from"))
        for comp in generate._components(project):
            part = comp.get("part")
            row = {"project": project.rel, "project_name": project.name, "category": project.manifest.get("category"),
                   "component": str(comp.get("id")), "name": str(comp.get("name") or comp.get("id")),
                   "node": str(generate._firmware_of(project, comp).get("id", "main")),
                   "part": None if part in (None, "none") else str(part), "declared": part is not None,
                   "quantity": int(comp.get("quantity") or 1), "also": [str(x) for x in comp.get("also") or []],
                   "inherited": inherited, "note": str(comp.get("note") or "")}
            rows.append(row)
            if part is None:
                problems.append(f"{project.rel}: component {row['component']} names no part (`part: <id>`, or `part: none` with the reason in its note)")
            elif row["part"] and row["part"] not in ids:
                problems.append(f"{project.rel}: component {row['component']} names part {row['part']!r}, which registry/parts.yaml does not have")
            for extra in row["also"]:
                if extra not in ids:
                    problems.append(f"{project.rel}: component {row['component']} lists {extra!r} under `also`, which registry/parts.yaml does not have")
    del registry
    return rows, problems


def board_data() -> dict[str, Any]:
    """The board for the project editor: what every Pin can do and must not do, straight from the registry."""
    registry = generate.load_registry()
    art = registry.data.get("artwork") or {}
    pins = []
    for pin in registry.pins:
        adc = pin.get("adc") or {}
        pins.append({
            "pin": pin["header"], "gpio": pin.get("gpio"), "label": pin.get("label"), "rail": pin.get("rail"),
            "kind": pin.get("kind"), "functions": pin.get("functions") or [],
            "flash": bool(pin.get("flash")), "input_only": bool(pin.get("input_only")), "uart0": bool(pin.get("uart0")),
            "strapping": pin.get("strapping") or None, "strapping_minor": pin.get("strapping_minor") or None,
            "builtin_led": bool(pin.get("builtin_led")), "adc_unit": adc.get("unit"), "adc_channel": adc.get("ch"),
            "touch": pin.get("touch"), "dac": pin.get("dac"), "note": pin.get("note") or None,
        })
    return {
        "schema": SCHEMA, "generated_by": "tools/parts_library.py",
        "board": {"id": registry.board.get("id"), "name": registry.board.get("name"), "revision": registry.board.get("revision"),
                  "logic_voltage": registry.board.get("logic_voltage"), "five_volt_tolerant": bool(registry.board.get("five_volt_tolerant")),
                  "platformio": registry.board.get("platformio") or {}},
        "rails": {name: {"pins": rail.get("header") or [], "note": rail.get("note") or ""} for name, rail in registry.rails.items()},
        "power": registry.data.get("power") or {},
        "recommended": registry.data.get("recommended") or {},
        "pins": pins,
        "artwork": {"image": OUT_IMAGE.name, "width": art.get("width"), "height": art.get("height"), "stem": art.get("stem"),
                    "antenna": art.get("antenna"), "usb": art.get("usb"), "onboard": art.get("onboard") or {},
                    "pads": {str(pin): list(point) for pin, point in (art.get("pads") or {}).items()}},
    }


def draw(parts: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Writes the model and the preview of every part that has one. Returns what was written, per part id."""
    import numpy as np                      # noqa: F401  (a clear error here beats one deep inside kit.py)
    from PIL import Image

    import kit
    import models

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    wanted: set[str] = set()
    assets: dict[str, dict[str, Any]] = {}
    for part in parts:
        if part.get("representation") != "model":
            continue
        model = models.build(part["model"], part["id"])
        info = {"part": part["id"], "name": part["name"], "fidelity": part.get("fidelity"), "copyright": CREDIT,
                "license": part.get("license"), "origin": part.get("origin"), "motion": part.get("motion") or ""}
        glb = kit.write_glb(model, info)
        glb_path = OUT_DIR / f"{part['id']}.glb"
        if not glb_path.is_file() or glb_path.read_bytes() != glb:
            glb_path.write_bytes(glb)
        webp_path = OUT_DIR / f"{part['id']}.webp"
        Image.fromarray(kit.render(model, *PREVIEW_SIZE), "RGBA").save(webp_path, "WEBP", quality=84, method=6)
        low, high = model.bounds()
        assets[part["id"]] = {"model": f"parts/{glb_path.name}", "preview": f"parts/{webp_path.name}", "triangles": model.count(),
                              "size_mm": [round(float(v), 1) for v in (high - low)], "animated": bool(model.animations),
                              "bytes": {"model": len(glb), "preview": webp_path.stat().st_size}}
        wanted.update({glb_path.name, webp_path.name})
    for stale in OUT_DIR.iterdir():         # a part that was removed or lost its model leaves no file behind
        if stale.name not in wanted:
            stale.unlink()
    return assets


def public(part: dict[str, Any]) -> dict[str, Any]:
    keys = ("id", "name", "aliases", "kind", "what", "representation", "fidelity", "motion", "origin", "license", "verification",
            "supply", "terminals", "i2c_address", "cautions", "locate")
    entry = {key: part[key] for key in keys if part.get(key) not in (None, "", [])}
    entry.setdefault("aliases", [])
    entry.setdefault("terminals", [])
    if part.get("representation") != "model":
        entry.pop("fidelity", None)
    return entry


def coverage(parts: list[dict[str, Any]], rows: list[dict[str, Any]], assets: dict[str, dict[str, Any]]) -> str:
    by_id = {part["id"]: part for part in parts}
    titles = {category["id"]: category["title"] for category in generate.CATALOG}
    own = [row for row in rows if not row["inherited"]]
    used = {row["part"] for row in rows if row["part"]} | {extra for row in rows for extra in row["also"]}
    names = sorted({row["name"] for row in own})
    model_parts = [part for part in parts if part["representation"] == "model"]
    nominal = [part for part in model_parts if part.get("fidelity") == "nominal"]
    onboard = [part for part in parts if part["representation"] == "onboard"]
    unresolved = [row for row in own if not row["part"]]
    out = ["# Circuit Studio - parts coverage", "", generate.credit_markdown(), "",
           "Generated by `python tools/parts_library.py` from `registry/parts.yaml` and every project's `nanokit.yaml`. Do not edit by hand.", "",
           "Every model is an original drawing made from simple shapes (`tools/parts3d`). \"Illustrative\" means: it shows what such a part "
           "commonly looks like, it is not the exact model of a product, and nothing was measured on a specific unit. A model with "
           "dimensions taken from a datasheet would be listed as \"nominal\"; there is none yet.", "",
           "## Count", "", "| What | Number |", "|---|---:|",
           f"| Component cards in the projects' own manifests | {len(own)} |",
           f"| Distinct card names | {len(names)} |",
           f"| Cards shown again by an edition that reuses another project's hardware | {len(rows) - len(own)} |",
           f"| Types of part in the library | {len(parts)} |",
           f"| ... used by at least one project | {len([p for p in parts if p['id'] in used])} |",
           f"| ... in the library for the project editor only | {len([p for p in parts if p['id'] not in used])} |",
           f"| 3D models, nominal dimensions (real part) | {len(nominal)} |",
           f"| 3D models, illustrative | {len(model_parts) - len(nominal)} |",
           f"| Picture only (no 3D model) | 0 |",
           f"| On the board itself (pointed at, no separate model) | {len(onboard)} |",
           f"| Cards without a part, on purpose (`part: none`) | {len([r for r in unresolved if r['declared']])} |",
           f"| Cards without a part, missing | {len([r for r in unresolved if not r['declared']])} |", ""]
    out += ["## Per section", "", "| Section | Projects | Cards | With a 3D model | On the board | Without a picture |", "|---|---:|---:|---:|---:|---:|"]
    for category in generate.CATALOG:
        section = [row for row in rows if row["category"] == category["id"]]
        with_model = [r for r in section if r["part"] and by_id.get(r["part"], {}).get("representation") == "model"]
        on_board = [r for r in section if r["part"] and by_id.get(r["part"], {}).get("representation") == "onboard"]
        out.append(f"| {titles[category['id']]} | {len({r['project'] for r in section})} | {len(section)} | {len(with_model)} | {len(on_board)} | {len(section) - len(with_model) - len(on_board)} |")
    out += ["", "## On the board itself", ""]
    for part in onboard:
        out.append(f"- **{part['name']}** (`{part['id']}`): {part['verification']}")
    out += ["", "## Cards without a picture", ""]
    if unresolved:
        for row in unresolved:
            reason = row["note"] if row["declared"] else "no `part:` in the manifest"
            out.append(f"- {row['project_name']} / `{row['component']}` ({row['name']}): {reason}")
    else:
        out.append("None.")
    out += ["", "## Parts", "", "| Part | Id | Model | Triangles | Moves | Used by |", "|---|---|---|---:|---|---|"]
    for part in sorted(parts, key=lambda p: p["name"].lower()):
        users = sorted({f"{row['project_name']}" + (f" x{row['quantity']}" if row["quantity"] > 1 else "") for row in rows
                        if row["part"] == part["id"] or part["id"] in row["also"]})
        asset = assets.get(part["id"]) or {}
        kind = {"model": part.get("fidelity", ""), "onboard": "on the board", "none": "none"}[part["representation"]]
        out.append(f"| {part['name']} | `{part['id']}` | {kind} | {asset.get('triangles', '-')} | {'yes' if asset.get('animated') else '-'} | {', '.join(users) if users else 'library only'} |")
    out += ["", "## Card names and the part each one shows", "", "| Card name | Part | Count in one card |", "|---|---|---:|"]
    seen: set[tuple[str, str]] = set()
    for row in sorted(own, key=lambda r: r["name"].lower()):
        key = (row["name"], row["part"] or "")
        if key in seen:
            continue
        seen.add(key)
        also = f" + {', '.join(f'`{x}`' for x in row['also'])}" if row["also"] else ""
        out.append(f"| {row['name']} | {('`' + row['part'] + '`') if row['part'] else 'none'}{also} | {row['quantity']} |")
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="verify, write nothing")
    args = parser.parse_args(argv)
    parts, problems = load_library()
    rows, more = usage(parts)
    problems += more
    digest = digest_of_sources()
    board = json.dumps(board_data(), indent=1, ensure_ascii=False) + "\n"

    if args.check:
        stored = json.loads(OUT_JSON.read_text(encoding="utf-8")) if OUT_JSON.is_file() else {}
        if stored.get("sources") != digest:
            problems.append("docs/circuit-studio/parts.json is out of date: run `python tools/parts_library.py`")
        assets = {part["id"]: part.get("asset") for part in stored.get("parts") or [] if part.get("asset")}
        for part in parts:
            if part.get("representation") != "model":
                continue
            asset = assets.get(part["id"]) or {}
            for key in ("model", "preview"):
                if not asset.get(key) or not (STUDIO / asset[key]).is_file():
                    problems.append(f"{part['id']}: its {key} is missing under docs/circuit-studio/parts/")
        if not OUT_BOARD.is_file() or OUT_BOARD.read_text(encoding="utf-8") != board:
            problems.append("docs/circuit-studio/board.json is out of date: run `python tools/parts_library.py`")
        if not COVERAGE.is_file() or COVERAGE.read_text(encoding="utf-8") != coverage(parts, rows, {k: v for k, v in assets.items() if v}):
            problems.append("docs/circuit-studio/parts-coverage.md is out of date: run `python tools/parts_library.py`")
    else:
        if problems:
            for problem in problems:
                print(f"[FAIL] {problem}")
            return 1
        assets = draw(parts)
        entries = []
        for part in parts:
            entry = public(part)
            if part["id"] in assets:
                entry["asset"] = assets[part["id"]]
            entries.append(entry)
        data = {"schema": SCHEMA, "generated_by": "tools/parts_library.py", "sources": digest, "credit": CREDIT, "parts": entries}
        generate.write_if_changed(OUT_JSON, json.dumps(data, indent=1, ensure_ascii=False) + "\n")
        generate.write_if_changed(OUT_BOARD, board)
        embed = ROOT / (generate.load_registry().data.get("artwork") or {}).get("embed", "")
        if embed.is_file() and (not OUT_IMAGE.is_file() or OUT_IMAGE.read_bytes() != embed.read_bytes()):
            shutil.copyfile(embed, OUT_IMAGE)
        generate.write_if_changed(COVERAGE, coverage(parts, rows, assets))

    for problem in problems:
        print(f"[FAIL] {problem}")
    models_count = len([part for part in parts if part.get("representation") == "model"])
    resolved = len([row for row in rows if row["part"]])
    print(f"{len(parts)} part type(s), {models_count} with a model; {resolved} of {len(rows)} component card(s) name a part; {len(problems)} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
