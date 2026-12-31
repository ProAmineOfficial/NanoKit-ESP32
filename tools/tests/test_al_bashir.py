# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Al-Bashir, the store assistant robot: the parts of the project must keep agreeing with each other.

The firmware, Web Control, the local gateway and the reviewed sentences are written in four places. These tests
fail when one of them drifts: a state without a label, a phrase without words, a reviewed sentence that changed in
one copy, a cue or an owner action that one side does not know, a key or a cloud address in the wrong place.
The gateway's own tests and the firmware's logic tests are run from here too, so the repository checks cover them.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "open_source_projects_on_platformio_and_circuit_studio" / "nanokit_al_bashir_store_assistant"
EDITION = ROOT / "graduation_projects_for_universities_and_institutes" / "nanokit_al_bashir_store_assistant"
FIRMWARE = PROJECT / "firmware"
LANGS = ["ar-DZ", "ar", "fr", "en"]

APP = (FIRMWARE / "web_control" / "app.js").read_text(encoding="utf-8")
MAIN = (FIRMWARE / "src" / "main.cpp").read_text(encoding="utf-8")
LOGIC = (FIRMWARE / "include" / "robot_logic.h").read_text(encoding="utf-8")
MOTION = (FIRMWARE / "include" / "motion_classifier.h").read_text(encoding="utf-8")
PROFILE = json.loads((PROJECT / "resources" / "reviewed" / "creator_profile.json").read_text(encoding="utf-8"))
REVIEWED = json.loads((PROJECT / "resources" / "reviewed" / "robot_phrases.json").read_text(encoding="utf-8"))
PENDING = json.loads((PROJECT / "resources" / "pending_review" / "phrases.json").read_text(encoding="utf-8"))


def names_of(source: str, function: str) -> list[str]:
    """The strings a `...Name()` function of the firmware can return."""
    body = source[source.index(f"*{function}("):]
    body = body[:body.index("\n}")]
    names = list(dict.fromkeys(re.findall(r'"([a-z-]+)"', body)))
    assert len(names) >= 5, f"{function}: the names of the firmware could not be read"
    return names


def js_object(name: str) -> str:
    start = APP.index(f"const {name}=")
    return APP[start:APP.index("};", start)]


# ------------------------------------------------------------------------------------------- the other test suites
def test_the_gateway_tests_pass():
    run = subprocess.run([sys.executable, "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"], cwd=PROJECT / "gateway", capture_output=True, text=True, timeout=300)
    assert run.returncode == 0, run.stdout[-3000:] + run.stderr[-1000:]


def test_the_firmware_logic_tests_pass_on_this_computer(tmp_path):
    compiler = shutil.which("g++")
    if compiler is None:
        pytest.skip("no g++ on this computer: the logic tests of the firmware were not run")
    binary = tmp_path / "al_bashir_logic"
    build = subprocess.run([compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-I", str(FIRMWARE / "include"), str(FIRMWARE / "test" / "test_logic.cpp"), "-o", str(binary)], capture_output=True, text=True, timeout=300)
    assert build.returncode == 0, build.stderr[-3000:]
    run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=120)
    assert run.returncode == 0 and re.search(r"\d+ checks, 0 failed", run.stdout), run.stdout[-2000:]


# ------------------------------------------------------------------------------------------------ reviewed words
def test_web_control_says_the_reviewed_sentences_word_for_word():
    for lang in LANGS:
        entries = PROFILE["entries"][lang]
        assert [e["topic"] for e in entries] == PROFILE["topics"]
        for entry in entries:
            for sentence in (entry["question"], entry["answer"]):
                assert sentence in APP, f"{lang} {entry['topic']}: Web Control and creator_profile.json differ"
    for key in ("stable", "head-turns", "rotation", "tilt-mild", "brief-bump"):
        for lang in LANGS:
            assert REVIEWED["base"][key][lang] in APP, (key, lang)
    for lang in LANGS:
        assert REVIEWED["owner_notice"]["lasting-vibration"][lang] in APP
        assert REVIEWED["store"]["no-match"][lang] in APP
        assert PENDING["robot"]["offline"][lang] in APP        # the one sentence of the live page that is not reviewed yet


def test_the_creator_profile_is_fixed():
    assert PROFILE["locked"] is True
    assert PROFILE["names"] == {"spoken": "Pro Amine", "displayed": "Pro_Amine", "credit_en": "Amine Saoud ibn al-Bashir", "company": "Pro_Amine LLC"}
    english = {e["topic"]: e["answer"] for e in PROFILE["entries"]["en"]}
    assert "Pro Amine" in english["who-invented-you"] and "Amine Saoud ibn al-Bashir" in english["who-is-pro-amine"]


def test_every_phrase_of_the_firmware_has_words_in_four_languages():
    spoken = {**PENDING["robot"], **{k: v for k, v in REVIEWED["base"].items()}}
    for phrase in names_of(LOGIC, "phraseName"):
        if phrase == "none":
            continue
        assert phrase in spoken, f"the firmware can say '{phrase}' but resources/ has no sentence for it"
        assert all(spoken[phrase].get(lang) for lang in LANGS), phrase


def test_the_phrases_given_by_the_owner_are_the_ones_in_use():
    assert REVIEWED["base"]["tilt-mild"]["ar-DZ"] == "أوه، راني مايل شوية! رجّعني مستقيم من فضلك."
    assert REVIEWED["base"]["rotation"]["ar-DZ"] == "بالشوية عليّا، راني ندوخ!"
    assert REVIEWED["base"]["recovered"]["ar-DZ"] == "هاك أحسن، رجعت واقف مليح."
    assert REVIEWED["owner_notice"]["lasting-vibration"]["ar"] == "رصدت اهتزازاً مستمراً في قاعدة الروبوت. السبب غير معروف. يرجى التحقق."


def test_what_the_robot_says_in_public_names_no_cause_no_person_and_no_emergency():
    public = json.dumps([REVIEWED["base"], REVIEWED["store"], REVIEWED["store_templates"], PENDING["robot"], PENDING["store"]], ensure_ascii=False).lower()
    for word in ("earthquake", "زلزال", "séisme", "evacuat", "إخلاء", "évacu", "thief", "theft", "سارق", "سرقة", "voleur", "police", "شرطة", "fire", "حريق", "incendie", "angry", "غاضب"):
        assert word not in public, word
    assert PENDING["review"] == "pending"                       # what the owner has not read yet is kept apart and says so


# ------------------------------------------------------------------------------ the page, the board and the gateway
def test_every_state_the_board_reports_has_a_label_on_the_page():
    for name, source, function in (("STATES", LOGIC, "stateName"), ("FACES", LOGIC, "expressionName"), ("MOTIONS", MOTION, "motionName")):
        table = js_object(name)
        for value in names_of(source, function):
            assert re.search(rf"[{{,]'?{re.escape(value)}'?:", table), f"{value} is reported by the firmware and missing in {name} of app.js"


def test_the_gateway_and_the_firmware_know_the_same_cues():
    sys.path.insert(0, str(PROJECT / "gateway"))
    from al_bashir_gateway.robot_link import CUES
    handler = MAIN[MAIN.index("void handleCue()"):MAIN.index("void startNetwork()")]
    assert set(re.findall(r'cue [!=]= "([a-z]+)"', handler)) == set(CUES)
    assert "angle" not in handler and "toFloat" not in handler and "toInt" not in handler      # a cue carries a name and nothing else


def test_every_owner_action_of_the_page_is_one_the_firmware_knows():
    handler = MAIN[MAIN.index("void handleOwner()"):MAIN.index("void handleCue()")]
    known = set(re.findall(r'action == "([a-z-]+)"', handler))
    offered = set(re.findall(r"\['([a-z-]+)','", js_object("ACTIONS").replace("};", "")))
    assert offered and offered <= known, offered - known
    assert "warm-threshold" in known and "logout" in known


def test_the_page_never_builds_markup_from_text():
    live = APP[APP.index("Part 2: the live sections"):]
    assert "innerHTML" not in APP and "insertAdjacentHTML" not in APP and "document.write" not in APP and "eval(" not in APP
    assert "localStorage" not in live and "sessionStorage" not in live and "document.cookie" not in live   # the owner's code stays in memory


# ---------------------------------------------------------------------------------------------- keys and addresses
def test_no_key_and_no_cloud_address_outside_the_gateway():
    for path in list(FIRMWARE.rglob("*")) + list((PROJECT / "resources").rglob("*")):
        if path.is_file() and path.suffix.lower() in {".cpp", ".h", ".ini", ".js", ".html", ".css", ".json", ".csv"}:
            text = path.read_text(encoding="utf-8", errors="replace")
            for forbidden in ("api.openai.com", "OPENAI_API_KEY", "Bearer ", "models.github.ai", "models.inference.ai.azure.com"):
                assert forbidden not in text, f"{path.relative_to(ROOT)} holds {forbidden!r}"
    for path in (PROJECT / "gateway").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "models.github.ai" not in text and "models.inference.ai.azure.com" not in text, path.name   # the retired GitHub Models API is not used
        assert not re.search(r"sk-[A-Za-z0-9]{20,}", text), path.name


def test_the_example_settings_file_reaches_every_clone():
    """`.env.example` is a file with empty values that the documents and the gateway tests point at. A rule that
    keeps real settings out of Git (`.env.*`) must not keep this one out as well: it would exist on the computer
    it was written on and be missing in every clone."""
    example = PROJECT / "gateway" / ".env.example"
    assert example.is_file()
    if not (ROOT / ".git").exists() or not shutil.which("git"):
        pytest.skip("not a Git checkout: whether the file is ignored cannot be asked")
    ignored = subprocess.run(["git", "check-ignore", "-q", str(example.relative_to(ROOT))], cwd=ROOT)
    assert ignored.returncode == 1, "gateway/.env.example is ignored by a .gitignore rule and would be missing in every clone"
    real = subprocess.run(["git", "check-ignore", "-q", str((PROJECT / "gateway" / ".env").relative_to(ROOT))], cwd=ROOT)
    assert real.returncode == 0, "a real gateway/.env must stay ignored"


def test_motion_and_sound_are_off_until_the_owner_switches_them_on():
    ini = (FIRMWARE / "platformio.ini").read_text(encoding="utf-8")
    assert "-D AL_BASHIR_BENCH_MOTION=0" in ini and "-D AL_BASHIR_BENCH_AUDIO=0" in ini
    assert "platform = espressif32 @ 8.0.0" in ini and "data_dir = web_control" in ini
    assert "LittleFS.begin(false)" in MAIN and "LittleFS.begin(true)" not in MAIN


def test_nothing_in_the_manifest_is_called_confirmed_before_a_bench_test():
    manifest = yaml.safe_load((PROJECT / "nanokit.yaml").read_text(encoding="utf-8"))
    assert manifest["status"] == "bench-development"
    statuses = {item["id"]: item["status"] for item in manifest["buses"] + manifest["components"]}
    assert set(statuses.values()) == {"proposed"}, statuses


def test_the_motion_sensor_is_on_the_base_and_the_bus_pins_are_the_boards_own():
    manifest = yaml.safe_load((PROJECT / "nanokit.yaml").read_text(encoding="utf-8"))
    bus = next(b for b in manifest["buses"] if b["id"] == "i2c0")
    assert {p["role"]: p["gpio"] for p in bus["pins"]} == {"SDA": 21, "SCL": 22}
    imu = next(c for c in manifest["components"] if c["id"] == "imu")
    assert "base" in imu["name"].lower() and "never to the head" in imu["note"]


# ------------------------------------------------------------------------------------------- the academic edition
def test_the_academic_edition_describes_the_hardware_of_the_open_source_project():
    sys.path.insert(0, str(ROOT / "tools" / "genius"))
    import manifest_reference as mr
    edition = yaml.safe_load((EDITION / "nanokit.yaml").read_text(encoding="utf-8"))
    original = yaml.safe_load((PROJECT / "nanokit.yaml").read_text(encoding="utf-8"))
    assert (EDITION / edition["hardware_from"]).resolve() == PROJECT.resolve()
    assert not any(edition.get(key) for key in mr.SHARED_KEYS)
    merged, _, errors = mr.resolve(EDITION, edition)
    assert errors == [] and merged["components"] == original["components"] and merged["buses"] == original["buses"]
    assert edition["category"] == "graduation" and edition["status"] == "bench-development"
    assert mr.sources_folder(EDITION, edition["firmware"][0]) == FIRMWARE.resolve()


def test_the_academic_edition_holds_no_copy_of_the_firmware_the_page_or_the_gateway():
    copies = [path.relative_to(EDITION).as_posix() for path in EDITION.rglob("*")
              if path.is_file() and path.suffix in {".cpp", ".h", ".hpp", ".c", ".ino", ".py", ".js", ".css", ".html"} and ".pio" not in path.parts and path.relative_to(EDITION).parts[0] != "test"]
    assert copies == [], "the edition builds the reference firmware; a copied file would drift"
    assert [p.name for p in (EDITION / "test").iterdir()] == ["experiment_traces.cpp"]


def test_the_build_entry_of_the_edition_repeats_the_environment_of_the_original():
    import configparser
    original, entry = configparser.ConfigParser(), configparser.ConfigParser()
    original.read(FIRMWARE / "platformio.ini", encoding="utf-8")
    entry.read(EDITION / "firmware" / "platformio.ini", encoding="utf-8")
    assert dict(entry["env:nanokit_esp32"]) == dict(original["env:nanokit_esp32"])
    folder = EDITION / "firmware"
    for key, part in (("src_dir", "src"), ("include_dir", "include"), ("lib_dir", "lib"), ("test_dir", "test"), ("data_dir", "web_control")):
        assert (folder / entry["platformio"][key]).resolve() == (FIRMWARE / part).resolve(), key


def test_the_experiment_with_synthetic_traces_runs_and_says_what_it_is(tmp_path):
    source = (EDITION / "test" / "experiment_traces.cpp").read_text(encoding="utf-8")
    assert "None is a measurement" in source and "SYNTHETIC" in source
    compiler = shutil.which("g++")
    if compiler is None:
        pytest.skip("no g++ on this computer: the experiment was not run")
    binary = tmp_path / "experiment_traces"
    build = subprocess.run([compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-I", str(FIRMWARE / "include"), str(EDITION / "test" / "experiment_traces.cpp"), "-o", str(binary)], capture_output=True, text=True, timeout=300)
    assert build.returncode == 0, build.stderr[-3000:]
    run = subprocess.run([str(binary)], capture_output=True, text=True, timeout=120)
    assert run.returncode == 0 and "Nothing below is a measurement" in run.stdout and re.search(r"(\d+) synthetic traces, \1 decided as expected", run.stdout), run.stdout[-1500:]


def test_the_experiments_of_the_edition_have_no_result():
    sheet = yaml.safe_load((EDITION / "academic" / "project.yaml").read_text(encoding="utf-8"))
    assert len(sheet["experiments"]) == 11 and all(len(row) == 5 for row in sheet["experiments"])
    results = (EDITION / "docs" / "Results_Sheet.md").read_text(encoding="utf-8")
    for row in sheet["experiments"]:
        assert f"## {row[0]} - {row[1]}" in results
    filled = [line for line in results.splitlines() if re.match(r"^\| [1-5] \|", line) and line.replace("|", "").strip() not in "12345"]
    assert filled == [], "the results sheet is delivered empty"
    guide = (EDITION / "docs" / "Implementation_Guide.md").read_text(encoding="utf-8")
    assert guide.count("to be measured") >= 11
