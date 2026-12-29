#!/usr/bin/env python3
# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Academic package of the graduation projects: an editable Word report and PowerPoint presentation per project.

    python tools/academic_package.py                       build what is out of date, for every graduation project
    python tools/academic_package.py graduation_projects_for_universities_and_institutes/07_smart_greenhouse     one project
    python tools/academic_package.py --check               exit 1 when a package is missing or older than its sources
    python tools/academic_package.py --force               rebuild even when nothing changed
    python tools/academic_package.py --figures             render the circuit view picture again (needs Chrome or Edge)
    python tools/academic_package.py --no-animations       presentation without transitions and builds

Sources of a package: academic/project.yaml (design sheet), nanokit.yaml, the board registry, images/circuit-view.svg
and, when a student adds it, academic/student.yaml (institution, names, own contribution).
Written files: academic/<name>-report.docx, academic/<name>-presentation.pptx, academic/figures/circuit-view.jpg and
academic/package.json, which records what the files were built from.

`--check` needs PyYAML only. Building needs:  python -m pip install pyyaml python-docx python-pptx pillow
The tool writes no measurement, citation or test result: those are fields for the student.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from academic import TOOL_VERSION, model  # noqa: E402

BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge")
BROWSER_PATHS = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
)


def find_browser() -> str | None:
    """Chrome, Chromium or Edge: any of them can draw the circuit view. NANOKIT_BROWSER overrides the search."""
    chosen = os.environ.get("NANOKIT_BROWSER")
    if chosen:
        return chosen
    for name in BROWSERS:
        found = shutil.which(name)
        if found:
            return found
    return next((path for path in BROWSER_PATHS if Path(path).exists()), None)


def render_circuit_view(svg: Path, target: Path, width: int = 1400) -> bool:
    """Draw images/circuit-view.svg into a JPEG with a headless browser. Returns False when no browser is found."""
    from PIL import Image

    browser = find_browser()
    if not browser:
        return False
    box = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg.read_text(encoding="utf-8")[:2000])
    height = round(width * float(box.group(2)) / float(box.group(1))) if box else width
    with tempfile.TemporaryDirectory() as folder:
        page, shot = Path(folder) / "view.html", Path(folder) / "view.png"
        # The SVG is animated; shown through <img> the page still finishes loading.
        page.write_text(f'<!doctype html><meta charset="utf-8"><body style="margin:0;background:#0b1017">'
                        f'<img src="{svg.resolve().as_uri()}" style="width:{width}px;display:block">', encoding="utf-8")
        command = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                   "--no-first-run", "--disable-background-networking", "--disable-component-update", f"--window-size={width},{height}",
                   "--virtual-time-budget=3000", f"--screenshot={shot}", page.as_uri()]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            command.insert(1, "--no-sandbox")
        try:
            subprocess.run(command, check=True, timeout=120, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            return False
        if not shot.exists():
            return False
        target.parent.mkdir(parents=True, exist_ok=True)
        Image.open(shot).convert("RGB").save(target, "JPEG", quality=84, optimize=True)
    return True


def tidy_archive(path: Path) -> None:
    """Rewrite the Office file with fixed time stamps and no folder entries, so equal input gives equal bytes."""
    with zipfile.ZipFile(path) as source:
        entries = [(info.filename, source.read(info.filename)) for info in source.infolist() if not info.filename.endswith("/")]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as target:
        for name, data in entries:
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            target.writestr(info, data)


def state_of(folder: Path) -> tuple[bool, str]:
    """(up to date, reason)."""
    record = folder / "academic" / "package.json"
    if not record.exists():
        return False, "no academic/package.json"
    saved = json.loads(record.read_text(encoding="utf-8"))
    project_slug = re.sub(r"^\d+_", "", folder.name)
    for name in (f"{project_slug}-report.docx", f"{project_slug}-presentation.pptx"):
        if not (folder / "academic" / name).exists():
            return False, f"academic/{name} is missing"
    current = model.fingerprint(folder)
    changed = sorted(key for key in set(current) | set(saved.get("sources", {})) if current.get(key) != saved.get("sources", {}).get(key))
    return (not changed), ("changed since the last build: " + ", ".join(changed) if changed else "up to date")


def build(folder: Path, force: bool, figures: bool, animations: bool) -> str:
    from academic import report, slides

    current, reason = state_of(folder)
    if current and not force and not figures:
        return "up to date"
    project = model.load(folder)
    academic = folder / "academic"
    svg = folder / "images" / "circuit-view.svg"
    picture = academic / "figures" / "circuit-view.jpg"
    record = academic / "package.json"
    saved = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
    sources = model.fingerprint(folder)
    notes = []
    stale = saved.get("sources", {}).get("images/circuit-view.svg") != sources.get("images/circuit-view.svg")
    if svg.exists() and (figures or stale or not picture.exists()):
        if render_circuit_view(svg, picture):
            notes.append("circuit view drawn")
        elif picture.exists() and stale:
            picture.unlink()
            notes.append("NO BROWSER: the old circuit view picture was removed; install Chrome or Edge and run again with --figures")
        elif not picture.exists():
            notes.append("NO BROWSER: built without the circuit view picture; install Chrome or Edge and run again with --figures")
    view = picture if picture.exists() else None
    for name, maker in ((project.report_name, lambda t: report.build(project, t, view)),
                        (project.slides_name, lambda t: slides.build(project, t, view, animations))):
        target = academic / name
        maker(target)
        tidy_archive(target)
    record.write_text(json.dumps({"tool": TOOL_VERSION, "files": [project.report_name, project.slides_name],
                                  "circuit_view": "figures/circuit-view.jpg" if view else None,
                                  "student_details": (academic / "student.yaml").exists(), "sources": sources}, indent=2) + "\n", encoding="utf-8")
    return "built" + (" (" + "; ".join(notes) + ")" if notes else "") + ("" if current else f" - {reason}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("projects", nargs="*", help="project folders; default: every graduation project with academic/project.yaml")
    parser.add_argument("--check", action="store_true", help="only report whether the packages match their sources")
    parser.add_argument("--force", action="store_true", help="rebuild even when the sources did not change")
    parser.add_argument("--figures", action="store_true", help="draw the circuit view picture again")
    parser.add_argument("--no-animations", action="store_true", help="presentation without transitions and builds")
    arguments = parser.parse_args(argv)
    folders = model.discover(arguments.projects)
    failures = 0
    for folder in folders:
        name = folder.relative_to(model.ROOT).as_posix() if folder.is_relative_to(model.ROOT) else str(folder)
        if arguments.check:
            current, reason = state_of(folder)
            failures += 0 if current else 1
            print(f"[{'OK' if current else 'STALE'}] {name}: {reason}")
        else:
            print(f"[ACADEMIC] {name}: {build(folder, arguments.force, arguments.figures, not arguments.no_animations)}")
    if arguments.check and failures:
        print(f"{failures} academic package(s) out of date. Run: python tools/academic_package.py")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
