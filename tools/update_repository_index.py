#!/usr/bin/env python3
# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Generate repository tree and project catalogs for NanoKit-ESP32."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAME = "nanokit.yaml"  # a folder is a project only when it carries a Genius hardware manifest
ROOT_README_TREE_START = "<!-- GENERATED_REPOSITORY_TREE:START -->"
ROOT_README_TREE_END = "<!-- GENERATED_REPOSITORY_TREE:END -->"

SKIP_DIRS = {
    ".git",
    ".pio",
    ".pioenvs",
    ".piolibdeps",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    "__pycache__",
    "build",
    "dist",
    "htmlcov",
    "node_modules",
    "venv",
    ".venv",
    "env",
}

SKIP_FILES = {
    ".DS_Store",
    "Thumbs.db",
}

TOP_LEVEL_AREAS = [
    ("examples_on_platformio_and_circuit_studio", "Focused PlatformIO examples"),
    ("applications_on_platformio_and_circuit_studio", "Complete multi-part applications"),
    ("open_source_projects_on_platformio_and_circuit_studio", "Original open-source-inspired NanoKit projects"),
    ("graduation_projects_for_universities_and_institutes", "Academic and thesis projects"),
    ("tutorials", "Learning paths and tutorials"),
    ("articles", "Technical articles"),
    ("docs", "Core documentation"),
    ("simulator", "Simulation resources"),
    ("templates", "Reusable templates"),
    ("assets", "Shared assets"),
    ("registry", "Board registry (pin data for Genius validation)"),
    ("tools", "Repository automation"),
]


def read_title(readme: Path, fallback: str) -> str:
    if not readme.exists():
        return fallback.replace("_", " ").replace("-", " ").title()
    for line in readme.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback.replace("_", " ").replace("-", " ").title()


def has_file(path: Path, relative: str) -> str:
    return "yes" if (path / relative).exists() else "no"


def list_project_dirs(area: str) -> list[Path]:
    """Projects are folders that carry `nanokit.yaml`; category folders such as
    `open_source_projects_on_platformio_and_circuit_studio/templates/` are listed separately by `list_category_dirs`."""
    root = ROOT / area
    if not root.exists():
        return []
    projects = {manifest.parent for manifest in root.rglob(MANIFEST_NAME) if not (set(manifest.parts) & SKIP_DIRS)}
    return sorted(projects, key=lambda item: item.name.lower())


def list_category_dirs(area: str) -> list[Path]:
    """Direct sub-folders that are not projects (categories, templates, placeholders)."""
    root = ROOT / area
    if not root.exists():
        return []
    projects = {p.resolve() for p in list_project_dirs(area)}
    return sorted(
        [root / name for name in direct_folders(area) if (root / name).resolve() not in projects],
        key=lambda item: item.name.lower(),
    )


def direct_folders(area: str) -> list[str]:
    """Names of the folders directly inside an area that belong to the repository (see repository_files)."""
    root = ROOT / area
    if not root.exists():
        return []
    files = repository_files(ROOT)
    if files is None:
        return sorted(item.name for item in root.iterdir() if item.is_dir() and item.name not in SKIP_DIRS)
    return sorted({name.split("/")[1] for name in files if name.startswith(area + "/") and name.count("/") >= 2} - SKIP_DIRS)


def read_manifest(project: Path) -> dict:
    """Read the small set of manifest fields the catalogs need without requiring PyYAML."""
    info = {"status": "-", "firmware": []}
    manifest = project / MANIFEST_NAME
    if not manifest.exists():
        return info
    for line in manifest.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("status:") and not line.startswith(" "):
            info["status"] = stripped.split(":", 1)[1].strip()
        if stripped.startswith("path:") or stripped.startswith("- { id:"):
            for part in stripped.strip("-{} ").split(","):
                key, _, value = part.partition(":")
                if key.strip() == "path":
                    info["firmware"].append(value.strip())
    return info


def genius_result(project: Path) -> str:
    report = project / ".genius" / "project.json"
    if not report.exists():
        return "not run"
    try:
        data = json.loads(report.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "unreadable"
    result = str(data.get("result", "?"))
    errors = sum(1 for f in data.get("findings", []) if f.get("level") == "error")
    warnings = sum(1 for f in data.get("findings", []) if f.get("level") == "warning")
    return f"{result.title()} ({errors} err, {warnings} warn)"


def firmware_cell(project: Path, info: dict) -> str:
    paths = info["firmware"] or ["."]
    found = [path for path in paths if (project / path / "platformio.ini").exists()]
    if not found:
        return "no"
    return ", ".join("`" + (p if p != "." else "platformio.ini") + "`" for p in found)


REPOSITORY_NAME = "NanoKit-ESP32"  # fixed title: the clone folder may be named differently on each machine


def repository_files(root: Path) -> list[str] | None:
    """The files Git tracks or would add, as paths relative to `root`; None when `root` is not a Git checkout.

    The tree must describe the repository, not one computer: a build folder, a local `secrets.h`, the generated
    `docs/circuit-studio/code/` or a folder left behind by a rename are on a disk but not in the repository.
    """
    try:
        listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    names = [name for name in listed.decode("utf-8", "replace").split("\0") if name]
    return [name for name in names if (root / name).is_file()]          # a file deleted on disk is not part of the tree


def build_tree(root: Path, files: list[str] | None = None) -> str:
    lines = [REPOSITORY_NAME + "/"]
    if files is None:
        files = repository_files(root)

    if files is None:                       # not a Git checkout (a downloaded archive): describe what is on the disk
        def children(directory: Path) -> list[tuple[str, bool, Path]]:
            return [(item.name, item.is_dir(), item) for item in directory.iterdir()]
        start: object = root
    else:
        nested: dict = {}
        for name in files:
            parts = name.split("/")
            if set(parts[:-1]) & SKIP_DIRS:
                continue
            node = nested
            for part in parts[:-1]:
                node = node.setdefault(part, {})
            node[parts[-1]] = None

        def children(directory: dict) -> list[tuple[str, bool, object]]:
            return [(name, child is not None, child) for name, child in directory.items()]
        start = nested

    def walk(directory, prefix: str = "") -> None:
        entries = sorted((entry for entry in children(directory)
                          if entry[0] not in SKIP_FILES and not (entry[1] and entry[0] in SKIP_DIRS)),
                         key=lambda entry: (not entry[1], entry[0].lower()))
        for index, (name, is_dir, child) in enumerate(entries):
            connector = "`-- " if index == len(entries) - 1 else "|-- "
            lines.append(f"{prefix}{connector}{name}{'/' if is_dir else ''}")
            if is_dir:
                extension = "    " if index == len(entries) - 1 else "|   "
                walk(child, prefix + extension)

    walk(start)
    return "\n".join(lines)


def write_repository_tree() -> None:
    body = f"""# NanoKit-ESP32 Repository Tree

This file is generated by `tools/update_repository_index.py`.

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

Run the generator after adding, moving, or deleting examples, applications, documentation, or open-source projects.

```text
{build_tree(ROOT)}
```
"""
    (ROOT / "REPOSITORY_TREE.md").write_text(body, encoding="utf-8", newline="\n")


def write_root_readme_tree() -> None:
    """Replace only the generated tree block embedded in the root README."""
    readme = ROOT / "README.md"
    content = readme.read_text(encoding="utf-8")
    start_index = content.find(ROOT_README_TREE_START)
    end_index = content.find(ROOT_README_TREE_END)
    if start_index < 0 or end_index < 0 or end_index <= start_index:
        raise RuntimeError("README.md is missing its generated repository tree markers.")

    generated_block = (
        f"{ROOT_README_TREE_START}\n"
        f"```text\n{build_tree(ROOT)}\n```\n"
        f"{ROOT_README_TREE_END}"
    )
    updated = (
        content[:start_index]
        + generated_block
        + content[end_index + len(ROOT_README_TREE_END):]
    )
    readme.write_text(updated, encoding="utf-8", newline="\n")


def rel_link(project: Path, area: str) -> str:
    return project.relative_to(ROOT / area).as_posix()


def write_examples_catalog() -> None:
    rows = []
    for project in list_project_dirs("examples_on_platformio_and_circuit_studio"):
        title = read_title(project / "README.md", project.name)
        info = read_manifest(project)
        rows.append(
            "| "
            + " | ".join(
                [
                    f"[{title}]({rel_link(project, 'examples_on_platformio_and_circuit_studio')}/README.md)",
                    info["status"],
                    "yes" if (project / "platformio.ini").exists() else "no",
                    has_file(project, "src/main.cpp"),
                    has_file(project, "docs/Wiring.md"),
                    has_file(project, "docs/Implementation_Guide.md"),
                    has_file(project, "images/connection-diagram.md"),
                    genius_result(project),
                ]
            )
            + " |"
        )

    table = "\n".join(rows) if rows else "| No examples yet | - | no | no | no | no | no | - |"
    body = f"""# Examples on PlatformIO & Circuit Studio

Focused NanoKit Integrated ESP32 examples on PlatformIO and Circuit Studio. Each example should remain small, buildable, documented, and aligned with `docs/software/platformio-example-standard.md`.

This catalog is generated by `tools/update_repository_index.py`. A folder is listed when it carries a `nanokit.yaml` hardware manifest; the Genius column comes from `.genius/project.json` written by `tools/genius/generate.py`.

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

| Example | Status | PlatformIO | Source | Wiring | Implementation | Diagrams | Genius validation |
|---|---|---|---|---|---|---|---|
{table}

## Maintenance

After adding a new example, run:

```bash
python tools/genius/generate.py
python tools/update_repository_index.py
```
"""
    (ROOT / "examples_on_platformio_and_circuit_studio" / "README.md").write_text(body, encoding="utf-8", newline="\n")


def write_area_catalog(area: str, title: str, description: str) -> None:
    rows = []
    for project in list_project_dirs(area):
        project_title = read_title(project / "README.md", project.name)
        info = read_manifest(project)
        rows.append(
            "| "
            + " | ".join(
                [
                    f"[{project_title}]({rel_link(project, area)}/README.md)",
                    info["status"],
                    firmware_cell(project, info),
                    "yes" if (project / "docs").exists() else "no",
                    has_file(project, "images/connection-diagram.md"),
                    genius_result(project),
                ]
            )
            + " |"
        )
    categories = [f"- [{read_title(folder / 'README.md', folder.name)}]({folder.name}/README.md)" for folder in list_category_dirs(area)]

    table = "\n".join(rows) if rows else "| No projects yet | - | no | no | no | - |"
    category_block = "\n".join(categories) if categories else "- none"
    body = f"""# {title}

{description}

This catalog is generated by `tools/update_repository_index.py`. A folder is a project when it carries a `nanokit.yaml` hardware manifest; the Genius column comes from `.genius/project.json` written by `tools/genius/generate.py`.

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

## Projects

| Project | Status | Firmware | Docs | Diagrams | Genius validation |
|---|---|---|---|---|---|
{table}

## Categories and Templates

Folders without a manifest are categories, templates, or reserved workspaces, not projects:

{category_block}
"""
    (ROOT / area / "README.md").write_text(body, encoding="utf-8", newline="\n")


PROJECT_AREAS = {"examples_on_platformio_and_circuit_studio", "applications_on_platformio_and_circuit_studio", "open_source_projects_on_platformio_and_circuit_studio", "graduation_projects_for_universities_and_institutes"}


def write_root_index() -> None:
    rows = []
    display_titles = {
        "examples_on_platformio_and_circuit_studio": "Examples on PlatformIO & Circuit Studio",
        "applications_on_platformio_and_circuit_studio": "Applications on PlatformIO & Circuit Studio",
        "open_source_projects_on_platformio_and_circuit_studio": "Open Source Projects on PlatformIO & Circuit Studio",
        "graduation_projects_for_universities_and_institutes": "Graduation Projects for Universities and Institutes"
    }
    for area, purpose in TOP_LEVEL_AREAS:
        path = ROOT / area
        folders = len(direct_folders(area))
        projects = len(list_project_dirs(area)) if area in PROJECT_AREAS else "-"
        rows.append(f"| [{display_titles.get(area, area)}]({area}/README.md) | {purpose} | {projects} | {folders} |")
    table = "\n".join(rows)
    body = f"""# NanoKit-ESP32 Index

This file is generated by `tools/update_repository_index.py`.

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

| Area | Purpose | Projects (with `nanokit.yaml`) | Direct Folders |
|---|---|---:|---:|
{table}

See `REPOSITORY_TREE.md` for the full generated tree and `registry/nanokit-esp32.yaml` for the board registry that every project manifest is validated against.
"""
    (ROOT / "REPOSITORY_INDEX.md").write_text(body, encoding="utf-8", newline="\n")


BACKLOG_PATH = ROOT / "docs" / "roadmap" / "project-backlog.md"


def _is_table_row(line: str) -> list[str] | None:
    if not line.startswith("|"):
        return None
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    if not cells or cells[0] in {"Topic"} or all(set(cell) <= set("-: ") for cell in cells):
        return None
    return cells


def _manifest_status(folder: Path) -> str | None:
    """Top-level `status:` of a project manifest; None when the folder has no manifest."""
    manifest = folder / MANIFEST_NAME
    if not manifest.exists():
        return None
    for line in manifest.read_text(encoding="utf-8").splitlines():
        if line.startswith("status:"):
            return line.split(":", 1)[1].split("#", 1)[0].strip().strip("'\"") or "complete"
    return "complete"


def update_backlog_status() -> dict[str, dict[str, int]]:
    """Refresh the Status column of docs/roadmap/project-backlog.md from what exists on disk.

    Project rows (6 columns: Topic | Area | Folder | Wave | Hardware | Status) are `done` when the
    folder carries a nanokit.yaml whose `status:` is `complete`, `in progress` when the folder exists
    without a manifest or with another status (for example `bench-development`), else `planned`.
    Tutorial/article rows (4 columns: Topic | Area | Path | Status) are `done` when the file exists.
    Returns per-wave counts for the roadmap summary."""
    counts: dict[str, dict[str, int]] = {}
    if not BACKLOG_PATH.exists():
        return counts
    lines = BACKLOG_PATH.read_text(encoding="utf-8").splitlines()
    updated = []
    for line in lines:
        cells = _is_table_row(line)
        if cells and len(cells) in {4, 6}:
            target = ROOT / cells[2]
            if len(cells) == 6:
                status = "done" if _manifest_status(target) == "complete" else ("in progress" if target.exists() else "planned")
                wave = f"wave {cells[3]}"
            else:
                status = "done" if target.exists() else "planned"
                wave = "tutorials and articles"
            cells[-1] = status
            bucket = counts.setdefault(wave, {"done": 0, "in progress": 0, "planned": 0})
            bucket[status] += 1
            line = "| " + " | ".join(cells) + " |"
        updated.append(line)
    BACKLOG_PATH.write_text("\n".join(updated) + "\n", encoding="utf-8", newline="\n")
    return counts


def write_roadmap_readme(counts: dict[str, dict[str, int]]) -> None:
    rows = []
    for wave in sorted(counts, key=lambda name: (not name.startswith("wave"), name)):
        bucket = counts[wave]
        total = sum(bucket.values())
        rows.append(f"| {wave} | {bucket['done']} | {bucket['in progress']} | {bucket['planned']} | {total} |")
    table = "\n".join(rows) if rows else "| - | 0 | 0 | 0 | 0 |"
    body = f"""# Roadmap

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir**

The full topic list lives in [`project-backlog.md`](project-backlog.md); its Status column and this summary are refreshed by `python tools/update_repository_index.py`.

| Wave | Done | In progress | Planned | Total |
|---|---:|---:|---:|---:|
{table}

Waves: 1 board fundamentals, 2 sensors and modules, 3 web applications, 4 protocols and cloud, 5 external modules. Simple interface-free projects go to `examples_on_platformio_and_circuit_studio/`; projects with a web interface go to `applications_on_platformio_and_circuit_studio/`.
"""
    (ROOT / "docs" / "roadmap" / "README.md").write_text(body, encoding="utf-8", newline="\n")


def main() -> None:
    os.chdir(ROOT)
    write_repository_tree()
    write_root_readme_tree()
    write_root_index()
    write_examples_catalog()
    write_area_catalog(
        "open_source_projects_on_platformio_and_circuit_studio",
        "Open Source Projects on PlatformIO & Circuit Studio",
        "Original NanoKit-oriented projects on PlatformIO and Circuit Studio, inspired by open-source engineering practices. Do not copy external project code.",
    )
    write_area_catalog(
        "applications_on_platformio_and_circuit_studio",
        "Applications on PlatformIO & Circuit Studio",
        "Complete NanoKit Integrated ESP32 applications on PlatformIO and Circuit Studio with firmware, documentation, media, and reusable assets.",
    )
    write_area_catalog(
        "graduation_projects_for_universities_and_institutes",
        "Graduation Projects for Universities and Institutes",
        "Unified engineering project workspaces for students at universities and technical institutes, with PlatformIO and Circuit Studio integration and one common standard for all academic qualifications.",
    )
    write_roadmap_readme(update_backlog_status())
    print("Updated REPOSITORY_TREE.md, REPOSITORY_INDEX.md, generated catalogs, and the project backlog status.")


if __name__ == "__main__":
    main()
