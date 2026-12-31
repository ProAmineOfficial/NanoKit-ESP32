# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""PowerPoint presentation of a graduation project.

Diagrams are native shapes that appear step by step; tables and text stay editable. Like the report, the deck
carries no measurement: the results slide holds fields for the student's own values.
"""
from __future__ import annotations

import re
from pathlib import Path

from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from . import blocks, flow, scene
from .model import BOARD_NAME, CREDIT, LICENSE_NAME, REPOSITORY_URL, Project
from .pptx_kit import AMBER, BOTTOM, HEIGHT, INK, LEFT, MATH_FONT, MUTED, NAVY, RIGHT, TINT, TOP, WHITE, WIDTH, Deck
from .scene import text_lines

SHORT_STATUS = {"host-tested": "Tested on a computer", "not hardware-tested": "Not tested on hardware", "not implemented": "Not implemented",
                "simulated": "Simulated only", "hardware-tested": "Tested on hardware"}
CONTENT_WIDTH = RIGHT - LEFT


def _plain(text: str) -> str:
    return str(text).replace("`", "")


def _markdown_table(text: str) -> tuple[list[str], list[list[str]]]:
    rows = [[c.strip().replace("`", "") for c in line.strip().strip("|").split("|")] for line in str(text).splitlines()
            if line.strip().startswith("|") and not re.match(r"^\|[\s:|-]+\|?$", line.strip())]
    return (rows[0], rows[1:]) if rows else ([], [])


def _lines(text: str, width: float, size: float) -> int:
    return len(text_lines(text, width, size))


def build(project: Project, target: Path, circuit_view: Path | None, animations: bool = True) -> Path:
    sheet = project.sheet
    deck = Deck(project.title, f"{project.title}  ·  built on the NanoKit ESP32 reference implementation  ·  {CREDIT}", animations)
    has_view = bool(circuit_view and circuit_view.exists())

    # ------------------------------------------------------------------------------------------------- 1 title
    slide = deck.dark("Replace the bracketed fields with your institution and names, or fill academic/student.yaml and rebuild the deck. "
                      "The line at the bottom keeps the attribution of the reference implementation: leave it in place.")
    shapes = slide.shapes
    text_width = 6.9 if has_view else 11.0
    deck.text(shapes, LEFT, 0.6, text_width, 0.9, [(" · ".join(project.detail("institution") + project.detail("department")), 16, False, "C9D6E8")],
              name="Institution", field_colour=AMBER)
    title_size = 40 if _lines(project.title, text_width, 40) <= 2 else 34
    deck.text(shapes, LEFT, 1.75, text_width, 2.0, [(project.title, title_size, True, WHITE)], name="Title", anchor=MSO_ANCHOR.BOTTOM, spacing=0)
    deck.text(shapes, LEFT, 3.9, text_width, 0.5, [(f"Graduation project · {BOARD_NAME}, PlatformIO and Circuit Studio", 18, False, "C9D6E8")], name="Subtitle")
    people = [("Presented by  " + ", ".join(project.detail("students")), 16, False, WHITE),
              ("Supervised by  " + ", ".join(project.detail("supervisors")), 16, False, WHITE),
              (" · ".join(project.detail("qualification") + project.detail("academic_year")), 14, False, "C9D6E8")]
    deck.text(shapes, LEFT, 4.75, text_width, 1.5, people, name="People", field_colour=AMBER)
    deck.text(shapes, LEFT, 6.85, 12.0, 0.3, [(f"Reference implementation: NanoKit ESP32 repository · {CREDIT} · {LICENSE_NAME}", 10, False, "9FB0C8")], name="Attribution", margin=0)
    if has_view:
        picture = shapes.add_picture(str(circuit_view), Inches(8.05), Inches(0.6), height=Inches(5.9))
        if picture.width > Inches(4.7):
            ratio = Inches(4.7) / picture.width
            picture.width, picture.height = Inches(4.7), int(picture.height * ratio)
        picture.left = Inches(WIDTH - 0.6) - picture.width
        picture.name = "Circuit view"

    # ------------------------------------------------------------------------------------------------ 2 outline
    slide = deck.slide("Outline", "Six parts in the order of the work. Say in one sentence what the audience will have seen at the end.")
    stages = [("Problem", "Why the project exists and what it must answer"), ("Design", "Objectives, system blocks and circuit"),
              ("Software", "Structure of the firmware and its interface"), ("Method", "Control flow and the mathematics behind it"),
              ("Experiments", "What is measured and how it is judged"), ("Results", "Measurements, limits and conclusion")]
    gap, width = 0.22, (CONTENT_WIDTH - 5 * 0.22) / 6
    groups = []
    for index, (name, detail) in enumerate(stages):
        group = slide.shapes.add_group_shape()
        group.name = f"Stage {index + 1}"
        x = LEFT + index * (width + gap)
        deck.panel(group.shapes, x, 2.2, width, 2.9, TINT)
        deck.badge(group.shapes, x + 0.2, 2.42, 0.56, str(index + 1))
        deck.text(group.shapes, x + 0.15, 3.15, width - 0.3, 0.5, [(name, 18, True, INK)], name="Stage name", margin=0)
        deck.text(group.shapes, x + 0.15, 3.65, width - 0.3, 1.3, [(detail, 14, False, MUTED)], name="Stage detail", margin=0)
        groups.append(group)
    deck.build(slide, [[g] for g in groups])

    # ------------------------------------------------------------------------------------------------ 3 problem
    slide = deck.slide("Problem and motivation", "State the problem in your own words and say why it matters where you study or work.")
    problem = str(sheet["problem"])
    size = next((s for s in (24, 22, 20, 18) if _lines(problem, 7.0, s) * s * 1.22 / 72 <= 3.3), 17)
    deck.text(slide.shapes, LEFT, TOP + 0.1, 7.1, 4.6, [(problem, size, False, INK),
                                                     ("[Add one sentence on why this matters at your institution or in your region.]", 16, False, MUTED)], name="Problem", spacing=14)
    card = slide.shapes.add_group_shape()
    card.name = "At a glance"
    interface = "Web page served by the board" if project.web else "Serial Monitor, button and LED"
    facts = [("Controller", BOARD_NAME), ("Tools", "PlatformIO and Circuit Studio"), ("Interface", interface),
             ("Status of the reference", "Logic tested on a computer; not tested on hardware")]
    heights = [_lines(value, 4.0, 18) * 18 * 1.22 / 72 + 0.08 for _, value in facts]
    deck.panel(card.shapes, 8.2, TOP + 0.1, 4.53, sum(heights) + len(facts) * 0.56 + 0.3, TINT)
    y = TOP + 0.35
    for (label, value), height in zip(facts, heights):
        deck.text(card.shapes, 8.45, y, 4.05, 0.3, [(label, 13, False, MUTED)], name="Fact label", margin=0, spacing=0)
        deck.text(card.shapes, 8.45, y + 0.3, 4.05, height, [(value, 18, True, INK)], name="Fact", margin=0, spacing=0)
        y += 0.3 + height + 0.26

    # --------------------------------------------------------------------------------------------- 4 objectives
    slide = deck.slide("Engineering objectives", "Each objective should be checkable by an experiment later in the talk.")
    objectives = [str(o) for o in sheet.get("objectives") or []][:6]
    columns = 2
    card_width = (CONTENT_WIDTH - 0.3) / columns
    rows = (len(objectives) + 1) // 2
    card_height = min(1.45, (BOTTOM - TOP - 0.1 - 0.25 * (rows - 1)) / rows)
    groups = []
    for index, objective in enumerate(objectives):
        group = slide.shapes.add_group_shape()
        group.name = f"Objective {index + 1}"
        x = LEFT + (index % columns) * (card_width + 0.3)
        y = TOP + 0.1 + (index // columns) * (card_height + 0.25)
        deck.panel(group.shapes, x, y, card_width, card_height, TINT)
        deck.badge(group.shapes, x + 0.22, y + (card_height - 0.6) / 2, 0.6, str(index + 1))
        size = 16 if _lines(objective, card_width - 1.3, 16) <= 3 else 14
        deck.text(group.shapes, x + 1.05, y, card_width - 1.25, card_height, [(objective, size, False, INK)], name="Objective", margin=0, anchor=MSO_ANCHOR.MIDDLE, spacing=0)
        groups.append(group)
    deck.build(slide, [[g] for g in groups])

    # ------------------------------------------------------------------------------------------- 5 architecture
    slide = deck.slide("System architecture", "Walk through the blocks as they appear: controller, inputs, outputs, then the parts outside the board. "
                       "A dashed outline is a part that still has to be verified on the bench.")
    for scale in (1.3, 1.2, 1.1, 1.0, 0.93):               # The largest drawing that fits the slide.
        diagram = blocks.system(blocks.summarised(project), "LR", box_main=2.0 * scale, box_cross=0.9 * scale, outer_main=1.65 * scale, centre_main=1.8 * scale,
                                gap_main=0.75 * scale, gap_cross=0.2 * scale, size=round(12 * scale, 1))
        if diagram.width <= CONTENT_WIDTH and diagram.height <= 4.7:
            break
    else:
        # A project with many parts is too tall when its parts stand beside the controller: draw them above and
        # below it instead, at the largest size that fits the slide.
        for scale in (1.5, 1.4, 1.3, 1.2, 1.1, 1.0, 0.9):
            diagram = blocks.system(blocks.summarised(project), "TB", box_cross=1.45 * scale, gap_main=0.42 * scale, gap_cross=0.14 * scale,
                                    size=round(8.5 * scale, 1))
            if diagram.width <= CONTENT_WIDTH and diagram.height <= 4.7:
                break
    left = LEFT + max(0.0, (CONTENT_WIDTH - diagram.width) / 2)
    groups = scene.to_slide(diagram, slide.shapes, left, TOP + max(0.0, (4.75 - diagram.height) / 2), clicks=4)
    deck.text(slide.shapes, LEFT, 6.42, CONTENT_WIDTH, 0.3, [("Solid outline: confirmed by documentation · Dashed outline: proposed, to be verified on the bench", 12, False, MUTED)], name="Legend", margin=0)
    deck.build(slide, [[g] for g in groups[1:]])

    # ------------------------------------------------------------------------------------------ 6 circuit view
    slide = deck.slide("Circuit view", "Point at the supply and ground first, then follow one signal from the board to its part. "
                       "The interactive version is in Circuit Studio and in images/circuit-view.svg.")
    notes = [_plain(n) for n in sheet.get("wiring_notes") or []]
    if has_view:
        picture = slide.shapes.add_picture(str(circuit_view), Inches(LEFT), Inches(TOP), height=Inches(BOTTOM - TOP))
        if picture.width > Inches(6.4):
            ratio = Inches(6.4) / picture.width
            picture.width, picture.height = Inches(6.4), int(picture.height * ratio)
        picture.name = "Circuit view"
        x = LEFT + picture.width / 914400 + 0.45
    else:
        frame = deck.panel(slide.shapes, LEFT, TOP, 5.6, BOTTOM - TOP, None, "7A8699", dashed=True, name="Picture frame")
        deck.text(slide.shapes, LEFT + 0.3, TOP + 1.9, 5.0, 1.2, [("[Insert the circuit view (images/circuit-view.svg), your schematic or a photo of your build]", 16, False, MUTED)],
                  name="Picture field", align=PP_ALIGN.CENTER)
        x = LEFT + 6.05
        assert frame is not None
    width = RIGHT - x
    deck.text(slide.shapes, x, TOP, width, 0.4, [("Wiring notes", 18, True, INK)], name="Heading", margin=0)
    y, shown = TOP + 0.55, []
    for note in notes:
        needed = _lines(note, width - 0.36, 14) * 14 * 1.22 / 72 + 0.22
        if y + needed > BOTTOM:
            break
        shown.append(note)
        y += needed
    deck.bullets(slide.shapes, x, TOP + 0.55, width, shown, size=14)

    # ------------------------------------------------------------------------------------------- 7 pin mapping
    headers, widths = ["Component", "Component pin", "NanoKit pin", "Direction"], [4.6, 2.9, 2.63, 2.0]
    pin_rows = [[p.component, p.pin, p.board, p.direction] for p in project.pins if not p.power]
    room = BOTTOM - TOP - 0.2
    size = deck.best_size(headers, pin_rows, widths, room)
    pages = deck.paged(pin_rows, headers, widths, size, room)
    for index, page in enumerate(pages):
        suffix = f" ({index + 1} of {len(pages)})" if len(pages) > 1 else ""
        slide = deck.slide("Pin mapping" + suffix, "Every signal between the board and its parts. Supply and ground connections are in the report.")
        deck.table(slide, LEFT, TOP, headers, page, widths, size)
    # --------------------------------------------------------------------------------------- 8 bill of materials
    headers, widths = ["Item", "Qty", "Purpose"], [6.3, 0.9, 4.93]
    bom_rows = [[_plain(i[0]), str(i[1]), _plain(i[2])] for i in sheet.get("bom") or []]
    size = deck.best_size(headers, bom_rows, widths, room)
    pages = deck.paged(bom_rows, headers, widths, size, room)
    for index, page in enumerate(pages):
        suffix = f" ({index + 1} of {len(pages)})" if len(pages) > 1 else ""
        slide = deck.slide("Bill of materials" + suffix, "Add the part numbers, suppliers and costs of your own build in the report.")
        deck.table(slide, LEFT, TOP, headers, page, widths, size)

    # ------------------------------------------------------------------------------------------- 9 software
    slide = deck.slide("Software architecture", "The decision logic has no pin access, so it is tested on a computer. Say which features you verified on hardware yourself.")
    logic = next((p.name for p in sorted((project.folder / "include").glob("*_logic.h"))), "logic header")
    layers = ([("Web page", "web_control/ · separate HTML, CSS and JavaScript on LittleFS")] if project.web else []) + [
        ("src/main.cpp", "Pins, timing, states and the interface"), (f"include/{logic}", "Calculations and decisions, no pin access"),
        ("test/", "The same logic checked on a computer")]
    if sheet.get("software_layers"):          # A project with its own structure names its layers in the design sheet.
        layers = [(str(name), str(role)) for name, role in sheet["software_layers"]][:5]
    layer_width, layer_height, y = 4.9, (BOTTOM - TOP - 0.2 * (len(layers) - 1)) / len(layers), TOP
    layer_height = min(layer_height, 1.2)
    groups = []
    for index, (name, role) in enumerate(layers):
        group = slide.shapes.add_group_shape()
        group.name = f"Layer {name}"
        dark = index == (int(sheet.get("software_layer_main", 1)) if sheet.get("software_layers") else 1 if project.web else 0)
        deck.panel(group.shapes, LEFT, y, layer_width, layer_height, NAVY if dark else TINT)
        deck.text(group.shapes, LEFT + 0.2, y + 0.06, layer_width - 0.4, layer_height - 0.12,
                  [(name, 16, True, WHITE if dark else INK), (role, 14, False, "C9D6E8" if dark else MUTED)], name="Layer text", margin=0, anchor=MSO_ANCHOR.MIDDLE, spacing=2)
        groups.append(group)
        y += layer_height + 0.2
    features = [[_plain(f[0]), SHORT_STATUS.get(str(f[1]), str(f[1]))] for f in sheet.get("features") or []]
    widths = [4.1, 2.63]
    size = 14 if sum(deck.row_height(r, widths, 14) for r in features) + 0.45 <= BOTTOM - TOP else 13
    deck.table(slide, LEFT + layer_width + 0.5, TOP, ["Feature", "Status in the reference"], features, widths, size)
    deck.build(slide, [[g] for g in groups])

    # ----------------------------------------------------------------------------------------- 10 control flow
    slide = deck.slide("Control flow", "The short version of the algorithm. The full flowchart with every branch is in the report.")
    chart, factor = flow.fitted(str(sheet.get("overview") or sheet["flowchart"]), CONTENT_WIDTH, 4.7, "LR", size=14)
    if factor < 0.999:                                     # Shapes are not scaled: lay the chart out again with smaller text.
        chart, factor = flow.fitted(str(sheet.get("overview") or sheet["flowchart"]), CONTENT_WIDTH, 4.7, "LR", size=max(11.0, 14 * factor - 0.5))
    left = LEFT + max(0.0, (CONTENT_WIDTH - chart.width) / 2)
    groups = scene.to_slide(chart, slide.shapes, left, TOP + max(0.0, (4.8 - chart.height) / 2), clicks=min(chart.steps, 5))
    deck.text(slide.shapes, LEFT, 6.42, CONTENT_WIDTH, 0.3, [("Dashed line: return to an earlier step", 12, False, MUTED)], name="Legend", margin=0)
    deck.build(slide, [[g] for g in groups[1:]])

    # ---------------------------------------------------------------------------------------------- 11 method
    theory = list(sheet.get("theory") or [])

    def card_height(item: dict, width: float) -> float:
        equations = sum(_lines(str(e), width - 0.7, 14) for e in item.get("equations") or [])
        return 0.6 + _lines(str(item["text"]), width - 0.5, 14) * 14 * 1.22 / 72 + (equations * 0.3 + 0.35 if equations else 0) + 0.25

    position, method_slides = 0, 0
    while position < len(theory):
        half = (CONTENT_WIDTH - 0.35) / 2
        pair = theory[position:position + 2]
        if len(pair) == 2 and all(card_height(i, half) <= BOTTOM - TOP for i in pair):
            items, width = pair, half
        else:
            items, width = pair[:1], CONTENT_WIDTH
        position += len(items)
        method_slides += 1
        slide = deck.slide(f"Method and mathematics ({method_slides})", "Explain each relation with one example value from your own design.")
        groups = []
        for index, item in enumerate(items):
            group = slide.shapes.add_group_shape()
            group.name = str(item["name"])[:40]
            x = LEFT + index * (width + 0.35)
            height = min(card_height(item, width), BOTTOM - TOP)
            deck.panel(group.shapes, x, TOP, width, height, TINT)
            deck.text(group.shapes, x + 0.25, TOP + 0.15, width - 0.5, 0.4, [(str(item["name"]), 18, True, INK)], name="Card title", margin=0, spacing=0)
            text_height = _lines(str(item["text"]), width - 0.5, 14) * 14 * 1.22 / 72 + 0.1
            deck.text(group.shapes, x + 0.25, TOP + 0.62, width - 0.5, text_height, [(str(item["text"]), 14, False, INK)], name="Card text", margin=0, spacing=0)
            equations = [str(e) for e in item.get("equations") or []]
            if equations:
                lines = sum(_lines(e, width - 0.7, 14) for e in equations)
                top = TOP + 0.62 + text_height + 0.12
                deck.panel(group.shapes, x + 0.25, top, width - 0.5, lines * 0.3 + 0.22, "FFFFFF", name="Equation panel")
                deck.text(group.shapes, x + 0.35, top + 0.08, width - 0.7, lines * 0.3 + 0.1, [(e, 14, False, INK, MATH_FONT) for e in equations],
                          name="Equations", margin=0, spacing=2)
            groups.append(group)
        deck.build(slide, [[g] for g in groups] if len(groups) > 1 else [])

    # ------------------------------------------------------------------------------------------- 12 interface
    slide = deck.slide("Operator interface" if not project.web else "Web interface served by the board",
                       "Show the real interface of your build here if you can: a short live demonstration is stronger than a screenshot.")
    interface = str(sheet.get("interface") or "")
    prose = [" ".join(l.strip() for l in block.split("\n")) for block in re.split(r"\n\s*\n", interface.strip())
             if block.strip() and not block.strip().startswith("|")]
    headers, rows = _markdown_table(interface)
    left_width = 4.9 if rows else 5.6
    deck.panel(slide.shapes, LEFT, TOP, left_width, BOTTOM - TOP, TINT, name="Interface panel")
    paragraphs = [(_plain(p), 15, False, INK) for p in prose[:3]]
    if project.web:
        paragraphs.append(("Two uploads: the program, then the files of web_control/ (uploadfs).", 15, True, INK))
    deck.text(slide.shapes, LEFT + 0.25, TOP + 0.2, left_width - 0.5, BOTTOM - TOP - 0.4, paragraphs or [("[Describe how the operator uses your system.]", 15, False, MUTED)],
              name="Interface text", margin=0, spacing=10)
    x = LEFT + left_width + 0.4
    if rows:
        total = RIGHT - x
        if len(headers) >= 3:
            widths = [total * 0.36, total * 0.18, total * 0.46]
            headers, rows = headers[:3], [r[:3] for r in rows]
        else:
            widths = [total * 0.42, total * 0.58]
        fitted = []
        for row in rows:
            if deck.row_height(headers, widths, 13) + sum(deck.row_height(r, widths, 13) for r in fitted + [row]) > BOTTOM - TOP:
                break
            fitted.append(row)
        deck.table(slide, x, TOP, headers, fitted, widths, 13)
    else:
        deck.text(slide.shapes, x, TOP, RIGHT - x, 0.4, [("First run", 18, True, INK)], name="Heading", margin=0)
        y, groups = TOP + 0.6, []
        for index, step in enumerate([_plain(s) for s in sheet.get("first_run") or []][:5]):
            height = max(0.5, _lines(step, RIGHT - x - 0.75, 14) * 14 * 1.22 / 72 + 0.1)
            if y + height > BOTTOM:
                break
            group = slide.shapes.add_group_shape()
            group.name = f"Step {index + 1}"
            deck.badge(group.shapes, x, y + (height - 0.44) / 2, 0.44, str(index + 1))
            deck.text(group.shapes, x + 0.65, y, RIGHT - x - 0.65, height, [(step, 14, False, INK)], name="Step", margin=0, anchor=MSO_ANCHOR.MIDDLE, spacing=0)
            groups.append(group)
            y += height + 0.18
        deck.build(slide, [[g] for g in groups])

    # ----------------------------------------------------------------------------------------- 13 experiments
    headers, widths = ["ID", "Experiment", "Quantity to measure", "Acceptance criterion"], [0.8, 3.0, 4.6, 3.73]
    rows = [[str(e[0]), _plain(e[1]), _plain(e[3]), _plain(e[4])] for e in sheet.get("experiments") or []]
    size = deck.best_size(headers, rows, widths, room)
    pages = deck.paged(rows, headers, widths, size, room)
    for index, page in enumerate(pages):
        suffix = f" ({index + 1} of {len(pages)})" if len(pages) > 1 else ""
        slide = deck.slide("Experiment plan" + suffix, "Say what is measured, with which instrument, and what counts as success. Agree open criteria with your supervisor.")
        deck.table(slide, LEFT, TOP, headers, page, widths, size)

    # --------------------------------------------------------------------------------------------- 14 results
    # Every experiment of the plan gets its own result row: eight per slide, and as many slides as that takes.
    planned = [[str(e[0]), "[Measured value and unit]", "[Yes / No]"] for e in sheet.get("experiments") or []]
    groups = [planned[start:start + 8] for start in range(0, len(planned), 8)] or [[]]
    for index, rows in enumerate(groups):
        suffix = f" ({index + 1} of {len(groups)})" if len(groups) > 1 else ""
        slide = deck.slide("Results" + suffix, "No result comes with the reference implementation. Show only values you measured yourself, with their conditions.")
        deck.panel(slide.shapes, LEFT, TOP, 6.0, BOTTOM - TOP, None, "7A8699", dashed=True, name="Chart frame")
        deck.text(slide.shapes, LEFT + 0.4, TOP + 2.0, 5.2, 1.2, [("[Insert the chart of your own measurements]", 18, False, MUTED)], name="Chart field", align=PP_ALIGN.CENTER)
        deck.table(slide, LEFT + 6.4, TOP, ["ID", "Your result", "Criterion met?"], rows, [0.8, 3.03, 1.9], 14)

    # --------------------------------------------------------------------------------- 15 safety and limitations
    slide = deck.slide("Safety and limitations", "Be direct about what was not built or measured. Examiners value an honest list of limits.")
    half = (CONTENT_WIDTH - 0.35) / 2
    groups = []
    for index, (name, items) in enumerate((("Safety", sheet.get("safety") or []), ("Limitations of the reference", sheet.get("limitations") or []))):
        group = slide.shapes.add_group_shape()
        group.name = name
        x = LEFT + index * (half + 0.35)
        deck.panel(group.shapes, x, TOP, half, BOTTOM - TOP, TINT)
        deck.text(group.shapes, x + 0.25, TOP + 0.15, half - 0.5, 0.4, [(name, 18, True, INK)], name="Card title", margin=0, spacing=0)
        y, shown = TOP + 0.7, []
        for item in [_plain(i) for i in items]:
            needed = _lines(item, half - 0.86, 14) * 14 * 1.22 / 72 + 0.22
            if y + needed > BOTTOM - 0.1:
                break
            shown.append(item)
            y += needed
        deck.bullets(group.shapes, x + 0.25, TOP + 0.7, half - 0.5, shown, size=14, marker=AMBER if index == 0 else NAVY)
        groups.append(group)
    deck.build(slide, [[groups[1]]])

    # -------------------------------------------------------------------------------- 16 conclusion and future
    slide = deck.slide("Conclusion and future work", "Tie every sentence of the conclusion to a measured result. Then name the next step you would take.")
    deck.text(slide.shapes, LEFT, TOP, 6.0, 0.4, [("Conclusion", 18, True, INK)], name="Heading", margin=0)
    deck.bullets(slide.shapes, LEFT, TOP + 0.6, 5.9, ["[What you built and how far it works]", "[Your main measured result against its criterion]",
                                                   "[What you learned that changes the design]"], size=16, colour=MUTED)
    deck.panel(slide.shapes, LEFT + 6.4, TOP, CONTENT_WIDTH - 6.4, BOTTOM - TOP, TINT, name="Future panel")
    deck.text(slide.shapes, LEFT + 6.65, TOP + 0.15, 5.0, 0.4, [("Future improvements", 18, True, INK)], name="Heading", margin=0)
    y, shown = TOP + 0.7, []
    for item in [_plain(i) for i in sheet.get("future_work") or []]:
        needed = _lines(item, CONTENT_WIDTH - 6.4 - 0.86, 14) * 14 * 1.22 / 72 + 0.22
        if y + needed > BOTTOM - 0.1:
            break
        shown.append(item)
        y += needed
    deck.bullets(slide.shapes, LEFT + 6.65, TOP + 0.7, CONTENT_WIDTH - 6.9, shown, size=14)

    # -------------------------------------------------------------------------------------- 17 contribution
    slide = deck.slide("Reference implementation and my contribution", "Separate clearly what you took from the reference implementation and what is your own work.")
    own = project.student.get("contribution") or {}
    parts = [("Hardware", "Component selection, wiring plan and pin mapping; not built or measured", own.get("hardware")),
             ("Firmware", "Source code with the status of each feature", own.get("firmware"))]
    if project.web:
        parts.append(("Web interface", "Pages and routes, checked in a desktop browser only", own.get("web_interface")))
    parts.append(("Experiments", "Experiment plan and criteria; no measurement", own.get("experiments")))
    rows = [[a, b, str(c or "[What you designed, built, changed or measured]")] for a, b, c in parts]
    deck.table(slide, LEFT, TOP, ["Part", "Provided by the reference", "My contribution"], rows, [2.2, 4.9, 5.03], 14)
    deck.text(slide.shapes, LEFT, 6.05, CONTENT_WIDTH, 0.6,
              [(f"Reference: NanoKit ESP32 repository, {project.relative} · {CREDIT} · {LICENSE_NAME}", 12, False, MUTED)], name="Reference", margin=0)

    # ---------------------------------------------------------------------------------------------- 18 closing
    slide = deck.dark("Keep one backup slide with your raw measurements ready for questions.")
    deck.text(slide.shapes, LEFT, 2.5, 8.0, 1.2, [("Questions", 54, True, WHITE)], name="Closing", spacing=0)
    deck.text(slide.shapes, LEFT, 3.9, 10.5, 1.0, [(project.title, 20, False, "C9D6E8"),
                                                 (", ".join(project.detail("students")), 16, False, WHITE)], name="Closing detail", field_colour=AMBER)
    deck.text(slide.shapes, LEFT, 6.6, 12.0, 0.55, [(f"Built on the NanoKit ESP32 reference implementation · {REPOSITORY_URL}", 11, False, "9FB0C8"),
                                                  (f"{CREDIT} · {LICENSE_NAME}", 11, False, "9FB0C8")], name="Attribution", margin=0, spacing=0)
    assert HEIGHT > BOTTOM
    deck.save(target)
    return target
