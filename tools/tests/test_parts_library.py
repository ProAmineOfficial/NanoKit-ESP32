# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The shared parts library of Circuit Studio: registry/parts.yaml, the files drawn from it, and the preview scripts."""

from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
STUDIO = ROOT / "docs" / "circuit-studio"
sys.path.insert(0, str(ROOT / "tools"))

LIBRARY = yaml.safe_load((ROOT / "registry" / "parts.yaml").read_text(encoding="utf-8"))
PARTS = {part["id"]: part for part in LIBRARY["parts"]}
PUBLISHED = json.loads((STUDIO / "parts.json").read_text(encoding="utf-8"))
CATALOG = json.loads((STUDIO / "studio-data.json").read_text(encoding="utf-8"))


def manifests():
    for path in sorted(ROOT.glob("*/**/nanokit.yaml")):
        if ".pio" in path.parts or "templates" in path.parts:
            continue
        yield path, yaml.safe_load(path.read_text(encoding="utf-8"))


def test_part_ids_are_stable_names():
    assert len(PARTS) == len(LIBRARY["parts"]), "two parts share an id"
    for identity, part in PARTS.items():
        assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", identity), identity
        assert part["name"] and part["what"], identity
        assert part["representation"] in {"model", "onboard", "none"}, identity
        if part["representation"] == "model":
            assert part.get("model"), f"{identity}: a part shown as a model names its model"


def test_every_component_of_every_project_names_a_known_part():
    for path, manifest in manifests():
        for component in manifest.get("components") or []:
            part = component.get("part")
            assert part, f"{path.relative_to(ROOT)}: component {component['id']} has no part"
            assert part == "none" or part in PARTS, f"{path.relative_to(ROOT)}: unknown part {part}"
            for extra in component.get("also") or []:
                assert extra in PARTS, f"{path.relative_to(ROOT)}: unknown part {extra}"
            assert int(component.get("quantity", 1)) >= 1


def test_a_group_of_sensors_is_one_part_with_a_quantity():
    maze = yaml.safe_load((ROOT / "graduation_projects_for_universities_and_institutes" / "04_maze_mapping_robot" / "nanokit.yaml").read_text(encoding="utf-8"))
    sonars = next(component for component in maze["components"] if component["part"] == "hc-sr04")
    assert sonars["quantity"] == 3
    assert "hc-sr04" in PARTS and not any("triple" in identity or "x3" in identity for identity in PARTS)


def test_the_onboard_led_is_a_place_on_the_board_not_a_model():
    led = PARTS["nanokit-onboard-led"]
    assert led["representation"] == "onboard" and not led.get("model")
    published = next(part for part in PUBLISHED["parts"] if part["id"] == "nanokit-onboard-led")
    assert "asset" not in published or not published["asset"].get("model")


def test_the_relay_module_keeps_the_facts_of_the_smart_home_project():
    home = yaml.safe_load((ROOT / "applications_on_platformio_and_circuit_studio" / "smart_home_touch_control" / "nanokit.yaml").read_text(encoding="utf-8"))
    relay = next(component for component in home["components"] if component["id"] == "relay_module")
    assert relay["part"] == "relay-module-4ch-hw280"
    lamp = next(pin for pin in relay["pins"] if str(pin["pin"]).startswith("IN2"))
    registry = yaml.safe_load((ROOT / "registry" / "nanokit-esp32.yaml").read_text(encoding="utf-8"))
    header = next(pin["header"] for pin in registry["pins"] if pin.get("gpio") == lamp["gpio"])
    assert (header, lamp["gpio"]) == (39, 17), "the lamp is IN2 on Pin 39 / GPIO17"
    text = json.dumps(PARTS["relay-module-4ch-hw280"]).lower()
    assert "active low" not in text and "active-low" not in text, "the library states no switching level: the project does"
    firmware = (ROOT / "applications_on_platformio_and_circuit_studio" / "smart_home_touch_control" / "src" / "main.cpp").read_text(encoding="utf-8")
    assert re.search(r"RELAY_ON_LEVEL\s*=\s*HIGH", firmware), "the smart home relays switch on HIGH"


def test_an_edition_inherits_the_parts_of_its_original():
    by_id = {project["id"]: project for project in CATALOG["projects"]}
    original = {(row["component"], row["part"]) for row in by_id["open_source/nanokit_drone_4x_quadcopter"]["parts"]}
    edition = {(row["component"], row["part"]) for row in by_id["graduation/nanokit_drone_4x"]["parts"]}
    assert original and original == edition


def test_published_library_matches_the_registry():
    published = {part["id"]: part for part in PUBLISHED["parts"]}
    assert set(published) == set(PARTS)
    for identity, part in published.items():
        assert part["license"] and part["origin"] and part["verification"], f"{identity}: origin, license and verification are recorded"
        if PARTS[identity]["representation"] == "model":
            assert part["fidelity"] in {"illustrative", "nominal"}, identity
            assert (STUDIO / part["asset"]["model"]).is_file() and (STUDIO / part["asset"]["preview"]).is_file(), identity


def test_models_are_self_contained_gltf_files():
    for part in PUBLISHED["parts"]:
        if not part.get("asset", {}).get("model"):
            continue
        blob = (STUDIO / part["asset"]["model"]).read_bytes()
        magic, version, length = struct.unpack_from("<4sII", blob, 0)
        assert (magic, version, length) == (b"glTF", 2, len(blob)), part["id"]
        size, kind = struct.unpack_from("<II", blob, 12)
        assert kind == 0x4E4F534A
        document = json.loads(blob[20:20 + size])
        assert all("uri" not in buffer for buffer in document["buffers"]), f"{part['id']}: nothing is loaded from elsewhere"
        assert "images" not in document and "textures" not in document
        info = document["extras"]["nanokit"]
        assert info["part"] == part["id"] and info["fidelity"] == part["fidelity"]
        assert len(blob) < 200_000, f"{part['id']}: a preview model stays light"


def test_still_pictures_have_a_transparent_background():
    image = pytest.importorskip("PIL.Image")
    for part in PUBLISHED["parts"]:
        if not part.get("asset", {}).get("preview"):
            continue
        picture = image.open(STUDIO / part["asset"]["preview"])
        assert picture.format == "WEBP" and picture.mode == "RGBA", part["id"]
        alpha = picture.getchannel("A")
        width, height = picture.size
        assert all(alpha.getpixel(corner) == 0 for corner in [(0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)]), part["id"]
        low, high = alpha.getextrema()
        assert high == 255, f"{part['id']}: the part itself is opaque"


def test_the_files_are_those_of_the_current_sources():
    pytest.importorskip("numpy")
    import parts_library
    assert parts_library.main(["--check"]) == 0


@pytest.mark.parametrize("script", ["parts.js", "parts-viewer.js"])
def test_the_preview_cannot_reach_a_board(script):
    text = (STUDIO / script).read_text(encoding="utf-8")
    for word in ("navigator.serial", "navigator.usb", "requestPort", "setSignals", "getWriter", "WebSocket", "XMLHttpRequest", "sendBeacon", "nanokitBoard", "esptool"):
        assert word not in text, f"{script} must not use {word}"
    for address in re.findall(r"https?://[^\s\"')]+", text):
        assert address.startswith(("http://www.w3.org/", "https://proamine.tech")), f"{script} names {address}"
    if script == "parts.js":
        assert re.findall(r"fetch\(([^)]*)\)", text) == ["release.asset(part.asset.model"], "the only download is the model of a part, from the same release"


def test_the_page_loads_the_preview_after_the_studio():
    page = (STUDIO / "index.html").read_text(encoding="utf-8")
    order = [page.index(f'src="{name}"') for name in ("release.js", "catalog.js", "studio.js", "parts-viewer.js", "parts.js")]
    assert order == sorted(order)
    assert 'href="parts.css"' in page
