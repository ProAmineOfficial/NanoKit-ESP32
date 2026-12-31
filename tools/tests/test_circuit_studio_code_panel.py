# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Rules of the Code panel of Circuit Studio that can be read from its files without a browser.

The panel explains firmware; it must never be able to operate a board. These tests read the page's scripts and
fail when the debug module gains a way to reach a port or a device, when a debugger control appears that no
backend supports, or when the two kinds of stepping (wires and events) are mixed up.
How the panel behaves is checked in a real browser by the repository skill's code_debug_test.py.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STUDIO = ROOT / "docs" / "circuit-studio"


def read(name: str) -> str:
    return (STUDIO / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def code_only(text: str) -> str:
    """The script without its comments, so that a sentence about a port is not taken for a use of one."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(re.sub(r"(^|\s)//.*$", "", line) for line in text.split("\n"))


def test_the_debug_module_cannot_reach_a_port_or_a_board():
    code = code_only(read("code-debug.js"))
    for forbidden in ("navigator.serial.", "requestPort", "getPorts", ".writable", "getWriter", "setSignals", "WebSocket", "XMLHttpRequest",
                      "sendBeacon", "EventSource", "navigator.usb", "navigator.bluetooth", "nanokitBoardTools", "import("):
        assert not re.search(r"(?<![A-Za-z0-9_])" + re.escape(forbidden), code), f"code-debug.js must not use {forbidden}"
    assert '"serial" in navigator' in code, "it may only ask whether the browser has Web Serial, to explain what is missing"
    # It reads two kinds of file, both through the release of the page (release.js): the index of the published
    # source and the source of one project. It has no request of its own.
    assert not re.search(r"(?<![A-Za-z0-9_.])fetch\(", code), "code-debug.js asks for its files through nanokitRelease.getJSON"
    requests = re.findall(r"getJSON\(([^,)]+)", code)
    assert requests and all(argument.strip().startswith(('"code/', "`code/")) for argument in requests), requests


def test_the_debug_module_only_listens_to_the_monitor():
    code = code_only(read("code-debug.js"))
    heard = set(re.findall(r'addEventListener\("(cs:[a-z-]+)"', code))
    # cs:design comes from the project editor: a design was edited, so what the panel says about it may have changed.
    assert heard == {"cs:debug-toggle", "cs:project", "cs:design", "cs:select", "cs:detail", "cs:serial-line", "cs:serial-state", "cs:uploaded"}
    sent = set(re.findall(r'new CustomEvent\("(cs:[a-z-]+)"', code))
    assert sent == {"cs:debug-state"}, "the module reports its own state and asks the board tools for nothing"


def test_the_debug_tool_of_the_dock_only_opens_the_panel():
    tools = read("board-tools.js")
    line = next(line for line in tools.split("\n") if 'tool("debug"' in line)
    assert line.strip() == 'tool("debug", "Debug", () => tell("cs:debug-toggle", {})),'
    listener = tools[tools.index('addEventListener("cs:debug-state"'):]
    listener = listener[:listener.index("});") + 3]
    assert not re.search(r"connect\(|openMonitor\(|upload\(|restartBoard\(|sendLine\(|\.open\(", listener)


def test_the_monitor_stays_the_only_reader_and_tells_the_trace():
    tools = code_only(read("board-tools.js"))
    assert tools.count(".getReader()") == 1, "one reader of the port: Live Trace receives its lines"
    for state in ("open", "closed", "lost", "restart"):
        assert f'state: "{state}"' in tools
    assert '"upload" : "closed"' in tools and 'tell("cs:uploaded"' in tools and 'tell("cs:serial-line"' in tools


def test_no_debugger_control_is_offered_without_a_backend():
    code = read("code-debug.js")
    labels = re.findall(r'text:\s*(?:state\.\w+\s*\?\s*)?"([^"]+)"', code)
    offered = [label for label in labels if re.fullmatch(r"(Step over|Step into|Step out|Continue|Run|Add breakpoint|Breakpoint|Halt|Watch|Add watch)", label, re.I)]
    assert offered == []
    assert "Circuit Studio does not offer these controls" in code and "hardware-debugging.md" in code


def test_guided_debug_uses_its_own_control_names():
    code = read("code-debug.js")
    for label in ("Previous event", "Next event", "Play", "Pause", "Restart", "Stop at this event", "Pause view", "Return to live"):
        assert f'"{label}' in code or f"`{label}" in code, label
    page = read("index.html")
    assert ">Next wire<" in page and "Next event" not in page, "Next wire belongs to the wiring order, Next event to the program"
    assert "Next wire" not in code


def test_every_value_on_screen_carries_its_evidence_label():
    code = read("code-debug.js")
    for sentence in ("Illustrative values on the real source", "nothing was measured", "Firmware report.", "clock of this computer",
                     "not verified against the board", "inferred from the words of the report", "Read-only."):
        assert sentence in code, sentence


def test_the_page_loads_the_panel_after_the_studio_and_keeps_the_circuit_first():
    page = read("index.html")
    assert page.index('src="studio.js"') < page.index('src="code-debug.js"') < page.index('src="board-tools.js"')
    assert 'id="cd-root"' in page and 'id="cd-grip"' in page and 'id="cs-code"' in page
    section = page[page.index('id="cd-root"') - 80:page.index('id="cd-root"') + 120]
    assert "hidden" in section, "the Code panel is closed until it is asked for: the circuit view is the default"
    assert '<link rel="stylesheet" href="code-debug.css">' in page


def test_the_generated_source_index_is_not_committed():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "docs/circuit-studio/code/" in ignored
    workflow = (ROOT / ".github" / "workflows" / "deploy-documentation.yml").read_text(encoding="utf-8")
    assert 'tools/source_index.py --out _site/circuit-studio/code --commit "$GITHUB_SHA"' in workflow
    assert 'tools/firmware_bundle.py index _site/firmware --commit "$GITHUB_SHA"' in workflow, "source and firmware are published for the same commit"
    checks = (ROOT / ".github" / "workflows" / "repository-index.yml").read_text(encoding="utf-8")
    assert "python tools/source_index.py --check" in checks
    assert "python tools/source_index.py" in (ROOT / ".githooks" / "pre-commit").read_text(encoding="utf-8")
