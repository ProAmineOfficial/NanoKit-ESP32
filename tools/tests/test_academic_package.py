# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Self-tests of tools/academic_package.py and tools/academic/: design sheets, diagrams and the generated files.

The tests that open Word and PowerPoint files need python-docx and python-pptx and are skipped without them.
"""
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import academic_package as package  # noqa: E402
from academic import blocks, flow, model  # noqa: E402
from academic.scene import Box, Label, Line  # noqa: E402

PROJECTS = model.discover()
SHEET_KEYS = ("title", "keywords", "abstract", "problem", "objectives", "scope", "bom", "power", "features", "interface", "first_run",
              "host_test", "theory", "flowchart", "overview", "pseudocode", "wiring_notes", "wiring_order", "safety", "calibration",
              "experiments", "troubleshooting", "literature", "limitations", "future_work")
CHART = """
    A([Start]) --> B[/Read the sensor/]
    B --> C{Above the limit?}
    C -- Yes --> D[Switch off]
    C -- No --> B
    D --> E{Button?}
    E -- No --> E
    E -- Yes --> B
    class A start
"""
ids = lambda folder: folder.name


def test_there_are_at_least_ten_graduation_projects():
    assert len(PROJECTS) >= 10


@pytest.mark.parametrize("folder", PROJECTS, ids=ids)
def test_design_sheet_is_complete(folder):
    sheet = yaml.safe_load((folder / "academic" / "project.yaml").read_text(encoding="utf-8"))
    assert [key for key in SHEET_KEYS if not sheet.get(key)] == []
    assert all(len(row) == 5 for row in sheet["experiments"])
    assert all(row[1] in model.FEATURE_TEXT for row in sheet["features"]), "unknown feature status"


@pytest.mark.parametrize("folder", PROJECTS, ids=ids)
def test_status_is_not_ahead_of_the_evidence(folder):
    """A project may be `complete` only when every feature was tested on hardware."""
    project = model.load(folder)
    untested = [row[0] for row in project.sheet["features"] if row[1] != "hardware-tested"]
    if untested:
        assert project.manifest.get("status") != "complete", f"not tested on hardware: {untested}"


@pytest.mark.parametrize("folder", PROJECTS, ids=ids)
def test_pins_come_from_the_manifest_and_the_registry(folder):
    project = model.load(folder)
    assert project.pins
    for row in project.pins:
        assert row.board.startswith("Pin "), row
        assert "GPIO" in row.board or row.power, row


@pytest.mark.parametrize("folder", PROJECTS, ids=ids)
def test_package_matches_its_sources(folder):
    current, reason = package.state_of(folder)
    assert current, f"{reason} - run: python tools/academic_package.py {folder.relative_to(model.ROOT).as_posix()}"


@pytest.mark.parametrize("folder", PROJECTS, ids=ids)
@pytest.mark.parametrize("key, orientation, width, height", [("flowchart", "TB", 6.27, 8.3), ("overview", "LR", 12.13, 4.7)])
def test_flowcharts_can_be_drawn(folder, key, orientation, width, height):
    sheet = yaml.safe_load((folder / "academic" / "project.yaml").read_text(encoding="utf-8"))
    parsed = flow.parse(sheet[key])
    chart, factor = flow.fitted(sheet[key], width, height, orientation)
    assert len([i for i in chart.items if isinstance(i, Box)]) == len(parsed.order)
    assert len([i for i in chart.items if isinstance(i, Line)]) == len(parsed.edges)
    assert factor >= 0.75, f"the {key} is too large for its page: simplify it (text would print at {10 * factor:.1f} pt)"
    if key == "overview":
        assert len(parsed.order) <= 9


@pytest.mark.parametrize("folder", PROJECTS, ids=ids)
def test_block_diagram_shows_every_part(folder):
    project = model.load(folder)
    diagram = blocks.system(project, "LR")
    names = " ".join(i.text.replace("\n", " ") for i in diagram.items if isinstance(i, Box))
    for part in project.components + project.externals:
        assert str(part.get("name", part["id"])).split()[0] in names


def test_flow_parser_and_layout():
    parsed = flow.parse(CHART)
    assert parsed.order == ["A", "B", "C", "D", "E"]
    assert parsed.shape == {"A": "terminal", "B": "io", "C": "decision", "D": "process", "E": "decision"}
    assert ("C", "D", "Yes") in parsed.edges and ("E", "E", "No") in parsed.edges
    for orientation in ("TB", "LR"):
        chart = flow.layout(CHART, orientation, node_main=1.6)
        lines = [i for i in chart.items if isinstance(i, Line)]
        assert len([l for l in lines if l.dashed]) == 3                    # C-No to B, E-No to itself, E-Yes to B go back
        assert {i.text for i in chart.items if isinstance(i, Label)} == {"Yes", "No"}
        for item in chart.items:
            if isinstance(item, Box):
                assert 0 <= item.x and item.x + item.w <= chart.width + 1e-6 and 0 <= item.y and item.y + item.h <= chart.height + 1e-6
    with pytest.raises(ValueError):
        flow.parse("A[one] B[two]")


def test_fingerprint_is_the_same_on_windows_line_endings(tmp_path):
    folder = tmp_path / "graduation_projects_for_universities_and_institutes" / "99_demo"
    (folder / "academic").mkdir(parents=True)
    (folder / "academic" / "project.yaml").write_bytes(b"title: Demo\nweb: false\n")
    (folder / "nanokit.yaml").write_bytes(b"name: Demo\n")
    first = model.fingerprint(folder)
    (folder / "academic" / "project.yaml").write_bytes(b"title: Demo\r\nweb: false\r\n")
    assert model.fingerprint(folder) == first
    (folder / "academic" / "project.yaml").write_bytes(b"title: Changed\n")
    assert model.fingerprint(folder) != first


def test_report_and_presentation_carry_fields_not_results(tmp_path):
    docx = pytest.importorskip("docx")
    pptx = pytest.importorskip("pptx")
    pytest.importorskip("PIL")
    from academic import report, slides
    project = model.load(next(p for p in PROJECTS if p.name.startswith("07_")))
    document = report.build(project, tmp_path / "report.docx", None)
    text = "\n".join(p.text for p in docx.Document(str(document)).paragraphs)
    tables = "\n".join(cell.text for table in docx.Document(str(document)).tables for row in table.rows for cell in row.cells)
    for heading in ("Original work and student contribution", "3 Literature review", "13 Test results", "16 Conclusion", "References"):
        assert heading in text
    assert "[University or institute name]" in text and "[Value and unit]" in tables and "[Sources]" in tables
    assert model.CREDIT in text or model.CREDIT in tables
    deck = pptx.Presentation(str(slides.build(project, tmp_path / "deck.pptx", None, True)))
    titles = [s.shapes.title.text for s in deck.slides if s.shapes.title is not None]
    for title in ("System architecture", "Control flow", "Results", "Reference implementation and my contribution"):
        assert title in titles
    assert len(deck.slides) >= 15
    timed = [s for s in deck.slides if s._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}timing") is not None]
    assert len(timed) >= 4, "diagrams and lists are revealed step by step"
    plain = pptx.Presentation(str(slides.build(project, tmp_path / "plain.pptx", None, False)))
    assert not any(s._element.find("{http://schemas.openxmlformats.org/presentationml/2006/main}timing") is not None for s in plain.slides)
