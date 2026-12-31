# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The six controls of a guided lesson above the dock (debug-dock.js) and the lessons they replay."""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
STUDIO = ROOT / "docs" / "circuit-studio"
DOCK = (STUDIO / "debug-dock.js").read_text(encoding="utf-8")
PANEL = (STUDIO / "code-debug.js").read_text(encoding="utf-8")


def code_only(text: str) -> str:
    return re.sub(r"^\s*//.*$", "", text, flags=re.MULTILINE)


def test_the_six_controls_come_in_the_fixed_order():
    keys = re.findall(r'\{ key: "(\w+)", label: "(\w+)"', DOCK)
    assert keys == [("restart", "Restart"), ("previous", "Previous"), ("play", "Play"), ("pause", "Pause"), ("next", "Next"), ("stop", "Stop")]
    assert 'ui.strip.dir = "ltr"' in DOCK, "the order is the same in a right-to-left page"


def test_the_strip_keeps_no_playback_state_and_no_timer():
    code = code_only(DOCK)
    for forbidden in ("setInterval", "setTimeout", "navigator.serial", "navigator.usb", "requestPort", "setSignals", "getWriter", "fetch(", "XMLHttpRequest", "WebSocket",
                      "nanokitBoardTools", "esptool", "localStorage", "import("):
        assert forbidden not in code, f"debug-dock.js must not use {forbidden}"
    assert "api.control(key)" in code, "every press goes to the lesson of the Code panel"
    assert set(re.findall(r'new CustomEvent\("(cs:[a-z-]+)"', code)) == {"cs:debug-toggle"}, "the only thing it asks for is to close Debug"
    assert set(re.findall(r'addEventListener\("(cs:[a-z-]+)"', code)) == {"cs:debug-state"}


def test_the_six_are_for_guided_debug_only():
    assert 'detail.open && detail.tab === "guided"' in DOCK
    assert "no guided lesson yet" in DOCK and "Your own design has no guided lesson" in DOCK, "a project without a lesson gets an explanation, not controls"


def test_the_panel_owns_the_one_timer_and_the_six_actions():
    code = code_only(PANEL)
    assert code.count("window.setInterval(") == 1, "one timer for a lesson"
    control = code[code.index("function control(action)"):code.index("function showStep(index)")]
    for action in ("restart", "previous", "play", "pause", "next", "stop"):
        assert f'action === "{action}"' in control
    assert "showStep(-1)" in control, "Stop returns to Ready and clears what the lesson lit"
    assert 'state.step = -1; startPlaying()' in control, "Restart goes back to the first event and plays"
    assert "Stop at this event when playing" in PANEL, "that option stays in the lesson panel"
    assert "control, guided: guidedState" in PANEL


def test_the_page_loads_the_strip_after_the_panel():
    page = (STUDIO / "index.html").read_text(encoding="utf-8")
    assert page.index('src="code-debug.js"') < page.index('src="debug-dock.js"') and 'href="debug-dock.css"' in page


def test_reduced_motion_and_phones_are_styled():
    css = (STUDIO / "debug-dock.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion: reduce" in css and "max-width: 820px" in css
    assert re.search(r"\.dd-button \{[^}]*width: 46px; height: 46px", css), "a press target of at least 44 px"
    studio = (STUDIO / "studio.css").read_text(encoding="utf-8")
    assert "--cs-dock" in studio and "max-height: var(--cs-stage-max)" in studio, "the canvas ends above the dock and its strip"


def test_every_example_has_a_guided_lesson_with_honest_wording():
    folder = ROOT / "examples_on_platformio_and_circuit_studio"
    projects = sorted(path.parent for path in folder.glob("*/nanokit.yaml"))
    assert len(projects) >= 13
    for project in projects:
        trace_file = project / "nanokit.trace.yaml"
        assert trace_file.is_file(), f"{project.name} has no guided lesson"
        trace = yaml.safe_load(trace_file.read_text(encoding="utf-8"))
        assert trace["scenarios"], project.name
        for scenario in trace["scenarios"]:
            assert len(scenario["steps"]) >= 4 and scenario["summary"] and scenario["start"] and scenario["outcome"], project.name
            assert all(step["at"] in trace["anchors"] for step in scenario["steps"]), project.name
        for anchor in trace["anchors"].values():
            assert "find" in anchor and "line" not in anchor, f"{project.name}: places are named by their text, never by a line number"
        for rule in trace.get("live") or []:
            assert rule["evidence"] and rule["examples"], f"{project.name}: a live rule says what a report proves"


def test_an_academic_edition_reuses_the_lesson_of_its_original():
    edition = ROOT / "graduation_projects_for_universities_and_institutes" / "nanokit_drone_4x"
    assert not (edition / "nanokit.trace.yaml").exists(), "the edition has no copy of the lesson"
    coverage = (STUDIO / "coverage.md").read_text(encoding="utf-8")
    row = next(line for line in coverage.splitlines() if "NanoKit Drone 4X - Academic Edition" in line)
    assert "3 (18 steps)" in row
