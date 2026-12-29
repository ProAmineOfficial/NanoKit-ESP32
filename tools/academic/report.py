# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Word report of a graduation project.

The text of the reference implementation comes from the design sheet and the manifest. Everything a student
must supply (institution, names, measurements, discussion, conclusion, sources read) is a highlighted
[field]. No measurement, citation or hardware result is written by this tool.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

from . import blocks, flow, scene
from .docx_kit import INK, MUTED, TEXT_WIDTH, Report
from .model import (BOARD_NAME, CREDIT, FEATURE_TEXT, LICENSE_NAME, REPOSITORY_URL, STATUS_TEXT, STUDENT_FIELDS, Project,
                    firmware_files, rail_label)

CONTRIBUTION_PARTS = [
    ("hardware", "Hardware", "Component selection, wiring plan, pin mapping and bill of materials (sections 5 to 7). Not built or measured."),
    ("firmware", "Firmware", "Source code listed in section 8, with the status of each feature stated there."),
    ("web_interface", "Web interface", "Pages and firmware routes in `web_control/` and `src/`, checked in a desktop browser against fixed data only."),
    ("experiments", "Experiments and results", "Experiment plan and acceptance criteria (section 11). No measurement."),
    ("documentation", "Report and presentation", "Structure and the text of sections 1 to 12, generated from the design sheet."),
]


def _fields(project: Project, key: str) -> str:
    return "\n".join(project.detail(key))


def build(project: Project, target: Path, circuit_view: Path | None) -> Path:
    sheet = project.sheet
    doc = Report(project.title)
    work = Path(tempfile.mkdtemp(prefix="nanokit-academic-"))
    source_url = f"{REPOSITORY_URL}/tree/main/{project.relative}"

    # ------------------------------------------------------------------------------------------------------ cover
    for key, size, bold in (("institution", 18, True), ("faculty", 13, False), ("department", 13, False)):
        paragraph = doc.para(_fields(project, key), align="center", size=size, bold=bold, colour=INK)
        paragraph.paragraph_format.space_after = Pt(2)
    spacer = doc.para()
    spacer.paragraph_format.space_after = Pt(70)
    doc.para("Graduation Project Report", align="center", size=14, colour=MUTED)
    title = doc.doc.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.runs(title, project.title)
    doc.para(f"Built on {BOARD_NAME} with PlatformIO and Circuit Studio", align="center", size=12, colour=MUTED)
    spacer = doc.para()
    spacer.paragraph_format.space_after = Pt(40)
    rows = [[label, _fields(project, key)] for key, label, _, _ in STUDENT_FIELDS if key in ("qualification", "academic_year", "students", "team_members", "supervisors")]
    labels = {"qualification": "Submitted for", "academic_year": "Academic year", "students": "Prepared by", "team_members": "Team members and roles",
              "supervisors": "Supervised by"}
    rows = [[labels[key], _fields(project, key)] for key, _, _, _ in STUDENT_FIELDS if key in labels]
    doc.table(["Field", "Details"], rows, [1.0, 2.4], size=11, header_fill=INK)
    spacer = doc.para()
    spacer.paragraph_format.space_after = Pt(30)
    doc.para(f"Reference implementation: NanoKit ESP32 repository, `{project.relative}`.", align="center", size=9, colour=MUTED)
    doc.para(f"{CREDIT}. License: {LICENSE_NAME}.", align="center", size=9, colour=MUTED, mark_fields=False)
    doc.page_break()

    # ---------------------------------------------------------------------------------------------- front matter
    doc.note("How to use this document (delete this box before you submit)", [
        "Yellow text in [brackets] is a field for you. Replace it with your own text and remove the highlight.",
        "Institution, names and your own contribution can be typed here, or written once in `academic/student.yaml`; then run "
        f"`python tools/academic_package.py {project.relative}` and the report and the presentation are rebuilt with them.",
        "Sections 1 to 12 describe the reference implementation. Keep what applies to your build and rewrite what you changed.",
        "Sections 13 to 16 are left empty on purpose. Results, discussion and conclusion must come from your own build and "
        "your own measurements; no measured value is supplied with this document.",
        "When Word offers to update the fields, accept: it builds the table of contents, the page numbers and the figure numbers.",
    ])
    doc.heading("Original work and student contribution", 1)
    doc.para(f"This report builds on the reference implementation “{project.title}” of the NanoKit ESP32 repository "
             f"({source_url}), {CREDIT}, published under {LICENSE_NAME}. The table separates what that reference provides from the "
             "work done by the student or team named on the cover. The original attribution stays in the report, the presentation and the source files.",
             mark_fields=False)
    own = project.student.get("contribution") or {}
    rows = []
    for key, label, provided in CONTRIBUTION_PARTS:
        if key == "web_interface" and not project.web:
            continue
        rows.append([label, provided, str(own.get(key) or "[Describe what you designed, built, changed or measured in this part]")])
    doc.table(["Part", "Provided by the reference implementation", "Student contribution"], rows, [0.9, 2.2, 2.2],
              caption="Reference implementation and student contribution")

    doc.heading("Abstract", 1)
    doc.para(str(sheet["abstract"]))
    doc.para("[Add two or three sentences that state what you built, what you measured and your main result.]")
    keywords = doc.para()
    doc.runs(keywords, "Keywords: ", bold=True)
    doc.runs(keywords, ", ".join(str(k) for k in sheet.get("keywords") or []))

    doc.heading("Contents", 1, page_break=True)
    doc.toc()

    # ------------------------------------------------------------------------------------------------- main text
    doc.heading("1 Introduction", 1, page_break=True)
    doc.para(str(project.manifest.get("summary", "")))
    doc.para("[Describe the setting of your project: where such a system is used, who needs it and why it is a suitable graduation project at your institution.]")
    doc.para(f"The controller is the {BOARD_NAME} development board. The firmware is written in C++ for the Arduino framework and built with "
             "PlatformIO; the hardware description in `nanokit.yaml` is validated by the repository's Genius generator and can be opened "
             "interactively in Circuit Studio. The report follows the order of the work: problem, objectives, hardware, software, "
             "algorithms, implementation, experiments, results and conclusion.")

    doc.heading("2 Problem statement", 1)
    doc.para(str(sheet["problem"]))

    doc.heading("3 Literature review", 1)
    doc.para("The topics below frame the project. No source is listed on purpose: cite only what you have read, in the citation "
             "style your institution requires, and say for each source what it contributes to your design.")
    doc.table(["Topic to review", "Sources you read (author, year, title)", "What you take from them"],
              [[str(topic), "[Sources]", "[Key points and how they affect your design]"] for topic in sheet.get("literature") or []],
              [1.5, 1.4, 1.6], caption="Literature review plan")

    doc.heading("4 Engineering objectives", 1)
    doc.numbers([str(item) for item in sheet.get("objectives") or []])
    doc.heading("Scope", 2)
    doc.para(str(sheet["scope"]))

    doc.heading("5 Hardware architecture", 1)
    doc.para(f"Figure {doc.figures + 1} shows the system as blocks: inputs above the controller, outputs below it, and the parts outside "
             "the board next to the component they connect to. A dashed outline marks a part that is proposed and still has to be "
             "verified on the bench.", mark_fields=False)
    diagram = blocks.system(blocks.summarised(project), "TB", box_cross=1.45, gap_main=0.42, gap_cross=0.14, size=8.5)
    factor = min(1.0, TEXT_WIDTH / diagram.width)
    doc.figure(scene.to_png(diagram, work / "system.png"), diagram.width * factor, f"System block diagram of {project.title}")
    rows = []
    for component in project.components:
        rail = str((component.get("power") or {}).get("rail", "none"))
        supply = {"none": "From its signal pin", "external": "External supply"}.get(rail, rail_label(project.registry, rail))
        detail = " · ".join(str(component[k]) for k in ("bus", "address") if component.get(k))
        rows.append([str(component.get("name", component["id"])), str(component.get("kind", "other")).title() + (f" ({detail})" if detail else ""),
                     supply, STATUS_TEXT.get(str(component.get("status", "confirmed")), str(component.get("status"))),
                     str(component.get("note") or "")])
    doc.table(["Component", "Type", "Supply", "Evidence", "Notes"], rows, [1.3, 0.8, 0.9, 1.0, 2.0], caption="Components of the system", size=9)
    doc.heading("Power", 2)
    doc.para(str(sheet["power"]))

    doc.heading("6 Bill of materials", 1)
    doc.table(["Item", "Qty", "Purpose", "Part number and supplier", "Unit cost"],
              [[str(i[0]), str(i[1]), str(i[2]), "[Part and supplier]", "[Cost]"] for i in sheet.get("bom") or []],
              [1.9, 0.5, 1.5, 1.3, 0.7], caption="Bill of materials", size=9)

    doc.heading("7 Electronic circuit diagrams", 1)
    if circuit_view and circuit_view.exists():
        doc.para(f"Figure {doc.figures + 1} is the circuit view generated from `nanokit.yaml`: every wire runs from a NanoKit Pin to a "
                 "component pin. The animated, interactive version is `images/circuit-view.svg` in the project folder and in Circuit Studio.",
                 mark_fields=False)
        doc.figure(circuit_view, TEXT_WIDTH, f"Circuit view of {project.title} on {BOARD_NAME}")
    else:
        doc.para("The circuit view of this project is the file `images/circuit-view.svg` in the project folder; open it in a browser or in "
                 "Circuit Studio. [Insert a picture of it here, or your own schematic.]")
    signal = [p for p in project.pins if not p.power]
    power = [p for p in project.pins if p.power]
    doc.table(["Component", "Component pin", "NanoKit pin", "UMT VR", "Direction", "Purpose and electrical notes"],
              [[p.component, p.pin, p.board, p.vr, p.direction, p.note] for p in signal], [1.3, 0.9, 1.1, 0.5, 0.8, 1.9],
              caption="Signal connections", size=8.5)
    doc.table(["Component", "Component pin", "NanoKit pin", "Purpose"], [[p.component, p.pin, p.board, p.note] for p in power],
              [1.5, 1.0, 1.4, 2.4], caption="Supply and ground connections", size=8.5)
    doc.para("The UMT VR column gives the virtual register address of each pin from the board registry. On this development board "
             "the addresses are virtual and are listed for traceability only; the firmware uses the GPIO numbers.", size=9.5, colour=MUTED)
    doc.heading("Wiring notes", 2)
    doc.bullets([str(item) for item in sheet.get("wiring_notes") or []])
    doc.heading("Wiring order", 2)
    doc.numbers([str(item) for item in sheet.get("wiring_order") or []])

    doc.heading("8 Software architecture", 1)
    doc.para(str(sheet["software"]).strip() if sheet.get("software") else
             "The firmware separates decisions from hardware access. The decision logic lives in a header under `include/` that does not "
             "touch any pin, so the same code runs on the board and in a test program on a computer. `src/main.cpp` owns the pins, the "
             "timing and the states." + (" The web interface is a set of separate files in `web_control/`, stored on the board in a LittleFS "
                                         "partition and served by the firmware; no file is loaded from the internet." if project.web else ""))
    doc.table(["File", "Role"], [[f"`{name}`", role] for name, role in firmware_files(project.folder)], [1.6, 3.4],
              caption="Source files of the reference implementation", size=9)
    doc.table(["Feature", "Status in the reference implementation"],
              [[str(f[0]), FEATURE_TEXT.get(str(f[1]), str(f[1]))] for f in sheet.get("features") or []], [2.6, 2.4],
              caption="Features and their verification status", size=9.5)
    doc.heading("Interface", 2)
    doc.markdown(str(sheet.get("interface") or ""))

    doc.heading("9 Algorithms and mathematical explanations", 1)
    for item in sheet.get("theory") or []:
        doc.heading(str(item["name"]), 2)
        doc.para(str(item["text"]))
        doc.equations([str(e) for e in item.get("equations") or []])
    doc.heading("Flowchart", 2)
    chart, factor = flow.fitted(str(sheet["flowchart"]), TEXT_WIDTH, 8.3)
    doc.para(f"Figure {doc.figures + 1} shows the control flow of the firmware. Dashed lines return to an earlier step.", mark_fields=False, keep=True)
    doc.figure(scene.to_png(chart, work / "flowchart.png"), chart.width * factor, f"Control flow of {project.title}")
    doc.heading("Pseudocode", 2)
    doc.code(str(sheet.get("pseudocode") or ""))

    doc.heading("10 Implementation methodology", 1)
    doc.heading("Build and upload", 2)
    steps = ["Install Visual Studio Code with the PlatformIO extension, or PlatformIO Core.",
             f"Open the folder `{project.relative}`.",
             "`pio run` builds the firmware with the platform version pinned in `platformio.ini`.",
             "`pio run --target upload` writes the firmware to the board over USB."]
    if project.web:
        steps += ["`pio run --target buildfs` packs the files of `web_control/` into a LittleFS image, and `pio run --target uploadfs` writes it "
                  "to the board. This second upload is needed once and again after every change in `web_control/`."]
    steps += ["`pio device monitor` opens the Serial Monitor at 115200 baud."]
    doc.numbers(steps)
    doc.para("The repository builds every project with PlatformIO in GitHub Actions. Check the current result there before you rely on it, "
             "and record the result of your own build: [Build date, PlatformIO version, result].")
    doc.heading("First run", 2)
    doc.numbers([str(item) for item in sheet.get("first_run") or []])
    doc.heading("Logic test on a computer", 2)
    doc.para("The decision logic is tested without a board. From the project folder:")
    doc.code(str(sheet.get("host_test") or ""))
    doc.para("This test covers the calculations and decisions only. It does not prove that the wiring, the timing or the sensors behave as assumed.")

    doc.heading("11 Experimental methodology", 1)
    doc.para("Each experiment states what is measured and the criterion it is judged by. Agree the open criteria with your supervisor before "
             "you measure, and keep the conditions of every run.")
    doc.table(["ID", "Experiment", "Procedure", "Quantity to measure", "Acceptance criterion"],
              [[str(c) for c in row] for row in sheet.get("experiments") or []], [0.4, 1.0, 1.7, 1.4, 1.1], caption="Experiment plan", size=9)
    doc.heading("Equipment", 2)
    doc.para("[List the instruments you used with their range and resolution: multimeter, ruler, stopwatch, oscilloscope, reference sensor.]")
    doc.heading("Safety", 2)
    doc.bullets([str(item) for item in sheet.get("safety") or []])

    doc.heading("12 Calibration procedures", 1)
    doc.numbers([str(item) for item in sheet.get("calibration") or []])
    doc.table(["Parameter", "Value used", "How it was obtained", "Date"], [["[Parameter]", "[Value and unit]", "[Method]", "[Date]"] for _ in range(4)],
              [1.4, 1.0, 2.0, 0.8], caption="Calibration record")

    doc.heading("13 Test results", 1)
    doc.heading("Checks made on the reference implementation", 2)
    doc.para("These are the only checks that come with the reference implementation. None of them was made on hardware.")
    doc.table(["Feature", "Check"], [[str(f[0]), FEATURE_TEXT.get(str(f[1]), str(f[1]))] for f in sheet.get("features") or []], [2.6, 2.4],
              caption="Verification status of the reference implementation", size=9.5)
    doc.heading("Results of this project", 2)
    doc.para("Enter only values you measured yourself. Leave a row empty rather than estimate it.")
    for row in sheet.get("experiments") or []:
        doc.table(["Run", "Conditions", f"Measured: {row[3]}", "Criterion met?"],
                  [[str(n), "[Conditions]", "[Value and unit]", "[Yes / No]"] for n in (1, 2, 3)], [0.4, 1.7, 2.1, 0.9],
                  caption=f"Results of {row[0]} - {row[1]}", size=9.5)

    doc.heading("14 Discussion", 1)
    doc.bullets(["[Compare each result with its acceptance criterion. Which ones were met, which were not, and by how much?]",
                 "[Explain the differences between the expected and the measured behaviour. What are the main sources of error?]",
                 "[Which design decision would you change after the experiments, and why?]",
                 "[How do your results compare with the sources in your literature review?]"])

    doc.heading("15 Limitations", 1)
    doc.para("Limitations of the reference implementation:")
    doc.bullets([str(item) for item in sheet.get("limitations") or []])
    doc.para("[Add the limitations of your own build and of your measurements.]")

    doc.heading("16 Conclusion", 1)
    doc.para("[State what was built, what was measured and whether the objectives of section 4 were met. Base every statement on a result of section 13.]")

    doc.heading("17 Future improvements", 1)
    doc.bullets([str(item) for item in sheet.get("future_work") or []])
    doc.para("[Add the improvements your own results point to.]")

    doc.heading("References", 1)
    doc.numbers([f"Amine Saoud ibn al-Bashir, Pro_Amine LLC. NanoKit ESP32 repository: {project.title} (reference implementation). "
                 f"{source_url}. License {LICENSE_NAME}. [Date you accessed it].",
                 "[Add every source you cite, in the citation style your institution requires.]"])

    doc.heading("Appendix A: Troubleshooting", 1, page_break=True)
    doc.table(["Symptom", "What to check"], [[str(a), str(b)] for a, b in sheet.get("troubleshooting") or []], [1.6, 3.4], size=9.5)
    doc.heading("Appendix B: License and attribution", 1)
    doc.para(f"The reference implementation, its documents and this report structure are part of the NanoKit ESP32 repository, {CREDIT}, "
             f"published under {LICENSE_NAME}. Work derived from it keeps this notice and the same license. Mark your own changes as yours.",
             mark_fields=False)
    doc.heading("Appendix C: Your material", 1)
    doc.para("[Photographs of your build, raw measurement tables, the source code you added or changed.]")

    doc.footer(project.title, f"Built on the NanoKit ESP32 reference implementation · {CREDIT}")
    doc.ask_word_to_update_fields()
    doc.save(target)
    return target
