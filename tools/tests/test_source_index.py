# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Self-tests of tools/source_index.py: the data behind the Code panel, Guided Debug and Live Trace.

Two kinds of test. Fixture tests give the tool a small made-up source and check how a place in the code is
found, and what happens when the source changed under a trace file. Repository tests run the tool on every
project and check the statements the walkthroughs make against the firmware they describe.
None of them runs firmware, and none is a statement about hardware.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import source_index as si  # noqa: E402

ROOT = si.ROOT
HOME = ROOT / "applications_on_platformio_and_circuit_studio" / "smart_home_touch_control"
FADE = ROOT / "examples_on_platformio_and_circuit_studio" / "pwm_led_fade"
DRONE = ROOT / "open_source_projects_on_platformio_and_circuit_studio" / "nanokit_drone_4x_quadcopter"
DRONE_ACADEMIC = ROOT / "graduation_projects_for_universities_and_institutes" / "nanokit_drone_4x"
LINE = ROOT / "graduation_projects_for_universities_and_institutes" / "01_line_following_robot"
TRACKED = si.tracked_files()
PINS = si.board_pins()

SOURCE = """\
#include <Arduino.h>
constexpr uint8_t LED_PIN = 26;   // NanoKit Pin 37, GPIO26. The LED_PIN drives the lamp.
constexpr uint8_t BUTTON_PIN = 27;

void report() {
  Serial.print("[LED] ");
  Serial.println(digitalRead(LED_PIN) ? "ON" : "OFF");
}

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
}

void loop() {
  digitalWrite(LED_PIN, HIGH);
  report();
}
"""
MANIFEST = {
    "firmware": [{"id": "main", "path": "."}],
    "components": [
        {"id": "led", "name": "LED", "pins": [{"pin": "Anode", "gpio": 26, "symbol": "LED_PIN", "dir": "out"}]},
        {"id": "button", "name": "Button", "pins": [{"pin": "Contact", "gpio": 27, "symbol": "BUTTON_PIN", "dir": "in"}]},
    ],
}


def targets(text: str = SOURCE) -> dict:
    return {"main": {"id": "main", "files": [{"path": "src/main.cpp", "repository": "x/src/main.cpp", "sha256": "", "text": text}]}}


def anchor(spec: dict, text: str = SOURCE):
    problems = si.Problems()
    return si.resolve_anchor("a", {"file": "src/main.cpp", **spec}, targets(text), "main", MANIFEST, problems), problems


def trace(spec: dict, text: str = SOURCE):
    problems = si.Problems()
    return si.resolve_trace(spec, targets(text), "main", MANIFEST, problems), problems


def built(folder: Path):
    data, problems = si.build_project(folder, TRACKED, PINS, None)
    assert list(problems) == []
    return data


# ---------------------------------------------------------------------------------------------- fixtures

def test_a_place_is_found_by_its_text_not_by_a_line_number():
    found, problems = anchor({"find": "pinMode(LED_PIN, OUTPUT);"})
    assert not problems and (found["line"], found["end"]) == (11, 11)
    moved, problems = anchor({"find": "pinMode(LED_PIN, OUTPUT);"}, "// a new first line\n" + SOURCE)
    assert not problems and moved["line"] == 12, "a line added above moves the place with the code"


def test_changed_source_is_reported_and_nothing_is_guessed():
    found, problems = anchor({"find": "pinMode(LED_PIN, OUTPUT);"}, SOURCE.replace("pinMode(LED_PIN, OUTPUT);", "pinMode(LED_PIN, OUTPUT_OPEN_DRAIN);"))
    assert found is None and "text not found" in problems[0] and "update `find`" in problems[0]


def test_text_that_occurs_twice_is_ambiguous_until_an_occurrence_is_named():
    found, problems = anchor({"find": "digitalWrite(LED_PIN"})
    assert found is None and "occurs 2 times" in problems[0] and "lines 12, 16" in problems[0]
    second, problems = anchor({"find": "digitalWrite(LED_PIN", "occurrence": 2})
    assert not problems and second["line"] == 16
    missing, problems = anchor({"find": "digitalWrite(LED_PIN", "occurrence": 3})
    assert missing is None and "occurs 2 times" in problems[0]


def test_a_place_can_span_lines():
    block, problems = anchor({"find": 'Serial.print("[LED] ");', "through": 'Serial.println('})
    assert not problems and (block["line"], block["end"]) == (6, 7)
    counted, problems = anchor({"find": "void setup() {", "lines": 4})
    assert not problems and (counted["line"], counted["end"]) == (10, 13)
    lost, problems = anchor({"find": "void setup() {", "through": "never written"})
    assert lost is None and "`through` text not found" in problems[0]


def test_a_place_must_be_one_line_of_a_published_file():
    assert anchor({"find": "a\nb"})[1][0].endswith("`find` must be one line of source text.")
    problems = si.Problems()
    assert si.resolve_anchor("a", {"file": "src/other.cpp", "find": "x"}, targets(), "main", MANIFEST, problems) is None
    assert "not a published source file" in problems[0]
    problems = si.Problems()
    assert si.resolve_anchor("a", {"file": "src/main.cpp", "find": "x", "target": "camera"}, targets(), "main", MANIFEST, problems) is None
    assert "unknown firmware target" in problems[0]


def test_definition_and_uses_of_a_pin_constant_are_found():
    places = si.symbol_places(targets()["main"]["files"], "LED_PIN")
    assert [(place["line"], place["role"]) for place in places] == [(2, "definition"), (7, "use"), (11, "use"), (12, "use"), (16, "use")]


def test_a_name_inside_a_comment_or_a_longer_name_is_not_a_use():
    text = "constexpr uint8_t LED_PIN = 26;\n// LED_PIN is mentioned here only\nint LED_PIN_COUNT = 1; int MY_LED_PIN = 2;\n"
    assert [place["line"] for place in si.symbol_places(targets(text)["main"]["files"], "LED_PIN")] == [1]


def test_a_part_must_exist_in_the_manifest():
    problems = si.Problems()
    assert si.parse_part("led.Anode", MANIFEST, problems, "x") == {"component": "led", "pin": "Anode", "gpio": 26, "target": ""}
    assert si.parse_part("led", MANIFEST, problems, "x")["pin"] is None and not problems
    assert si.parse_part("lamp", MANIFEST, problems, "x") is None and "no component 'lamp'" in problems[-1]
    assert si.parse_part("led.Cathode", MANIFEST, problems, "x") is None and "it has: Anode" in problems[-1]


def test_a_scenario_keeps_a_snapshot_per_step():
    result, problems = trace({
        "anchors": {"write": {"file": "src/main.cpp", "find": "digitalWrite(LED_PIN, HIGH);", "parts": ["led.Anode"]},
                    "say": {"file": "src/main.cpp", "find": "report();"}},
        "variables": {"led": {"note": "level of the pin"}, "printed": {}},
        "scenarios": [{"id": "on", "parts": ["button"], "start_values": {"led": "LOW"},
                       "steps": [{"at": "write", "set": {"led": "HIGH"}, "signal": {"led.Anode": "HIGH"}, "say": "The pin goes high."},
                                 {"at": "say", "set": {"printed": "[LED] ON"}, "say": "The firmware reports it."}]}],
    })
    assert not problems
    first, second = result["scenarios"][0]["steps"]
    assert first["values"] == {"led": "HIGH"} and first["changed"] == ["led"] and first["signals"][0]["level"] == "HIGH"
    assert second["values"] == {"led": "HIGH", "printed": "[LED] ON"} and second["changed"] == ["printed"]
    assert first["parts"][0]["component"] == "led", "the place in the code names the part"
    assert second["parts"][0]["component"] == "button", "a step without a part of its own shows what the scenario is about"
    assert result["scenarios"][0]["data"] == "illustrative"


def test_a_scenario_cannot_use_a_value_nobody_described_or_a_place_that_is_gone():
    result, problems = trace({
        "anchors": {"write": {"file": "src/main.cpp", "find": "digitalWrite(LED_PIN, HIGH);"}},
        "scenarios": [{"id": "on", "steps": [{"at": "write", "set": {"led": "HIGH"}}, {"at": "gone"}]}],
    })
    text = " | ".join(problems)
    assert "value 'led' is not described under `variables`" in text and "`at: gone` is not a resolved anchor" in text


def test_a_question_needs_two_options_and_a_valid_answer():
    spec = {"anchors": {"write": {"file": "src/main.cpp", "find": "digitalWrite(LED_PIN, HIGH);"}},
            "scenarios": [{"id": "on", "steps": [{"at": "write", "ask": {"question": "?", "options": ["only one"], "answer": 0}}]}]}
    assert any("options" in problem or "answer" in problem for problem in trace(spec)[1])


def test_a_live_rule_must_match_the_example_it_was_written_for():
    good = {"live": [{"id": "led", "match": r"^\[LED\] (?<state>ON|OFF)$", "text": "{state}", "examples": ["[LED] ON", "[LED] OFF"]}]}
    result, problems = trace(good)
    assert not problems and result["live"][0]["match"] == r"^\[LED\] (?<state>ON|OFF)$", "the browser's syntax is published unchanged"
    assert "does not match its own pattern" in trace({"live": [{"id": "led", "match": r"^\[LED\] (ON|OFF)$", "examples": ["[LED] on"]}]})[1][0]
    assert "needs at least one `examples` line" in trace({"live": [{"id": "led", "match": "x"}]})[1][0]
    assert "does not compile" in trace({"live": [{"id": "led", "match": "(", "examples": ["x"]}]})[1][0]
    assert "is not a resolved anchor" in trace({"live": [{"id": "led", "match": "x", "examples": ["x"], "anchor": "gone"}]})[1][0]


def test_browser_group_names_are_read_by_python_and_lookbehinds_are_left_alone():
    assert si.js_pattern_to_python(r"(?<name>a)(?<=b)(?<!c)") == r"(?P<name>a)(?<=b)(?<!c)"


def test_only_tracked_source_files_without_a_secret_looking_name_are_published(tmp_path, monkeypatch):
    monkeypatch.setattr(si, "ROOT", tmp_path)
    source = tmp_path / "project" / "src"
    source.mkdir(parents=True)
    for name in ("main.cpp", "secrets.h", "wifi_credentials.h", "notes.local.h", "untracked.cpp", "readme.md"):
        (source / name).write_text("int value = 1;\r\n", encoding="utf-8")
    (source / "big.cpp").write_text("x" * (si.MAX_FILE_BYTES + 1), encoding="utf-8")
    tracked = {f"project/src/{name}" for name in ("main.cpp", "secrets.h", "wifi_credentials.h", "notes.local.h", "readme.md", "big.cpp")}
    files = si.read_sources(tmp_path / "project", ["src", "include"], tracked)
    assert [file["path"] for file in files] == ["src/main.cpp"] and files[0]["text"] == "int value = 1;\n"


def test_an_ignored_file_is_never_listed_and_a_new_file_is(tmp_path, monkeypatch):
    """A local secrets file that .gitignore keeps out must not be published; a new project must be indexable before its first commit."""
    repo = tmp_path / "repo"
    (repo / "project" / "src").mkdir(parents=True)
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, capture_output=True)
    (repo / ".gitignore").write_text("wifi.h\n", encoding="utf-8")
    (repo / "project" / "src" / "main.cpp").write_text("int a;\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True, capture_output=True)
    (repo / "project" / "src" / "new.cpp").write_text("int b;\n", encoding="utf-8")       # not added yet
    (repo / "project" / "src" / "wifi.h").write_text("#define PASS 1\n", encoding="utf-8")   # ignored
    monkeypatch.setattr(si, "ROOT", repo)
    tracked = si.tracked_files()
    assert {"project/src/main.cpp", "project/src/new.cpp"} <= tracked and "project/src/wifi.h" not in tracked
    assert [file["path"] for file in si.read_sources(repo / "project", ["src"], tracked)] == ["src/main.cpp", "src/new.cpp"]


# -------------------------------------------------------------------------------------------- repository

PROJECTS = si.discover()


@pytest.mark.parametrize("folder", PROJECTS, ids=lambda folder: folder.relative_to(ROOT).as_posix())
def test_every_project_is_indexed_without_a_problem(folder):
    data, problems = si.build_project(folder, TRACKED, PINS, None)
    assert list(problems) == []
    assert data["targets"] and all(target["files"] for target in data["targets"]), "every firmware target publishes source"
    for target in data["targets"]:
        for file in target["files"]:
            assert not si.PRIVATE_NAME.search(Path(file["path"]).name)
            assert TRACKED is None or file["repository"] in TRACKED
    for scenario in data["scenarios"]:
        assert scenario["data"] == "illustrative"


def test_the_coverage_table_is_current():
    rows = {}
    for folder in PROJECTS:
        data, problems = si.build_project(folder, TRACKED, PINS, None)
        assert not problems
        rows[data["project"]] = si.summary(data)
    assert si.COVERAGE.read_text(encoding="utf-8").replace("\r\n", "\n") == si.coverage_text(rows), "run: python tools/source_index.py"


def test_every_section_has_a_worked_example():
    with_scenarios = {si.area_title(folder.relative_to(ROOT).as_posix()) for folder in PROJECTS if built(folder)["scenarios"]}
    assert with_scenarios == {title for _, title in si.AREAS}


def test_a_stale_trace_file_fails_the_project(tmp_path, monkeypatch):
    """The same project, with one line of its source reworded: the tool must refuse it, not move the mark."""
    copy = tmp_path / "copy"
    shutil.copytree(FADE, copy, ignore=shutil.ignore_patterns(".pio", ".genius", "images", "docs"))
    monkeypatch.setattr(si, "ROOT", tmp_path)
    data, problems = si.build_project(copy, None, PINS, None)
    assert list(problems) == [] and data["scenarios"]
    trace_file = si._yaml(copy / si.TRACE_NAME)
    first = next(iter(trace_file["anchors"].values()))
    source = copy / first["file"]
    source.write_text(source.read_text(encoding="utf-8").replace(first["find"], first["find"].replace(" ", "  ", 1)), encoding="utf-8")
    data, problems = si.build_project(copy, None, PINS, None)
    assert any("text not found" in problem for problem in problems)


def test_the_academic_drone_edition_reads_the_source_and_the_trace_of_the_reference():
    original, edition = built(DRONE), built(DRONE_ACADEMIC)
    assert not (DRONE_ACADEMIC / si.TRACE_NAME).exists(), "one trace file for both: the edition must not carry a copy"
    assert [scenario["id"] for scenario in edition["scenarios"]] == [scenario["id"] for scenario in original["scenarios"]]
    assert [[file["sha256"] for file in target["files"]] for target in edition["targets"]] == [[file["sha256"] for file in target["files"]] for target in original["targets"]]
    assert edition["revision"]["sources"] == original["revision"]["sources"]


def test_the_lamp_walkthroughs_tell_what_the_firmware_does():
    data = built(HOME)
    source = (HOME / "src" / "main.cpp").read_text(encoding="utf-8")
    confirmed, cancelled, web = data["scenarios"]

    def readings(scenario):
        return [step["values"]["reading"] for step in scenario["steps"] if "reading" in step["changed"]]

    def constant(name):
        return int(re.search(rf"{name}\s*=\s*(\d+)", source).group(1))

    percent, samples = constant("TOUCH_PRESS_PERCENT"), constant("TOUCH_CONFIRM_SAMPLES")
    baseline = confirmed["steps"][0]["values"]["baseline"]
    press = confirmed["steps"][0]["values"]["pressLevel"]
    assert press == baseline * percent // 100, "the press level of the walkthrough follows TOUCH_PRESS_PERCENT"
    assert readings(confirmed) == [45, 44, 46] and all(value < press for value in readings(confirmed)) and len(readings(confirmed)) == samples
    assert readings(cancelled) == [45, 44, 80] and readings(cancelled)[-1] > cancelled["steps"][0]["values"]["releaseLevel"]
    assert confirmed["steps"][-1]["values"]["lamp"] == "ON" and cancelled["steps"][-1]["values"]["lamp"] == "OFF"
    assert all(not step["signals"] for step in cancelled["steps"]), "a cancelled touch writes no pin"

    # The relay level comes from this firmware, never from a picture of another module.
    level = re.search(r"RELAY_ON_LEVEL\s*=\s*(HIGH|LOW)", source).group(1)
    writes = [signal for scenario in (confirmed, web) for step in scenario["steps"] for signal in step["signals"]]
    assert writes and {signal["level"] for signal in writes} == {level} and {(signal["pin"], signal["gpio"]) for signal in writes} == {("IN2 (lamp)", 17)}
    pad = next(part for step in confirmed["steps"] for part in step["parts"] if part["component"] == "touch_pads" and part["pin"])
    assert (pad["pin"], pad["gpio"], PINS[pad["gpio"]], PINS[17]) == ("Pad 2 (lamp)", 4, 10, 39)

    lines = source.split("\n")
    place = {step["at"]: data["anchors"][step["at"]] for scenario in data["scenarios"] for step in scenario["steps"]}
    assert "touchRead(" in lines[place["read-pad"]["line"] - 1] and "digitalWrite(" in lines[place["relay-write"]["line"] - 1]
    assert "Source::Touch" in lines[place["touch-confirmed"]["line"] - 1] and "Source::Web" in lines[place["web-set"]["line"] - 1]
    assert confirmed["steps"][-3]["at"] == web["steps"][3]["at"] == "relay-write", "touch and web meet at the same write"

    relay = next(rule for rule in data["live"] if rule["id"] == "relay")
    assert "[RELAY] Lamp ON (touch)" in relay["examples"] and "does not prove" in relay["evidence"]
    assert relay["part"]["pins"]["Lamp"]["gpio"] == 17


def test_the_pwm_walkthrough_uses_the_curve_of_the_firmware():
    data = built(FADE)
    steps = data["scenarios"][0]["steps"]
    pairs = {step["values"]["fadeLevel"]: step["values"]["currentDuty"] for step in steps if "currentDuty" in step["changed"]}
    assert pairs == {64: round(255 * (64 / 255) ** 2), 128: round(255 * (128 / 255) ** 2), 255: 255} == {64: 16, 128: 64, 255: 255}
    source = (FADE / "src" / "main.cpp").read_text(encoding="utf-8")
    assert "normalised * normalised" in source, "the walkthrough squares the level because the firmware does"


def test_the_line_follower_walkthrough_computes_what_the_header_computes():
    data = built(LINE)
    step = next(step for step in data["scenarios"][0]["steps"] if step["at"] == "motors")["values"]
    readings = [int(value) for value in step["normalised"].split(", ")]
    weighted = sum(value * index * 1000 for index, value in enumerate(readings) if value > 1000 // 20)
    total = sum(value for value in readings if value > 1000 // 20)
    assert (weighted, total, weighted // total - 2000) == (step["weighted"], step["sum"], step["position"]) == (2_820_000, 1320, 136)
    correction = 0.08 * 136 + 0.60 * (136 - 120)
    assert abs(correction - step["correction"]) < 1e-9 and (int(130 + correction), int(130 - correction)) == (step["left"], step["right"]) == (150, 109)
    lost = data["scenarios"][1]["steps"][-1]["values"]
    assert (lost["state"], lost["left"], lost["right"]) == ("FAULT", 0, 0)


def test_the_drone_walkthroughs_are_offline_and_end_at_the_stop_pulse():
    data = built(DRONE)
    refused, mixer, stale = data["scenarios"]
    assert refused["steps"][-1]["at"] == stale["steps"][-1]["at"] == "stop-pulse"
    assert {signal["level"] for signal in refused["steps"][-1]["signals"]} == {"1000 us"}
    values = mixer["steps"][-1]["values"]
    assert (values["base"], values["M1"], values["M2"], values["M3"], values["M4"]) == (1060 + 500 * (2000 - 1060) // 1000, 1570, 1490, 1490, 1570)
    assert values["M1"] + values["M2"] + values["M3"] + values["M4"] == 4 * values["base"], "a roll correction does not change the total"
    text = json.dumps(data["scenarios"])
    assert "not a state this firmware can reach" in text and "restrained rig" in text
    assert all(rule["id"] in {"safe", "fault", "network", "storage"} for rule in data["live"]), "live rules read existing output only"
    flags = (DRONE / "firmware" / "include" / "config" / "feature_flags.h").read_text(encoding="utf-8")
    assert re.search(r"NANOKIT_ESC_ANALOG_PWM_CONFIRMED\s+0\b", flags), "the walkthrough says the outputs are locked; the firmware must agree"


def test_jtag_pins_in_use_are_named_per_project():
    assert built(HOME)["hardware_debug"]["conflicts"] == {}
    conflicts = " ".join(text for texts in built(LINE)["hardware_debug"]["conflicts"].values() for text in texts)
    assert "GPIO13" in conflicts and "GPIO14" in conflicts
    assert set(built(HOME)["hardware_debug"]["jtag_pins"]) == {"GPIO12", "GPIO13", "GPIO14", "GPIO15"}


def test_live_rules_compile_in_a_browser_engine_and_match_their_examples():
    """The page reads the patterns with JavaScript. Node runs the same engine as Chrome."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    rules = [{"project": folder.name, **{key: rule[key] for key in ("id", "match", "examples")}} for folder in PROJECTS for rule in built(folder)["live"]]
    assert rules
    script = ("const rules = JSON.parse(require('fs').readFileSync(0, 'utf8')); const bad = [];"
              "for (const rule of rules) { let e; try { e = new RegExp(rule.match); } catch (error) { bad.push([rule.project, rule.id, String(error)]); continue; }"
              " for (const example of rule.examples) if (!e.test(example)) bad.push([rule.project, rule.id, example]); }"
              "console.log(JSON.stringify(bad));")
    result = subprocess.run([node, "-e", script], input=json.dumps(rules), capture_output=True, text=True, check=True)
    assert json.loads(result.stdout) == []
