#!/usr/bin/env python3
# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Turns the assembled Circuit Studio folder of the site into one coherent release.

Why: GitHub Pages lets a browser keep a script for ten minutes, while the page asked for its data afresh on
every visit. A browser that had opened Circuit Studio shortly before a deployment therefore ran the previous
script on the new data. On 2026-12-29 that emptied the project list (the directories had been renamed).

What this tool does with `_site/circuit-studio/`:

    r/<release>/...     every script, style, data file, circuit view, code index and part of this deployment.
                        Nothing in it is ever replaced; the next deployment gets a directory of its own.
    index.html          the page, with its script and style tags pointing into r/<release>/
    release.json        what the site publishes now; the page reads it to notice that it is out of date
    studio.js, ...      the three addresses the page used before this layout now answer with a small script that
                        fetches the current page once. A browser that still holds the previous page thereby
                        moves to the new layout by itself; the data files it reads stay where they were.

    python tools/site_release.py build --site _site --release "$GITHUB_SHA"
    python tools/site_release.py check --site _site
    python tools/site_release.py local --out /tmp/site --release test-a     # a deployed-style copy of this checkout

`local` assembles the site from the working tree the way the deploy workflow does (without firmware), so the
release layout can be tested on a computer. Only the standard library is needed for `build` and `check`.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = 1                                   # of this directory structure
SCHEMAS = {"catalog": 2, "parts": 1, "design": 1}
# Addresses the page used before the release layout. A browser that cached that page still asks for them.
LEGACY_SCRIPTS = ("studio.js", "code-debug.js", "board-tools.js")
LEGACY_KEPT = ("studio-data.json", "views", "code", "vendor", "studio.css", "board-tools.css", "code-debug.css", "README.md", "coverage.md")
STAMPED = ("studio-data.json", "parts.json")   # data files that carry the release they belong to
SHIM = """// NanoKit Circuit Studio moved its files into one directory per release (tools/site_release.py).
// The page that asked for this address is the one a browser kept from before that change: fetch the current
// page once and show it. Nothing is asked of the visitor, and nothing is repeated if it does not help.
(() => {
  const key = "nanokit.circuit-studio.moved";
  try { if (window.sessionStorage.getItem(key)) return; window.sessionStorage.setItem(key, "1"); } catch (error) { return; }
  fetch(window.location.pathname, { cache: "reload" }).catch(() => null).then(() => window.location.reload());
})();
"""


def release_name(value: str) -> str:
    """Directory name of a release: the first 12 characters of a commit, or the given word made safe."""
    value = value.strip()
    if re.fullmatch(r"[0-9a-f]{40}", value):
        return value[:12]
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-.")
    if not name:
        raise SystemExit("site_release: --release needs a commit or a name")
    return name


def build(site: Path, release: str, legacy: bool = True) -> Path:
    studio = site / "circuit-studio"
    if not (studio / "index.html").is_file():
        raise SystemExit(f"site_release: {studio}/index.html not found; assemble the site first")
    name = release_name(release)
    releases = studio / "r"
    if releases.exists():
        shutil.rmtree(releases)
    target = releases / name
    target.mkdir(parents=True)
    entries = [entry for entry in sorted(studio.iterdir()) if entry.name not in {"r", "release.json"}]
    for entry in entries:
        if entry.name == "index.html":
            continue                                   # one entry point: the page above the releases
        if entry.is_dir():
            shutil.copytree(entry, target / entry.name)
        else:
            shutil.copy2(entry, target / entry.name)

    for stamped in STAMPED:                            # the page refuses data of another release
        path = target / stamped
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            data["release"] = name
            path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    page = (studio / "index.html").read_text(encoding="utf-8")

    def into_release(match: re.Match[str]) -> str:
        attribute, address = match.group(1), match.group(2)
        if re.match(r"^(?:[a-z]+:|/|\.\./|#)", address) or not (target / address).is_file():
            return match.group(0)
        return f'{attribute}="r/{name}/{address}"'

    page = re.sub(r'\b(src|href)="([^"]+\.(?:js|css))"', into_release, page)
    page = page.replace('<meta name="viewport"', f'<meta name="nanokit-release" content="{name}">\n    <meta name="viewport"', 1)
    (studio / "index.html").write_text(page, encoding="utf-8")

    for entry in entries:                              # what stays beside the releases
        if entry.name == "index.html":
            continue
        if entry.name in LEGACY_SCRIPTS and legacy:
            entry.write_text(SHIM, encoding="utf-8")
        elif not (legacy and entry.name in LEGACY_KEPT):
            shutil.rmtree(entry) if entry.is_dir() else entry.unlink()

    files = sum(1 for path in target.rglob("*") if path.is_file())
    info = {"release": name, "commit": release.strip(), "layout": LAYOUT, "schema": SCHEMAS,
            "built": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "files": files,
            "legacy_addresses": bool(legacy)}
    text = json.dumps(info, indent=1) + "\n"
    (studio / "release.json").write_text(text, encoding="utf-8")
    (target / "release.json").write_text(text, encoding="utf-8")
    print(f"[OK] {studio}: release {name}, {files} file(s) in r/{name}/")
    return target


def check(site: Path) -> list[str]:
    """Everything the page of this site will ask for exists and belongs to the same release."""
    problems: list[str] = []
    studio = site / "circuit-studio"
    try:
        info = json.loads((studio / "release.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [f"{studio}/release.json is missing or not JSON; run `build` first"]
    name = info.get("release") or ""
    target = studio / "r" / name
    if not name or not target.is_dir():
        return [f"release.json names {name!r}, but r/{name}/ does not exist"]
    others = sorted(entry.name for entry in (studio / "r").iterdir() if entry.name != name)
    if others:
        problems.append(f"r/ holds other releases than {name}: {others}")
    page = (studio / "index.html").read_text(encoding="utf-8")
    if f'name="nanokit-release" content="{name}"' not in page:
        problems.append("index.html does not name the release")
    for address in re.findall(r'\b(?:src|href)="([^"]+\.(?:js|css))"', page):
        if re.match(r"^(?:[a-z]+:|/|\.\./|#)", address):
            continue
        if not address.startswith(f"r/{name}/"):
            problems.append(f"index.html loads {address} from outside the release")
        elif not (studio / address).is_file():
            problems.append(f"index.html loads {address}, which does not exist")
    for stamped in STAMPED:
        path = target / stamped
        if path.is_file() and json.loads(path.read_text(encoding="utf-8")).get("release") != name:
            problems.append(f"r/{name}/{stamped} does not carry the release")
    catalog_file = target / "studio-data.json"
    if not catalog_file.is_file():
        problems.append(f"r/{name}/studio-data.json is missing")
    else:
        catalog = json.loads(catalog_file.read_text(encoding="utf-8"))
        for project in catalog.get("projects") or []:
            if not (target / "views" / project["path"] / "circuit-view.svg").is_file():
                problems.append(f"no circuit view in the release for {project['path']}")
            if not (target / "views" / project["path"] / "design.json").is_file():
                problems.append(f"no design description in the release for {project['path']}")
    parts_file = target / "parts.json"
    if parts_file.is_file():
        for part in json.loads(parts_file.read_text(encoding="utf-8")).get("parts") or []:
            for key in ("model", "preview"):
                asset = (part.get("asset") or {}).get(key)
                if asset and not (target / asset).is_file():
                    problems.append(f"part {part.get('id')}: {asset} is not in the release")
    commit = str(info.get("commit") or "")
    full = bool(re.fullmatch(r"[0-9a-f]{40}", commit))
    for label, path in (("code index", target / "code" / "index.json"), ("firmware list", site / "firmware" / "index.json")):
        if not path.is_file():
            continue
        other = str(json.loads(path.read_text(encoding="utf-8")).get("commit") or "")
        if full and other and other != commit:
            problems.append(f"the {label} was built from commit {other[:12]}, the release from {commit[:12]}")
    if info.get("legacy_addresses"):
        for script in LEGACY_SCRIPTS:
            if not (studio / script).is_file():
                problems.append(f"{script}: the address of the previous layout is not answered")
    return problems


def assemble_local(out: Path, release: str) -> Path:
    """A copy of the site as the deploy workflow assembles it, from this working tree. Firmware is not built."""
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "docs", out, ignore=shutil.ignore_patterns("code"))
    (out / "assets" / "images").mkdir(parents=True, exist_ok=True)
    listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "*/images/circuit-view.svg"],
                            cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    for view in filter(None, listed):
        if not (ROOT / view).is_file():
            continue
        target = out / "circuit-studio" / "views" / view[: -len("/images/circuit-view.svg")]
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / view, target / "circuit-view.svg")
        design = (ROOT / view).parents[1] / ".genius" / "design.json"
        if design.is_file():
            shutil.copy2(design, target / "design.json")
    indexed = subprocess.run([sys.executable, str(ROOT / "tools" / "source_index.py"), "--out", str(out / "circuit-studio" / "code"), "--commit", release],
                             cwd=ROOT, capture_output=True, text=True)
    if indexed.returncode:
        print(indexed.stdout[-2000:], indexed.stderr[-2000:], file=sys.stderr)
    return build(out, release)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    b = commands.add_parser("build", help="move the assembled Circuit Studio into r/<release>/")
    b.add_argument("--site", type=Path, required=True)
    b.add_argument("--release", required=True, help="the commit the site is built from, or a name")
    b.add_argument("--no-legacy", action="store_true", help="do not answer the addresses of the layout before releases")
    c = commands.add_parser("check", help="verify that a built site is one coherent release")
    c.add_argument("--site", type=Path, required=True)
    l = commands.add_parser("local", help="assemble a deployed-style copy of this checkout and build it")
    l.add_argument("--out", type=Path, required=True)
    l.add_argument("--release", default="local")
    args = parser.parse_args(argv)
    if args.command == "build":
        build(args.site, args.release, legacy=not args.no_legacy)
        return 0
    if args.command == "local":
        assemble_local(args.out, args.release)
        args.site = args.out
    problems = check(args.site)
    for problem in problems:
        print(f"[FAIL] {problem}")
    if not problems:
        print(f"[OK] {args.site}/circuit-studio is one coherent release")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
