# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Self-tests for tools/firmware_bundle.py, with build folders made by the test itself.

Run from the repository root:  python -m pytest tools/tests -q
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import firmware_bundle as bundle  # noqa: E402


def entry(kind: int, subtype: int, offset: int, size: int, label: str) -> bytes:
    return struct.pack("<2sBBII16sI", b"\xaa\x50", kind, subtype, offset, size, label.encode(), 0)


def table(*entries: bytes) -> bytes:
    """A partition table as PlatformIO writes it: entries, MD5 line, then FF up to 0xC00 bytes."""
    body = b"".join(entries)
    checksum = b"\xeb\xeb" + b"\xff" * 14 + hashlib.md5(body).digest()
    return (body + checksum).ljust(0xC00, b"\xff")


# The layout of default.csv in Arduino-ESP32 (4 MB flash, two OTA slots, SPIFFS-type data partition).
DEFAULT_TABLE = table(
    entry(1, 0x02, 0x9000, 0x5000, "nvs"),
    entry(1, 0x00, 0xE000, 0x2000, "otadata"),
    entry(0, 0x10, 0x10000, 0x140000, "app0"),
    entry(0, 0x11, 0x150000, 0x140000, "app1"),
    entry(1, 0x82, 0x290000, 0x160000, "spiffs"),
    entry(1, 0x03, 0x3F0000, 0x10000, "coredump"),
)
# A single factory application and nothing to select between.
FACTORY_TABLE = table(
    entry(1, 0x02, 0x9000, 0x6000, "nvs"),
    entry(0, 0x00, 0x10000, 0x300000, "factory"),
    entry(1, 0x83, 0x310000, 0xE0000, "storage"),
)


def image(chip_id: int = 0x0000, size: int = 4096) -> bytes:
    header = bytearray(24)
    header[0] = 0xE9
    struct.pack_into("<H", header, 12, chip_id)
    return bytes(header) + bytes(range(256)) * ((size - 24) // 256 + 1)


def make_build(project: Path, partitions: bytes = DEFAULT_TABLE, environment: str = "nanokit_esp32",
               chip_id: int = 0x0000, file_system: str | None = None) -> Path:
    build = project / ".pio" / "build" / environment
    build.mkdir(parents=True)
    (project / "platformio.ini").write_text("[env:%s]\n" % environment, encoding="utf-8")
    (build / "bootloader.bin").write_bytes(b"\xe9" + b"\x01" * 2000)
    (build / "partitions.bin").write_bytes(partitions)
    (build / "firmware.bin").write_bytes(image(chip_id))
    if file_system:
        (build / file_system).write_bytes(b"\x02" * 8192)
    return build


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    (tmp_path / "examples_on_platformio_and_circuit_studio").mkdir()
    return tmp_path


def roles(description: dict) -> dict:
    return {part["role"]: part for part in description["parts"]}


def test_partition_table_is_read_until_the_end_marker():
    entries = bundle.parse_partition_table(DEFAULT_TABLE)
    assert [item["label"] for item in entries] == ["nvs", "otadata", "app0", "app1", "spiffs", "coredump"]
    assert entries[2] == {"type": 0, "subtype": 0x10, "offset": 0x10000, "size": 0x140000, "label": "app0", "flags": 0}


def test_partition_table_without_the_magic_is_refused():
    with pytest.raises(bundle.BundleError, match="AA 50"):
        bundle.parse_partition_table(b"\x00" * 64)
    with pytest.raises(bundle.BundleError, match="empty"):
        bundle.parse_partition_table(b"\xff" * 0xC00)


def test_addresses_come_from_the_partition_table(repository: Path, tmp_path: Path):
    project = repository / "examples_on_platformio_and_circuit_studio" / "blink"
    make_build(project, file_system="littlefs.bin")
    boot_app0 = tmp_path / "boot_app0.bin"
    boot_app0.write_bytes(b"\x03" * 0x2000)
    out = tmp_path / "out"

    [description] = bundle.collect(project, out, repository, boot_app0)

    assert description["path"] == "examples_on_platformio_and_circuit_studio/blink/nanokit_esp32"
    assert description["chip"] == "ESP32"
    parts = roles(description)
    assert {name: part["offset"] for name, part in parts.items()} == {
        "bootloader": 0x1000, "partitions": 0x8000, "otadata": 0xE000, "application": 0x10000, "filesystem": 0x290000}
    assert description["otadata"] == {"offset": 0xE000, "size": 0x2000}
    assert description["flash_bytes_needed"] == 0x400000
    for part in description["parts"]:
        copied = out / description["path"] / part["file"]
        assert copied.stat().st_size == part["size"]
        assert hashlib.sha256(copied.read_bytes()).hexdigest() == part["sha256"]
    assert json.loads((out / description["path"] / "flash.json").read_text(encoding="utf-8")) == description


def test_factory_layout_and_a_missing_boot_app0(repository: Path, tmp_path: Path):
    project = repository / "examples_on_platformio_and_circuit_studio" / "factory_layout"
    make_build(project, partitions=FACTORY_TABLE, file_system="littlefs.bin")

    [description] = bundle.collect(project, tmp_path / "out", repository, None)

    parts = roles(description)
    assert "otadata" not in parts and description["otadata"] is None
    assert parts["application"]["offset"] == 0x10000
    assert parts["filesystem"]["offset"] == 0x310000


def test_ota_layout_without_boot_app0_still_says_where_the_selection_data_is(repository: Path, tmp_path: Path):
    project = repository / "examples_on_platformio_and_circuit_studio" / "blink"
    make_build(project)

    [description] = bundle.collect(project, tmp_path / "out", repository, None)

    assert "otadata" not in roles(description)
    assert description["otadata"] == {"offset": 0xE000, "size": 0x2000}     # the Studio blanks this region
    assert "filesystem" not in roles(description)


def test_bootloader_address_follows_the_chip(repository: Path, tmp_path: Path):
    project = repository / "examples_on_platformio_and_circuit_studio" / "s3_board"
    make_build(project, chip_id=0x0009)

    [description] = bundle.collect(project, tmp_path / "out", repository, None)

    assert description["chip"] == "ESP32-S3"
    assert roles(description)["bootloader"]["offset"] == 0x0


def test_every_environment_of_a_project_is_collected(repository: Path, tmp_path: Path):
    project = repository / "examples_on_platformio_and_circuit_studio" / "two_targets"
    make_build(project, environment="nanokit_esp32")
    second = project / ".pio" / "build" / "nanokit_camera_audio"
    second.mkdir()
    for name in ("bootloader.bin", "partitions.bin", "firmware.bin"):
        (second / name).write_bytes((project / ".pio" / "build" / "nanokit_esp32" / name).read_bytes())

    found = bundle.collect(project, tmp_path / "out", repository, None)

    assert [item["environment"] for item in found] == ["nanokit_camera_audio", "nanokit_esp32"]


def test_problems_are_reported_in_words(repository: Path, tmp_path: Path):
    project = repository / "examples_on_platformio_and_circuit_studio" / "blink"
    with pytest.raises(bundle.BundleError, match="nothing was built yet"):
        project.mkdir()
        bundle.collect(project, tmp_path / "out", repository, None)

    build = make_build(project)
    (build / "bootloader.bin").unlink()
    with pytest.raises(bundle.BundleError, match="missing bootloader.bin"):
        bundle.collect_environment(build, "examples_on_platformio_and_circuit_studio/blink", tmp_path / "out", None)

    (build / "bootloader.bin").write_bytes(b"\xe9" * 100)
    (build / "firmware.bin").write_bytes(b"\x00" * 100)
    with pytest.raises(bundle.BundleError, match="magic byte E9"):
        bundle.collect(project, tmp_path / "out", repository, None)

    (build / "firmware.bin").write_bytes(image(chip_id=0x7777))
    with pytest.raises(bundle.BundleError, match="unknown chip"):
        bundle.collect(project, tmp_path / "out", repository, None)

    (build / "firmware.bin").write_bytes(image(size=0x150000))
    with pytest.raises(bundle.BundleError, match="its partition holds"):
        bundle.collect(project, tmp_path / "out", repository, None)

    with pytest.raises(bundle.BundleError, match="not inside the repository"):
        bundle.collect(repository.parent, tmp_path / "out", repository, None)


def test_index_lists_every_bundle(repository: Path, tmp_path: Path):
    out = tmp_path / "out"
    for name in ("blink", "button"):
        project = repository / "examples_on_platformio_and_circuit_studio" / name
        make_build(project)
        bundle.collect(project, out, repository, None)

    index = bundle.write_index(out, "abc1234")

    assert index["schema"] == 1 and index["commit"] == "abc1234"
    assert [item["path"] for item in index["targets"]] == [
        "examples_on_platformio_and_circuit_studio/blink/nanokit_esp32", "examples_on_platformio_and_circuit_studio/button/nanokit_esp32"]
    assert json.loads((out / "index.json").read_text(encoding="utf-8")) == index


def test_command_line(repository: Path, tmp_path: Path, monkeypatch, capsys):
    project = repository / "examples_on_platformio_and_circuit_studio" / "blink"
    make_build(project)
    monkeypatch.setattr(bundle, "REPOSITORY", repository)
    out = tmp_path / "out"

    assert bundle.main(["collect", "--all", "--out", str(out)]) == 0
    assert "[OK] examples_on_platformio_and_circuit_studio/blink/nanokit_esp32: ESP32, bootloader, partitions, application" in capsys.readouterr().out
    assert (out / "index.json").is_file()

    assert bundle.main(["collect", str(repository / "examples_on_platformio_and_circuit_studio" / "missing"), "--out", str(out)]) == 1
    assert "[FAIL]" in capsys.readouterr().err
