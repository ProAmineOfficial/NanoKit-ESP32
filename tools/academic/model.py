# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Everything the report and the presentation need about one graduation project, read from its own files.

Sources: academic/project.yaml (design sheet), nanokit.yaml (hardware), registry/nanokit-esp32.yaml (board pins),
and the optional academic/student.yaml (institution, names, own contribution). Nothing is invented here:
a value that is not in these files appears in the documents as a bracketed field for the student to fill in.
"""
from __future__ import annotations

import hashlib
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from . import TOOL_VERSION

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "genius"))
import manifest_reference  # noqa: E402  (hardware shared between two projects)

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "registry" / "nanokit-esp32.yaml"
AREA = ROOT / "graduation_projects_for_universities_and_institutes"
REPOSITORY_URL = "https://github.com/ProAmineOfficial/NanoKit-ESP32"
BOARD_NAME = "NanoKit Integrated ESP32"
CREDIT = "© 2026 Pro_Amine LLC · Created & Developed by Amine Saoud ibn al-Bashir"
LICENSE_NAME = "GNU AGPL-3.0-only"

# Fields of the cover page. Key in student.yaml -> (label, text shown while it is empty, takes a list).
STUDENT_FIELDS: list[tuple[str, str, str, bool]] = [
    ("institution", "University or institute", "[University or institute name]", False),
    ("faculty", "Faculty", "[Faculty or college]", False),
    ("department", "Department", "[Department or programme]", False),
    ("qualification", "Academic qualification", "[Qualification this project is submitted for]", False),
    ("academic_year", "Academic year", "[Academic year]", False),
    ("students", "Student names", "[Student name and number]", True),
    ("team_members", "Team members and roles", "[Team member - role in the project]", True),
    ("supervisors", "Supervisors", "[Supervisor name and title]", True),
]

DIRECTIONS = {"in": "Input", "out": "Output", "bidir": "Bidirectional"}
STATUS_TEXT = {"confirmed": "Confirmed by documentation", "proposed": "Proposed - verify on the bench", "blocked": "Blocked - not decided"}
FEATURE_TEXT = {
    "host-tested": "Logic tested on a computer; not tested on hardware",
    "not hardware-tested": "Implemented; not tested on hardware",
    "not implemented": "Not implemented",
    "simulated": "Simulated only",
    "hardware-tested": "Tested on hardware",
}


@dataclass
class PinRow:
    component: str
    pin: str
    board: str            # "Pin 37 / GPIO26" or "Pin 13 or Pin 14 (3V3)"
    vr: str               # UMT virtual register address from the registry, "-" when the pin has none
    direction: str
    status: str
    note: str
    power: bool = False


@dataclass
class Project:
    folder: Path
    sheet: dict[str, Any]
    manifest: dict[str, Any]
    registry: dict[str, Any]
    student: dict[str, Any]
    pins: list[PinRow] = field(default_factory=list)

    @property
    def slug(self) -> str:
        return re.sub(r"^\d+_", "", self.folder.name)

    @property
    def title(self) -> str:
        return str(self.sheet["title"])

    @property
    def relative(self) -> str:
        return self.folder.relative_to(ROOT).as_posix()

    @property
    def web(self) -> bool:
        return bool(self.sheet.get("web"))

    @property
    def components(self) -> list[dict[str, Any]]:
        return list(self.manifest.get("components") or [])

    @property
    def externals(self) -> list[dict[str, Any]]:
        return list(self.manifest.get("externals") or [])

    @property
    def report_name(self) -> str:
        return f"{self.slug}-report.docx"

    @property
    def slides_name(self) -> str:
        return f"{self.slug}-presentation.pptx"

    def filled(self, key: str) -> bool:
        value = self.student.get(key)
        return bool(value and (value if not isinstance(value, list) else any(value)))

    def detail(self, key: str) -> list[str]:
        """Lines of one cover field: the student's value, or the bracketed text while it is empty."""
        for name, _, empty, many in STUDENT_FIELDS:
            if name == key:
                value = self.student.get(key)
                if isinstance(value, list):
                    lines = [str(v) for v in value if str(v).strip()]
                else:
                    lines = [str(value)] if value and str(value).strip() else []
                return lines or ([empty, empty] if many and key != "supervisors" else [empty])
        raise KeyError(key)


def _read(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def _board_pins(registry: dict[str, Any]) -> dict[int, dict[str, Any]]:
    return {int(p["gpio"]): p for p in registry["pins"] if p.get("gpio") is not None}


def pin_label(registry: dict[str, Any], gpio: int) -> str:
    pin = _board_pins(registry).get(int(gpio))
    return f"GPIO{gpio}" if pin is None else f"Pin {pin['header']} / GPIO{gpio}"


def rail_label(registry: dict[str, Any], rail: str) -> str:
    info = (registry.get("rails") or {}).get(rail)
    if not info:
        return rail
    return " or ".join(f"Pin {h}" for h in info["header"]) + f" ({rail})"


def _pin_rows(manifest: dict[str, Any], registry: dict[str, Any]) -> list[PinRow]:
    board = _board_pins(registry)
    rows: list[PinRow] = []

    def vr_of(gpio: int) -> str:
        return str((board.get(int(gpio)) or {}).get("vr") or "-")

    for bus in manifest.get("buses") or []:
        users = ", ".join(c.get("name", c["id"]) for c in manifest.get("components") or [] if c.get("bus") == bus["id"])
        for pin in bus.get("pins") or []:
            if pin.get("gpio") is None:
                continue
            rows.append(PinRow(f"{str(bus['type']).upper()} bus ({users or bus['id']})", str(pin.get("role")), pin_label(registry, pin["gpio"]),
                               vr_of(pin["gpio"]), "Bidirectional" if bus["type"] == "i2c" else "Bus", str(bus.get("status", "confirmed")),
                               str(pin.get("note") or "")))
    for component in manifest.get("components") or []:
        name = component.get("name", component["id"])
        for pin in component.get("pins") or []:
            note = str(pin.get("note") or "")
            if pin.get("level_shift"):
                note = f"{note} ({pin.get('level', '5V')} signal, level shifting: {pin['level_shift']})".strip()
            if pin.get("gpio") is not None:
                rows.append(PinRow(name, str(pin["pin"]), pin_label(registry, pin["gpio"]), vr_of(pin["gpio"]),
                                   DIRECTIONS.get(str(pin.get("dir")), "Signal"), str(component.get("status", "confirmed")), note))
            elif pin.get("rail"):
                rail = str(pin["rail"])
                rail_vr = str(((registry.get("rails") or {}).get(rail) or {}).get("vr") or "-")
                rows.append(PinRow(name, str(pin["pin"]), rail_label(registry, rail), rail_vr, "Power",
                                   str(component.get("status", "confirmed")), note, power=True))
    return rows


def _manifest(folder: Path) -> dict[str, Any]:
    """The project's nanokit.yaml, with the hardware of the project it builds on when it names one."""
    manifest, _, errors = manifest_reference.resolve(folder, _read(folder / "nanokit.yaml") or {})
    if errors:
        raise SystemExit(f"{folder.name}/nanokit.yaml: " + " ".join(errors))
    return manifest


def load(folder: Path) -> Project:
    folder = folder.resolve()
    sheet = _read(folder / "academic" / "project.yaml")
    manifest = _manifest(folder)
    registry = _read(REGISTRY)
    student_file = folder / "academic" / "student.yaml"
    student = (_read(student_file) or {}) if student_file.exists() else {}
    project = Project(folder, sheet, manifest, registry, student)
    project.pins = _pin_rows(manifest, registry)
    return project


def discover(names: list[str] | None = None) -> list[Path]:
    """Graduation project folders: the ones named, or every folder with a design sheet."""
    if names:
        folders = [(ROOT / name) if not Path(name).is_absolute() else Path(name) for name in names]
    else:
        folders = sorted(p.parent.parent for p in AREA.glob("*/academic/project.yaml"))
    missing = [str(f) for f in folders if not (f / "academic" / "project.yaml").exists()]
    if missing:
        raise SystemExit("No academic/project.yaml in: " + ", ".join(missing))
    return folders


def _digest(path: Path) -> str:
    """Hash of a text file that is the same on Windows (CRLF) and Linux (LF) checkouts."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def fingerprint(folder: Path) -> dict[str, str]:
    """What the documents were built from. `--check` compares it with academic/package.json."""
    sources = {"tool": TOOL_VERSION}
    for relative in ("academic/project.yaml", "nanokit.yaml", "academic/student.yaml", "images/circuit-view.svg"):
        path = folder / relative
        if path.exists():
            sources[relative] = _digest(path)
    # A project that builds on the hardware of another one goes stale when that hardware changes.
    for extra in manifest_reference.resolve(folder, _read(folder / "nanokit.yaml") or {})[1]:
        sources["hardware_from"] = _digest(extra)
    sources["registry"] = _digest(REGISTRY)
    # The report lists the source files with their roles: a new, removed or renamed file makes the package stale too.
    listing = "\n".join(f"{name}\t{role}" for name, role in firmware_files(folder))
    sources["source files"] = hashlib.sha256(listing.encode("utf-8")).hexdigest()
    return sources


def firmware_files(folder: Path) -> list[tuple[str, str]]:
    """Hand-written source files of the project with the role stated in their first comment line that says one."""
    rows: list[tuple[str, str]] = []
    # A design sheet may state the role of a file or of a whole folder (`source_roles:`); that wins over the
    # first comment of the file, which is what is used otherwise.
    stated = (_read(folder / "academic" / "project.yaml") or {}).get("source_roles") or {}

    def role_of(name: str, path: Path) -> str:
        if name in stated:
            return str(stated[name])
        prefixes = [prefix for prefix in stated if prefix.endswith("/") and name.startswith(prefix)]
        return str(stated[max(prefixes, key=len)]) if prefixes else _role(path)

    patterns = ("platformio.ini", "firmware/platformio.ini", "src/*", "include/*", "test/*", "web_control/*", "web_control/assets/*",
                "camera_node/platformio.ini", "camera_node/src/*", "camera_node/include/*")
    for pattern in patterns:
        for path in sorted(folder.glob(pattern)):
            if not path.is_file() or path.name == "README.md":
                continue
            name = path.relative_to(folder).as_posix()
            rows.append((name, role_of(name, path)))
    # A firmware target that compiles the sources of another project lists those sources under its own name.
    for firmware in _manifest(folder).get("firmware") or []:
        if not firmware.get("sources"):
            continue
        base = manifest_reference.sources_folder(folder, firmware)
        for root in firmware.get("code_roots") or ["src", "include"]:
            for path in sorted((base / root).rglob("*")):
                if path.is_file() and path.name != "README.md":
                    name = f"{firmware.get('path', '.')}/{path.relative_to(base).as_posix()}"
                    rows.append((name, role_of(name, path)))
    return rows


def _role(path: Path) -> str:
    """What a source file is for, taken from its own first comment that says so."""
    if path.suffix in {".svg", ".png", ".ico"}:
        return "Icon of the web interface."
    if path.name == "manifest.json":
        return "Install information of the web interface."
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ""
    if path.suffix == ".html":
        title = re.search(r"<title>(.*?)</title>", text, re.S)
        return f"Page of the web interface: {title.group(1).strip()}." if title else "Page of the web interface."
    for line in text.splitlines()[:14]:
        text_line = line.strip().lstrip("/;#* ").strip()
        text_line = re.sub(r"\s*(\*/|-->)\s*$", "", text_line)
        if not text_line or text_line.startswith(("©", "SPDX", "pragma", "include", "(c)", "\"use strict\"", "[", "{", "Run from", "g++", "<")):
            continue
        if re.match(r"^[A-Za-z]", text_line) and len(text_line) > 12:
            return text_line.rstrip(".:;,") + "."
    return ""
