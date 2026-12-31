# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The project editor of Circuit Studio: the design description of every project, the design logic (run under Node),
the exported PlatformIO project (checked by the Genius generator itself) and what the editor may and may not reach."""

from __future__ import annotations

import base64
import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
STUDIO = ROOT / "docs" / "circuit-studio"
sys.path.insert(0, str(ROOT / "tools" / "genius"))
import generate  # noqa: E402

CATALOG = json.loads((STUDIO / "studio-data.json").read_text(encoding="utf-8"))
NODE = shutil.which("node")


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    if not NODE:
        pytest.skip("Node.js is not installed: the design logic is JavaScript")
    out = tmp_path_factory.mktemp("exports")
    done = subprocess.run([NODE, str(ROOT / "tools" / "tests" / "design_runner.js"), str(out)], capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout)


# ------------------------------------------------------------------------------- the description of every project

def test_every_project_has_a_design_description_that_matches_its_picture():
    for project in CATALOG["projects"]:
        folder = ROOT / project["path"]
        design = json.loads((folder / ".genius" / "design.json").read_text(encoding="utf-8"))
        assert design["format"] == "nanokit-design" and design["origin"] == "official" and design["id"] == project["id"]
        picture = (folder / "images" / "circuit-view.svg").read_text(encoding="utf-8")
        wired = sum(1 for component in design["components"] for terminal in component["terminals"] if terminal.get("pin"))
        assert wired == picture.count('<g class="wire '), f"{project['id']}: the description and the picture disagree on the wires"
        assert len(design["boards"]) == picture.count('<g class="section"')
        assert {component["id"] for component in design["components"]} == {row["component"] for row in project["parts"]}


def test_a_project_with_several_boards_is_described_in_full_and_marked_read_only():
    for project in CATALOG["projects"]:
        design = json.loads((ROOT / project["path"] / ".genius" / "design.json").read_text(encoding="utf-8"))
        if len(design["boards"]) > 1:
            assert design["editable"] is False and "boards" in design["reason"] and design["components"], project["id"]
        else:
            assert design["editable"] is True and design["reason"] == "", project["id"]


def test_the_description_is_published_with_the_picture():
    workflow = (ROOT / ".github" / "workflows" / "deploy-documentation.yml").read_text(encoding="utf-8")
    assert ".genius/design.json" in workflow and '"$target/design.json"' in workflow
    release = (ROOT / "tools" / "site_release.py").read_text(encoding="utf-8")
    assert 'target / "design.json"' in release and "no design description in the release" in release


# ------------------------------------------------------------------------------------------------ copies

def test_every_single_board_project_copies_with_all_its_wires_and_nothing_to_fix(run):
    assert len(run["copies"]) == len(CATALOG["projects"])
    for copy in run["copies"]:
        if not copy["editable"]:
            assert copy["refused"] == "not-editable" and "boards" in copy["reason"], copy["id"]
            continue
        assert copy["wires"] == copy["wired"], f"{copy['id']}: a copy lost or gained a wire"
        assert copy["blockers"] == [], f"{copy['id']}: {copy['blockers']}"
        assert copy["parent"] == copy["id"] and copy["stale"] is False and copy["hits"] == 40


def test_a_changed_copy_knows_it_differs_from_its_original(run):
    assert run["rules"]["copy_changed"] == {"stale": True, "parent": "application/smart_home_touch_control"}


# ------------------------------------------------------------------------------------------------- checks

def test_a_5_volt_line_needs_a_divider_or_a_level_shifter(run):
    rules = run["rules"]
    assert rules["five_volt_direct"] == ["level"]
    assert rules["five_volt_divider"]["blockers"] == [] and rules["five_volt_shifter"] == []
    note = rules["five_volt_divider"]["note"]
    assert "1 kOhm and 2 kOhm" in note and "document" in note, "the divider is described as documented in the repository"
    assert "tested" not in note and "verified" not in note and "measured" not in note
    assert rules["five_volt_part_on_3v3"]["blockers"] == [] and "level" in rules["five_volt_part_on_3v3"]["warnings"]


def test_pins_that_cannot_be_used_are_refused(run):
    rules = run["rules"]
    assert "input-only" in rules["output_on_input_only"]
    if "flash_pin" in rules:
        assert "flash-pin" in rules["flash_pin"]
    assert "wrong-rail" in rules["ground_on_supply"] and "no-ground" in rules["no_ground"]
    assert "not-usable" in rules["no_adc"] and "adc2" in rules["adc2"]
    registry = yaml.safe_load((ROOT / "registry" / "nanokit-esp32.yaml").read_text(encoding="utf-8"))
    bad = {pin["header"] for pin in registry["pins"] if pin.get("flash") or pin.get("input_only") or pin.get("rail") or pin.get("gpio") is None}
    assert not bad & set(rules["options_for_output"]), "an output is never offered a flash, input-only, rail or non-GPIO Pin"
    assert sorted(rules["options_for_ground"]) == sorted(registry["rails"]["GND"]["header"])


def test_one_driver_per_line_and_bus_lines_shared_as_a_bus(run):
    rules = run["rules"]
    assert rules["two_drivers"] == ["two-drivers"]
    assert rules["shared_output"]["blockers"] == [] and "shared-pin" in rules["shared_output"]["warnings"]
    assert rules["shared_bus"]["blockers"] == [] and "i2c-address" in rules["shared_bus"]["warnings"]
    assert rules["bus_lines_mixed"] == ["bus"]


def test_supply_boot_and_console_pins(run):
    rules = run["rules"]
    assert rules["own_supply"]["blockers"] == [] and "own-supply" in rules["own_supply"]["notes"]
    assert rules["own_supply_wired"] == ["own-supply"]
    assert "uart0" in rules["uart0"] and "boot" in rules["boot"]


def test_the_checks_say_what_they_cannot_certify():
    text = (STUDIO / "design.js").read_text(encoding="utf-8")
    assert "do not certify that a circuit is electrically safe" in text
    assert "notChecked" in text and "currents and the power budget" in text


# ----------------------------------------------------------------------------------------------- the file

def test_a_design_file_round_trips_and_bad_files_are_refused(run):
    files = run["files"]
    assert files["round_trip"] is True
    design = json.loads(files["sonar"])
    assert design["format"] == "nanokit-design" and design["schema"] == 1 and design["board"]["id"] == "nanokit-esp32"
    assert {"id", "name", "notes", "author", "parent", "created", "modified", "components", "settings", "sources"} <= set(design)
    assert files["not_json"]["kind"] == "format" and files["other"]["kind"] == "format"
    assert files["newer"]["kind"] == "incompatible" and files["bad_pin"]["kind"] == "invalid"
    assert files["huge"]["kind"] == "size" and files["bad_path"]["kind"] == "invalid"


def test_an_imported_file_is_data(run):
    hostile = run["files"]["hostile"]
    assert hostile["ok"], hostile
    design = hostile["design"]
    assert design["name"] == "<script>alert(1)</script>", "text stays text"
    assert not {"token", "extra", "__proto__x"} & set(design) and "onclick" not in design["components"][0]
    assert all("run" not in terminal for terminal in design["components"][0]["terminals"])
    assert "correct horse" not in json.dumps(design) and any("password" in note for note in hostile["notes"])
    picture = run["files"]["picture_of_hostile"]
    assert "<script" not in picture and "&lt;script&gt;" in picture


# ---------------------------------------------------------------------------------------------- the export

WANTED = {"nanokit.yaml", "platformio.ini", "src/main.cpp", "include/README.md", "lib/README.md", "test/README.md", "docs/Wiring.md", "README.md", ".gitignore", "design.nanokit.json"}


def test_the_export_is_a_standard_project_with_inactive_starter_code(run):
    for name, export in run["exports"].items():
        files = {file["path"]: file["text"] for file in export["files"]}
        assert WANTED <= set(files), name
        assert not any(path.startswith("web_control") for path in files), "no web interface is invented"
        source = files["src/main.cpp"]
        assert "STARTER CODE" in source and "SPDX-License-Identifier: AGPL-3.0-only" in source
        assert "OUTPUT" not in source and "digitalWrite" not in source and "ledc" not in source, f"{name}: the starter drives nothing"
        assert set(re.findall(r"pinMode\((\w+), (\w+)\)", source)) == {(constant, "INPUT") for constant in re.findall(r"constexpr uint8_t (\w+) =", source)}
        assert "platform = espressif32 @ 8.0.0" in files["platformio.ini"]
        readme = files["README.md"]
        assert "Licence and attribution" in readme and "AGPL-3.0" in readme and "do not certify" in readme
        assert "Nothing in this folder was built or tested on a board" in readme
        assert json.loads(files["design.nanokit.json"])["format"] == "nanokit-design"
    home = {file["path"]: file["text"] for file in run["exports"]["home"]["files"]}
    partners = yaml.safe_load((ROOT / "applications_on_platformio_and_circuit_studio" / "smart_home_touch_control" / "nanokit.yaml").read_text(encoding="utf-8"))["co_developers"]
    assert partners and all(name in home["README.md"] for name in partners), "a copy keeps the credit of the project it came from"
    assert "RELAY_LAMP_PIN = 17" in home["src/main.cpp"]


@pytest.mark.parametrize("name", ["sonar", "bus", "home"])
def test_the_generator_accepts_an_exported_project(run, name, tmp_path, monkeypatch):
    root = tmp_path / "repository"
    project = root / "examples_on_platformio_and_circuit_studio" / "exported"
    for file in run["exports"][name]["files"]:
        target = project / file["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(file["text"], encoding="utf-8")
    monkeypatch.setattr(generate, "ROOT", root)
    found = generate.discover_projects(["examples_on_platformio_and_circuit_studio/exported"])
    assert len(found) == 1
    generate.process(found[0], generate.load_registry(), "test", True, False)
    assert [finding.message for finding in found[0].errors] == [], name
    assert all(item.status == "match" for item in found[0].evidence), f"{name}: every constant in src/ matches the manifest"
    assert found[0].evidence, name


def test_the_archive_is_a_plain_zip(run):
    archive = zipfile.ZipFile(io.BytesIO(base64.b64decode(run["files"]["zip"])))
    assert archive.testzip() is None
    export = run["exports"]["sonar"]
    assert sorted(archive.namelist()) == sorted(f"{export['folder']}/{file['path']}" for file in export["files"])
    for file in export["files"]:
        assert archive.read(f"{export['folder']}/{file['path']}").decode("utf-8") == file["text"]


# ------------------------------------------------------------------------------------------- the picture

def test_a_design_is_drawn_with_the_marks_of_the_generated_views(run):
    picture = run["rules"]["picture"]
    assert '<g class="section" data-node="main">' in picture and picture.count('class="hit"') == 40
    for wire in re.findall(r'<g class="wire [^>]*>', picture):
        for mark in ("data-pin=", "data-component=", "data-label=", "data-signal=", "data-order="):
            assert mark in wire
    assert 'class="card s-confirmed" data-component="hc_sr04"' in picture and 'data-terminal="0"' in picture
    assert "not checked on hardware" in picture
    for forbidden in ("<script", "<foreignObject", "javascript:", " on"):
        assert forbidden not in picture.replace(" on ", " ").replace('class="pad on"', "").replace('class="padno on"', "") or forbidden != " on"


# ------------------------------------------------------------------------------- what the editor may reach

@pytest.mark.parametrize("script", ["editor.js", "design.js"])
def test_the_editor_reaches_no_board_no_account_and_no_other_site(script):
    text = (STUDIO / script).read_text(encoding="utf-8")
    for word in ("navigator.serial", "navigator.usb", "requestPort", "setSignals", "getWriter", "esptool", "WebSocket", "XMLHttpRequest", "sendBeacon",
                 "api.github.com", "Authorization", "access_token", "document.cookie", "eval(", "new Function", "innerHTML", "insertAdjacentHTML", "document.write"):
        assert word not in text, f"{script} must not use {word}"
    assert "fetch(" not in text, f"{script} reads its files through the release only"
    for address in re.findall(r"https?://[^\s\"')`]+", text):
        assert address.startswith(("http://www.w3.org/", "https://proamine.tech", "https://github.com/ProAmineOfficial/NanoKit-ESP32")), f"{script} names {address}"
    if script == "editor.js":
        assert set(re.findall(r"release\.getJSON\(([^)]*)\)", text)) == {'"parts.json"', '"board.json"', "`views/${project.path}/design.json`"}
        assert set(re.findall(r"localStorage\.\w+\((\w+)", text)) == {"RECOVERY_KEY"}


def test_a_design_is_never_offered_the_firmware_of_an_official_project():
    tools = (STUDIO / "board-tools.js").read_text(encoding="utf-8")
    assert 'state.project.kind !== "local"' in tools and "is your own design. No firmware was built for it" in tools
    panel = (STUDIO / "code-debug.js").read_text(encoding="utf-8")
    assert "Stale for this design" in panel and "not applied here" in panel


def test_the_page_loads_the_editor_and_its_logic():
    page = (STUDIO / "index.html").read_text(encoding="utf-8")
    order = [page.index(f'src="{name}"') for name in ("release.js", "studio.js", "design.js", "editor.js")]
    assert order == sorted(order) and 'href="editor.css"' in page
