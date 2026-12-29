# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""One electrical definition and one firmware for two projects: `hardware_from` and firmware `sources`.

The academic edition of NanoKit Drone 4X is the first project that uses both. These tests keep it from
drifting away from the open-source project it builds on.
"""
import configparser
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "genius"))

import manifest_reference as mr  # noqa: E402

ORIGINAL = ROOT / "open_source_projects_on_platformio_and_circuit_studio" / "nanokit_drone_4x_quadcopter"
EDITION = ROOT / "graduation_projects_for_universities_and_institutes" / "nanokit_drone_4x"
SOURCE_SUFFIXES = {".cpp", ".h", ".hpp", ".c", ".ino", ".html", ".css", ".js"}


def manifest(folder: Path) -> dict:
    return yaml.safe_load((folder / "nanokit.yaml").read_text(encoding="utf-8"))


def write(folder: Path, content: dict) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "nanokit.yaml").write_text(yaml.safe_dump(content), encoding="utf-8")
    return folder


def test_a_manifest_without_a_reference_is_returned_unchanged():
    own = {"name": "x", "components": [{"id": "led"}]}
    assert mr.resolve(Path("."), own) == (own, [], [])


def test_the_hardware_of_the_named_project_is_used_and_the_rest_stays_its_own(tmp_path):
    write(tmp_path / "base", {"name": "Base", "status": "complete", "components": [{"id": "led"}], "buses": [{"id": "i2c0"}], "links": [{"from": "a"}]})
    edition = {"name": "Edition", "status": "bench-development", "hardware_from": "../base", "firmware": [{"id": "main", "path": "firmware"}]}
    merged, inputs, errors = mr.resolve(tmp_path / "edition", edition)
    assert errors == [] and inputs == [(tmp_path / "base" / "nanokit.yaml").resolve()]
    assert merged["components"] == [{"id": "led"}] and merged["buses"] == [{"id": "i2c0"}] and merged["links"] == [{"from": "a"}]
    assert (merged["name"], merged["status"], merged["firmware"]) == ("Edition", "bench-development", edition["firmware"])
    assert "components" not in edition, "the manifest given to resolve() is not changed"


def test_a_reference_cannot_be_combined_with_own_hardware_or_chained(tmp_path):
    write(tmp_path / "base", {"components": [{"id": "led"}]})
    merged, _, errors = mr.resolve(tmp_path / "edition", {"hardware_from": "../base", "components": [{"id": "other"}]})
    assert errors == ["`components` comes from the project named in hardware_from; remove it from this manifest."] and merged["components"] == [{"id": "other"}]
    write(tmp_path / "middle", {"hardware_from": "../base"})
    assert "not another reference" in mr.resolve(tmp_path / "edition", {"hardware_from": "../middle"})[2][0]
    assert "holds no nanokit.yaml" in mr.resolve(tmp_path / "edition", {"hardware_from": "../nowhere"})[2][0]


def test_the_sources_of_a_target_can_live_in_another_project(tmp_path):
    assert mr.sources_folder(tmp_path, {"path": "firmware"}) == (tmp_path / "firmware").resolve()
    assert mr.sources_folder(tmp_path / "a", {"path": "firmware", "sources": "../b/firmware"}) == (tmp_path / "b" / "firmware").resolve()
    assert mr.sources_folder(tmp_path, {}) == tmp_path.resolve()


def test_the_academic_drone_edition_describes_the_hardware_of_the_open_source_project():
    edition = manifest(EDITION)
    assert (EDITION / edition["hardware_from"]).resolve() == ORIGINAL
    assert not any(edition.get(key) for key in mr.SHARED_KEYS)
    merged, _, errors = mr.resolve(EDITION, edition)
    assert errors == [] and merged["components"] == manifest(ORIGINAL)["components"] and merged["buses"] == manifest(ORIGINAL)["buses"]
    assert edition["category"] == "graduation" and edition["status"] != "complete", "an edition nobody built on a bench is not complete"


def test_the_academic_drone_edition_holds_no_copy_of_the_firmware():
    copies = [path.relative_to(EDITION).as_posix() for path in EDITION.rglob("*")
              if path.is_file() and path.suffix in SOURCE_SUFFIXES and ".pio" not in path.parts and "test" not in path.relative_to(EDITION).parts[:1]]
    assert copies == [], "the edition builds the reference firmware; a copied source file would drift"
    targets = {target["id"]: target for target in manifest(EDITION)["firmware"]}
    for target in manifest(ORIGINAL)["firmware"]:
        mine = targets[target["id"]]
        assert mr.sources_folder(EDITION, mine) == (ORIGINAL / target["path"]).resolve()
        assert (EDITION / mine["path"] / "platformio.ini").is_file()


def test_the_build_entries_of_the_edition_repeat_the_environment_of_the_original():
    for target in manifest(ORIGINAL)["firmware"]:
        original, entry = configparser.ConfigParser(), configparser.ConfigParser()
        original.read(ORIGINAL / target["path"] / "platformio.ini", encoding="utf-8")
        entry.read(EDITION / target["path"] / "platformio.ini", encoding="utf-8")
        environments = [name for name in original.sections() if name.startswith("env:")]
        assert environments == [name for name in entry.sections() if name.startswith("env:")]
        for name in environments:
            assert dict(entry[name]) == dict(original[name]), f"{target['path']} [{name}] differs from the reference"
        folder = EDITION / target["path"]
        for key in ("src_dir", "include_dir"):
            assert (folder / entry["platformio"][key]).resolve() == (ORIGINAL / target["path"] / key.removesuffix("_dir")).resolve()
        if original.has_option("platformio", "data_dir"):
            assert (folder / entry["platformio"]["data_dir"]).resolve() == (ORIGINAL / target["path"] / original["platformio"]["data_dir"]).resolve()
        for key, value in entry["platformio"].items():
            assert (folder / value).resolve().is_dir() or key in ("lib_dir", "test_dir"), f"{key} = {value} does not exist"
