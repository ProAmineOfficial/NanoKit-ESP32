# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Collects what PlatformIO built into a folder that Circuit Studio can flash from the browser.

PlatformIO stays the build system: this tool compiles nothing. After `pio run` (and `pio run -t buildfs`
for a project with a web interface) it copies the flashable files of a project, works out where each
one belongs in the flash memory, and writes a small description next to them:

    python tools/firmware_bundle.py collect examples_on_platformio_and_circuit_studio/blink --out docs/firmware
    python tools/firmware_bundle.py collect --all --out docs/firmware      # every project that was built
    python tools/firmware_bundle.py index docs/firmware                    # one list for the Studio

The addresses are read from the files themselves, never guessed:

* the chip family comes from the header of firmware.bin, and decides where the bootloader starts;
* the application, the OTA selection data and the file system addresses come from partitions.bin.

`docs/firmware/` is ignored by Git. The published site gets the same folder from GitHub Actions
(.github/workflows/deploy-documentation.yml).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[1]
AREAS = ("examples_on_platformio_and_circuit_studio", "applications_on_platformio_and_circuit_studio", "open_source_projects_on_platformio_and_circuit_studio", "graduation_projects_for_universities_and_institutes")
SCHEMA = 1

PARTITION_TABLE_OFFSET = 0x8000          # fixed by the Arduino-ESP32 build
PARTITION_ENTRY = struct.Struct("<2sBBII16sI")
PARTITION_MAGIC = b"\xaa\x50"
PARTITION_END = b"\xeb\xeb"
TYPE_APP, TYPE_DATA = 0x00, 0x01
APP_FACTORY, APP_OTA_FIRST = 0x00, 0x10
DATA_OTA = 0x00
DATA_FILE_SYSTEMS = {0x81: "fat", 0x82: "spiffs", 0x83: "littlefs"}

IMAGE_MAGIC = 0xE9
# chip_id field of the image header -> (name, address of the second-stage bootloader)
CHIPS = {
    0x0000: ("ESP32", 0x1000),
    0x0002: ("ESP32-S2", 0x1000),
    0x0005: ("ESP32-C3", 0x0000),
    0x0009: ("ESP32-S3", 0x0000),
    0x000C: ("ESP32-C2", 0x0000),
    0x000D: ("ESP32-C6", 0x0000),
    0x0010: ("ESP32-H2", 0x0000),
}
FILE_SYSTEM_IMAGES = ("littlefs.bin", "spiffs.bin", "fatfs.bin")


class BundleError(Exception):
    """A build folder that cannot be turned into a flashable bundle; the message says why."""


def parse_partition_table(data: bytes) -> list[dict]:
    """Returns the entries of a binary ESP-IDF partition table (partitions.bin)."""
    entries = []
    for position in range(0, len(data) - PARTITION_ENTRY.size + 1, PARTITION_ENTRY.size):
        chunk = data[position:position + PARTITION_ENTRY.size]
        if chunk[:2] == PARTITION_END or chunk == b"\xff" * PARTITION_ENTRY.size:
            break
        magic, kind, subtype, offset, size, label, flags = PARTITION_ENTRY.unpack(chunk)
        if magic != PARTITION_MAGIC:
            raise BundleError(f"partition table entry {len(entries)} does not start with AA 50")
        entries.append({"type": kind, "subtype": subtype, "offset": offset, "size": size,
                        "label": label.split(b"\0", 1)[0].decode("ascii", "replace"), "flags": flags})
    if not entries:
        raise BundleError("the partition table is empty")
    return entries


def image_chip(image: bytes) -> tuple[str, int]:
    """Chip name and bootloader address, from the header of an application image."""
    if len(image) < 24 or image[0] != IMAGE_MAGIC:
        raise BundleError("firmware.bin does not start with the ESP image magic byte E9")
    chip_id = struct.unpack_from("<H", image, 12)[0]
    if chip_id not in CHIPS:
        raise BundleError(f"firmware.bin was built for an unknown chip (chip_id 0x{chip_id:04X})")
    return CHIPS[chip_id]


def layout(table: list[dict]) -> dict:
    """Where the application, the OTA selection data and the file system live, from the partition table."""
    apps = [entry for entry in table if entry["type"] == TYPE_APP]
    factory = [entry for entry in apps if entry["subtype"] == APP_FACTORY]
    first_ota = [entry for entry in apps if entry["subtype"] == APP_OTA_FIRST]
    if not (factory or first_ota):
        raise BundleError("the partition table has neither a factory nor an ota_0 application partition")
    application = (factory or first_ota)[0]
    otadata = next((entry for entry in table if entry["type"] == TYPE_DATA and entry["subtype"] == DATA_OTA), None)
    file_system = next((entry for entry in table if entry["type"] == TYPE_DATA and entry["subtype"] in DATA_FILE_SYSTEMS), None)
    return {"application": application, "otadata": otadata, "file_system": file_system,
            "end": max(entry["offset"] + entry["size"] for entry in table)}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def find_boot_app0() -> Path | None:
    """The image Arduino-ESP32 writes to the OTA selection partition, from the PlatformIO packages."""
    packages = Path.home() / ".platformio" / "packages"
    found = sorted(packages.glob("framework-arduinoespressif32*/tools/partitions/boot_app0.bin"))
    return found[0] if found else None


def collect_environment(build: Path, target: str, out: Path, boot_app0: Path | None) -> dict:
    """Copies one PlatformIO environment (.pio/build/<name>) into the bundle and returns its description."""
    needed = {name: build / name for name in ("bootloader.bin", "partitions.bin", "firmware.bin")}
    missing = [name for name, path in needed.items() if not path.is_file()]
    if missing:
        raise BundleError(f"{build}: missing {', '.join(missing)} (run `pio run` in the project first)")

    chip, bootloader_offset = image_chip(needed["firmware.bin"].read_bytes())
    table = parse_partition_table(needed["partitions.bin"].read_bytes())
    where = layout(table)
    destination = out / target / build.name
    destination.mkdir(parents=True, exist_ok=True)

    parts = []

    def add(role: str, source: Path, offset: int, limit: int | None = None) -> None:
        size = source.stat().st_size
        if limit is not None and size > limit:
            raise BundleError(f"{source.name} is {size} bytes but its partition holds {limit}")
        shutil.copyfile(source, destination / source.name)
        parts.append({"role": role, "file": source.name, "offset": offset, "size": size, "sha256": sha256(source)})

    add("bootloader", needed["bootloader.bin"], bootloader_offset, PARTITION_TABLE_OFFSET - bootloader_offset)
    add("partitions", needed["partitions.bin"], PARTITION_TABLE_OFFSET)
    if where["otadata"] and boot_app0 and boot_app0.is_file():
        add("otadata", boot_app0, where["otadata"]["offset"], where["otadata"]["size"])
    add("application", needed["firmware.bin"], where["application"]["offset"], where["application"]["size"])
    image = next((build / name for name in FILE_SYSTEM_IMAGES if (build / name).is_file()), None)
    if image and where["file_system"]:
        add("filesystem", image, where["file_system"]["offset"], where["file_system"]["size"])

    description = {
        "target": target,
        "environment": build.name,
        "path": f"{target}/{build.name}",
        "chip": chip,
        # The Studio blanks this region when no "otadata" part is listed, so an old OTA choice cannot win.
        "otadata": ({"offset": where["otadata"]["offset"], "size": where["otadata"]["size"]} if where["otadata"] else None),
        "flash_bytes_needed": where["end"],
        "parts": parts,
    }
    (destination / "flash.json").write_text(json.dumps(description, indent=2) + "\n", encoding="utf-8", newline="\n")
    return description


def targets_with_builds(repository: Path) -> list[Path]:
    """Every folder with a platformio.ini that has build output, in a stable order."""
    found = []
    for area in AREAS:
        for ini in sorted((repository / area).rglob("platformio.ini")):
            if ".pio" in ini.parts:
                continue
            if any((ini.parent / ".pio" / "build").glob("*/firmware.bin")):
                found.append(ini.parent)
    return found


def collect(project: Path, out: Path, repository: Path, boot_app0: Path | None) -> list[dict]:
    project = project.resolve()
    try:
        target = project.relative_to(repository.resolve()).as_posix()
    except ValueError as error:
        raise BundleError(f"{project} is not inside the repository") from error
    builds = sorted(path.parent for path in (project / ".pio" / "build").glob("*/firmware.bin"))
    if not builds:
        raise BundleError(f"{target}: nothing was built yet (run `pio run` in this folder first)")
    return [collect_environment(build, target, out, boot_app0) for build in builds]


def write_index(root: Path, commit: str | None) -> dict:
    """Gathers every flash.json under root into index.json, the one file the Studio downloads first."""
    targets = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(root.rglob("flash.json"))]
    index = {"schema": SCHEMA, "generated_by": "tools/firmware_bundle.py", "commit": commit, "targets": targets}
    root.mkdir(parents=True, exist_ok=True)
    (root / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8", newline="\n")
    return index


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    gather = commands.add_parser("collect", help="copy the flashable files of built projects")
    gather.add_argument("project", nargs="?", help="folder that contains platformio.ini")
    gather.add_argument("--all", action="store_true", help="every project that has build output")
    gather.add_argument("--out", required=True, help="bundle folder, for example docs/firmware")
    gather.add_argument("--boot-app0", help="path of boot_app0.bin (default: found in the PlatformIO packages)")
    listing = commands.add_parser("index", help="write index.json for a bundle folder")
    listing.add_argument("root", help="bundle folder")
    listing.add_argument("--commit", help="commit the firmware was built from")
    options = parser.parse_args(arguments)

    try:
        if options.command == "index":
            index = write_index(Path(options.root), options.commit)
            print(f"[OK] {options.root}/index.json: {len(index['targets'])} firmware target(s)")
            return 0
        if bool(options.project) == bool(options.all):
            parser.error("give one project folder, or --all")
        out = Path(options.out)
        boot_app0 = Path(options.boot_app0) if options.boot_app0 else find_boot_app0()
        projects = targets_with_builds(REPOSITORY) if options.all else [Path(options.project)]
        if not projects:
            raise BundleError("no project has build output yet (run `pio run` in a project first)")
        for project in projects:
            for description in collect(project, out, REPOSITORY, boot_app0):
                roles = ", ".join(part["role"] for part in description["parts"])
                print(f"[OK] {description['path']}: {description['chip']}, {roles}")
        if options.all:
            index = write_index(out, None)
            print(f"[OK] {out}/index.json: {len(index['targets'])} firmware target(s)")
        return 0
    except BundleError as error:
        print(f"[FAIL] {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
