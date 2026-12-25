# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Consistency of the public section titles, the engineering standards and the instructions for AI agents.

One standard is written in PROJECT_SPECIFICATION.md; AGENTS.md, CLAUDE.md, the area standards and the repository
skill summarise it. These tests fail when one of them falls behind.
"""
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TITLES = ("Examples on PlatformIO & Circuit Studio", "Applications on PlatformIO & Circuit Studio",
          "Open Source Projects on PlatformIO & Circuit Studio", "Graduation Projects for Universities and Institutes")
AGENT_SKILL = ROOT / ".agents" / "skills" / "nanokit-project-authoring" / "SKILL.md"
CLAUDE_SKILL = ROOT / ".claude" / "skills" / "nanokit-project-authoring" / "SKILL.md"
INSTRUCTIONS = (ROOT / "AGENTS.md", ROOT / "CLAUDE.md", AGENT_SKILL)
QUALIFICATION_FOLDERS = ("bachelor", "master", "phd", "doctoral", "engineering", "capstone", "university_thesis", "institute")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def tracked_text_files() -> list[Path]:
    try:
        names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        names = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    wanted = {".md", ".html", ".js", ".py", ".yml", ".yaml", ".css", ".ini", ".json", ".h", ".cpp"}
    return [ROOT / name for name in names if Path(name).suffix in wanted and "vendor" not in Path(name).parts and (ROOT / name).is_file()]


def test_the_two_copies_of_the_skill_are_identical():
    assert read(AGENT_SKILL) == read(CLAUDE_SKILL), "edit .agents/skills and .claude/skills together"


@pytest.mark.parametrize("path", ["README.md", "PROJECT_SPECIFICATION.md", "AGENTS.md", "docs/index.html", "docs/circuit-studio/studio.js",
                                  "tools/update_repository_index.py", ".agents/skills/nanokit-project-authoring/SKILL.md"])
def test_public_titles_are_used(path):
    text = read(ROOT / path).replace("&amp;", "&")
    assert [title for title in TITLES if title not in text] == []


def test_area_catalogs_carry_their_title():
    for folder, title in zip(("examples_on_platformio", "applications_on_platformio", "open_source_projects", "graduation_projects"), TITLES):
        assert read(ROOT / folder / "README.md").splitlines()[0] == f"# {title}"


def test_platformio_is_never_misspelled():
    wrong = re.compile(r"Platform\s+iOS|Platform\s+IO\b|Platformio\b(?!\.)", re.I)
    hits = [p.relative_to(ROOT).as_posix() for p in tracked_text_files()
            if p.name != Path(__file__).name and re.search(r"Platform\s+iOS|Platform\s+IO\b", read(p))]
    assert hits == [] and wrong is not None


def test_graduation_projects_are_one_catalog():
    folders = [p.name.lower() for p in (ROOT / "graduation_projects").iterdir() if p.is_dir()]
    assert [name for name in folders if any(name.startswith(level) for level in QUALIFICATION_FOLDERS)] == []
    assert len([name for name in folders if re.match(r"\d\d_", name)]) >= 10


@pytest.mark.parametrize("path", INSTRUCTIONS, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_instructions_name_the_current_standard(path):
    text = read(path)
    for needed in ("PROJECT_SPECIFICATION.md", "web_control", "style.css", "service-worker.js", "tools/web_control.py",
                   "tools/academic_package.py", "Web Control App"):
        assert needed in text, f"{needed} is missing"
    assert "styles.css" not in text, "the style sheet of an interface is style.css"
    assert re.search(r"push or merge into `main`", text), "the rule about pushing and merging must stay"


def test_specification_has_the_two_numbered_rules():
    text = read(ROOT / "PROJECT_SPECIFICATION.md")
    assert "## 11. PLATFORMIO EMBEDDED WEB CONTROL AND WEB CONTROL APP (PWA)" in text
    assert "## 12. PLATFORMIO AND CIRCUIT STUDIO NAMING AND SKILL SYNCHRONIZATION" in text
    section = text.split("## 11. ", 1)[1].split("## 12. ", 1)[0]
    for needed in ("index.html", "style.css", "app.js", "manifest.json", "service-worker.js", "icon-192.png", "icon-512.png",
                   "data_dir = web_control", "board_build.filesystem = littlefs", "pio run -t buildfs", "pio run -t uploadfs"):
        assert needed in section, needed


@pytest.mark.parametrize("path", ["examples_on_platformio/PROJECT_STANDARD.md", "applications_on_platformio/PROJECT_STANDARD.md",
                                  "open_source_projects/PROJECT_STANDARD.md", "graduation_projects/PROJECT_STANDARD.md",
                                  "docs/software/platformio-example-standard.md"])
def test_area_standards_point_to_the_web_control_rule(path):
    text = read(ROOT / path)
    assert "#11-platformio-embedded-web-control-and-web-control-app-pwa" in text and "styles.css" not in text


def test_graduation_standard_describes_the_academic_package():
    text = read(ROOT / "graduation_projects" / "PROJECT_STANDARD.md")
    assert "## Academic Documentation Standard" in text and "tools/academic_package.py" in text and "student.example.yaml" in text
    assert (ROOT / "graduation_projects" / "templates" / "student.example.yaml").is_file()
