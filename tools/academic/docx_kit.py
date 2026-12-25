# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Small writing kit on top of python-docx: styles, tables, figures, fields and lists for the project report."""
from __future__ import annotations

import datetime
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

INK = "1B2A41"          # Headings and table headers.
MUTED = "5B6779"
TINT = "EEF3F9"         # Background of table header alternatives and note boxes.
BODY_FONT = "Calibri"
CODE_FONT = "Courier New"
MATH_FONT = "Cambria Math"
TEXT_WIDTH = 6.27       # A4 with 2.54 cm margins, in inches.
_INLINE = re.compile(r"(`[^`]+`|\[[^\[\]]+\])")


def _shade(element, fill: str) -> None:
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), fill)
    element.append(shading)


class Report:
    """One Word document. Methods add content in reading order."""

    def __init__(self, title: str) -> None:
        self.doc = Document()
        self.figures = 0
        self.tables = 0
        self.headings: list[tuple[int, str]] = []
        self._list_base: int | None = None
        section = self.doc.sections[0]
        section.page_width, section.page_height = Mm(210), Mm(297)
        section.left_margin = section.right_margin = Mm(25.4)
        section.top_margin = section.bottom_margin = Mm(25.4)
        self._styles()
        properties = self.doc.core_properties
        properties.title = title
        properties.created = properties.modified = datetime.datetime(2026, 1, 1)
        properties.last_modified_by = ""
        properties.revision = 1

    # ------------------------------------------------------------------------------------------------ styles
    def _styles(self) -> None:
        styles = self.doc.styles

        def font(style, name: str, size: float, bold: bool | None = None, colour: str | None = None, italic: bool | None = None) -> None:
            style.font.name = name
            style.font.size = Pt(size)
            if bold is not None:
                style.font.bold = bold
            if italic is not None:
                style.font.italic = italic
            if colour:
                style.font.color.rgb = RGBColor.from_string(colour)
            fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
            for attribute in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                fonts.set(qn(attribute), name)
            for theme in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
                if fonts.get(qn(theme)) is not None:
                    del fonts.attrib[qn(theme)]

        normal = styles["Normal"]
        font(normal, BODY_FONT, 11)
        normal.paragraph_format.space_after = Pt(6)
        normal.paragraph_format.line_spacing = 1.1
        for name, size, before, after in (("Heading 1", 17, 20, 8), ("Heading 2", 13, 14, 5), ("Heading 3", 11.5, 10, 4)):
            style = styles[name]
            font(style, BODY_FONT, size, True, INK, False)
            style.paragraph_format.space_before = Pt(before)
            style.paragraph_format.space_after = Pt(after)
            style.paragraph_format.keep_with_next = True
        font(styles["Title"], BODY_FONT, 26, True, INK)
        styles["Title"].paragraph_format.space_after = Pt(6)
        border = styles["Title"].element.find(qn("w:pPr"))
        if border is not None and border.find(qn("w:pBdr")) is not None:      # The template draws a line under the title.
            border.remove(border.find(qn("w:pBdr")))
        font(styles["Subtitle"], BODY_FONT, 14, False, MUTED, False)
        font(styles["Caption"], BODY_FONT, 9.5, False, MUTED, True)
        styles["Caption"].paragraph_format.space_after = Pt(10)
        for name in ("List Bullet", "List Number"):
            font(styles[name], BODY_FONT, 11)
            styles[name].paragraph_format.space_after = Pt(3)
        code = styles.add_style("Code Block", 1)
        code.base_style = normal
        font(code, CODE_FONT, 8.5)
        code.paragraph_format.space_after = Pt(0)
        code.paragraph_format.line_spacing = 1.0
        code.paragraph_format.left_indent = Inches(0.1)
        equation = styles.add_style("Equation", 1)
        equation.base_style = normal
        font(equation, MATH_FONT, 10.5)
        equation.paragraph_format.left_indent = Inches(0.4)
        equation.paragraph_format.space_after = Pt(3)

    # ----------------------------------------------------------------------------------------------- inline text
    def runs(self, paragraph, text: str, bold: bool = False, italic: bool = False, size: float | None = None,
             colour: str | None = None, mark_fields: bool = True) -> None:
        """Add text. `code` is set in the code font; a [bracketed field] is highlighted for the student."""
        for piece in _INLINE.split(str(text)):
            if not piece:
                continue
            is_code = piece.startswith("`") and piece.endswith("`")
            is_field = mark_fields and piece.startswith("[") and piece.endswith("]")
            run = paragraph.add_run(piece[1:-1] if is_code else piece)
            run.bold, run.italic = bold or None, italic or None
            if size:
                run.font.size = Pt(size)
            if colour:
                run.font.color.rgb = RGBColor.from_string(colour)
            if is_code:
                run.font.name = CODE_FONT
                run.font.size = Pt((size or 11) - 1.5)
                fonts = run._element.get_or_add_rPr().get_or_add_rFonts()
                for attribute in ("w:ascii", "w:hAnsi", "w:cs"):
                    fonts.set(qn(attribute), CODE_FONT)
            if is_field:
                run.font.highlight_color = WD_COLOR_INDEX.YELLOW

    def para(self, text: str = "", style: str | None = None, align: str | None = None, keep: bool = False, **look):
        paragraph = self.doc.add_paragraph(style=style)
        if text:
            self.runs(paragraph, text, **look)
        if align == "center":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if keep:
            paragraph.paragraph_format.keep_with_next = True
        return paragraph

    def heading(self, text: str, level: int = 1, page_break: bool = False):
        paragraph = self.doc.add_heading(text, level)
        paragraph.paragraph_format.page_break_before = page_break
        self.headings.append((level, text))
        return paragraph

    def page_break(self) -> None:
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def bullets(self, items: list[str]) -> None:
        for item in items:
            self.runs(self.doc.add_paragraph(style="List Bullet"), item)

    def numbers(self, items: list[str]) -> None:
        """A numbered list that starts again at 1."""
        numbering = self.doc.part.numbering_part.numbering_definitions._numbering
        if self._list_base is None:
            style_num = self.doc.styles["List Number"].element.find(qn("w:pPr")).find(qn("w:numPr")).find(qn("w:numId")).get(qn("w:val"))
            for num in numbering.findall(qn("w:num")):
                if num.get(qn("w:numId")) == style_num:
                    self._list_base = int(num.find(qn("w:abstractNumId")).get(qn("w:val")))
        fresh = numbering.add_num(self._list_base)
        override = fresh.add_lvlOverride(ilvl=0)
        override.add_startOverride(1)
        for item in items:
            paragraph = self.doc.add_paragraph(style="List Number")
            num_pr = paragraph._p.get_or_add_pPr().get_or_add_numPr()
            num_pr.get_or_add_ilvl().val = 0
            num_pr.get_or_add_numId().val = fresh.numId
            self.runs(paragraph, item)

    # ---------------------------------------------------------------------------------------------------- fields
    def field(self, paragraph, code: str, shown: str, **look) -> None:
        """A Word field such as PAGE, SEQ or TOC with the text to show until Word updates it."""
        for kind in ("begin", "instr", "separate", "text", "end"):
            run = paragraph.add_run()
            if look.get("size"):
                run.font.size = Pt(look["size"])
            if look.get("colour"):
                run.font.color.rgb = RGBColor.from_string(look["colour"])
            if kind == "instr":
                instruction = OxmlElement("w:instrText")
                instruction.set(qn("xml:space"), "preserve")
                instruction.text = f" {code} "
                run._r.append(instruction)
            elif kind == "text":
                run.text = shown
            else:
                mark = OxmlElement("w:fldChar")
                mark.set(qn("w:fldCharType"), kind)
                if kind == "begin" and code.startswith("TOC"):
                    mark.set(qn("w:dirty"), "true")
                run._r.append(mark)

    def caption(self, kind: str, text: str) -> None:
        counter = self.figures if kind == "Figure" else self.tables
        paragraph = self.doc.add_paragraph(style="Caption")
        paragraph.add_run(f"{kind} ")
        self.field(paragraph, f"SEQ {kind} \\* ARABIC", str(counter))
        self.runs(paragraph, f": {text}", mark_fields=False)

    # ----------------------------------------------------------------------------------------------- larger blocks
    def figure(self, image: Path, width: float, caption: str) -> None:
        self.figures += 1
        paragraph = self.doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.keep_with_next = True
        paragraph.paragraph_format.space_after = Pt(4)
        paragraph.add_run().add_picture(str(image), width=Inches(min(width, TEXT_WIDTH)))
        self.caption("Figure", caption)

    def table(self, headers: list[str], rows: list[list[str]], widths: list[float], caption: str | None = None, size: float = 9.5,
              header_fill: str = INK):
        """A table across the text width. `widths` are relative; the caption goes above it."""
        if caption:
            self.tables += 1
            self.caption("Table", caption)
            self.doc.paragraphs[-1].paragraph_format.keep_with_next = True
            self.doc.paragraphs[-1].paragraph_format.space_after = Pt(4)
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        properties = table._tbl.tblPr                      # table.autofit = False already wrote the fixed layout.
        margins = OxmlElement("w:tblCellMar")
        for side, value in (("top", 50), ("left", 80), ("bottom", 50), ("right", 80)):
            edge = OxmlElement(f"w:{side}")
            edge.set(qn("w:w"), str(value))
            edge.set(qn("w:type"), "dxa")
            margins.append(edge)
        look = properties.find(qn("w:tblLook"))            # The schema fixes the order: cell margins come before tblLook.
        if look is not None:
            look.addprevious(margins)
        else:
            properties.append(margins)
        total = sum(widths)
        inches = [TEXT_WIDTH * w / total for w in widths]

        def fill(row, values: list[str], header: bool) -> None:
            row_properties = row._tr.get_or_add_trPr()
            row_properties.append(OxmlElement("w:cantSplit"))
            if header:
                row_properties.append(OxmlElement("w:tblHeader"))
            for cell, value, width in zip(row.cells, values, inches):
                cell.width = Inches(width)
                paragraph = cell.paragraphs[0]
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = 1.0
                for index, line in enumerate(str(value).split("\n")):
                    if index:
                        paragraph = cell.add_paragraph()
                        paragraph.paragraph_format.space_after = Pt(0)
                        paragraph.paragraph_format.line_spacing = 1.0
                    self.runs(paragraph, line, bold=header, size=size, colour="FFFFFF" if header else None, mark_fields=not header)
                if header:
                    _shade(cell._tc.get_or_add_tcPr(), header_fill)

        fill(table.rows[0], headers, True)
        for values in rows:
            fill(table.add_row(), [str(v) for v in values], False)
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        return table

    def note(self, title: str, lines: list[str]) -> None:
        """A tinted box with guidance for the student. It is meant to be deleted before submission."""
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        cell = table.rows[0].cells[0]
        cell.width = Inches(TEXT_WIDTH)
        _shade(cell._tc.get_or_add_tcPr(), TINT)
        first = cell.paragraphs[0]
        first.paragraph_format.space_after = Pt(3)
        self.runs(first, title, bold=True, size=10, colour=INK, mark_fields=False)
        for line in lines:
            paragraph = cell.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(3)
            self.runs(paragraph, line, size=10, mark_fields=False)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def code(self, text: str) -> None:
        lines = str(text).rstrip("\n").split("\n")
        for index, line in enumerate(lines):
            paragraph = self.doc.add_paragraph(style="Code Block")
            _shade(paragraph._p.get_or_add_pPr(), "F4F5F7")
            paragraph.add_run(line if line else " ")
            if index == len(lines) - 1:
                paragraph.paragraph_format.space_after = Pt(8)

    def equations(self, lines: list[str]) -> None:
        for line in lines:
            self.doc.add_paragraph(style="Equation").add_run(str(line))

    def markdown(self, text: str, table_widths: list[float] | None = None) -> None:
        """Paragraphs, `code` and pipe tables of a design-sheet text."""
        for block in re.split(r"\n\s*\n", str(text).strip()):
            lines = [line.strip() for line in block.strip().split("\n") if line.strip()]
            if lines and all(line.startswith("|") for line in lines):
                cells = [[c.strip() for c in line.strip("|").split("|")] for line in lines if not re.match(r"^\|[\s:|-]+\|?$", line)]
                widths = table_widths if table_widths and len(table_widths) == len(cells[0]) else [1.0] + [2.2] * (len(cells[0]) - 1)
                self.table(cells[0], cells[1:], widths)
            elif lines:
                self.para(" ".join(lines))

    def toc(self) -> None:
        paragraph = self.doc.add_paragraph()
        shown = "Update this field in Word (right-click, Update Field) to build the table of contents with page numbers."
        self.field(paragraph, 'TOC \\o "1-2" \\h \\z \\u', shown, colour=MUTED)

    def footer(self, left: str, credit: str) -> None:
        section = self.doc.sections[0]
        footer = section.footer
        paragraph = footer.paragraphs[0]
        paragraph.paragraph_format.space_after = Pt(0)
        self.runs(paragraph, f"{left}  ·  Page ", size=8.5, colour=MUTED, mark_fields=False)
        self.field(paragraph, "PAGE", "1", size=8.5, colour=MUTED)
        second = footer.add_paragraph()
        second.paragraph_format.space_after = Pt(0)
        self.runs(second, credit, size=7.5, colour=MUTED, mark_fields=False)

    def ask_word_to_update_fields(self) -> None:
        """Word then offers to refresh the table of contents and the numbers when the file is opened."""
        settings = self.doc.settings.element
        update = OxmlElement("w:updateFields")
        update.set(qn("w:val"), "true")
        later = ("w:hdrShapeDefaults", "w:footnotePr", "w:endnotePr", "w:compat", "w:docVars", "w:rsids", "m:mathPr", "w:attachedSchema",
                 "w:themeFontLang", "w:clrSchemeMapping", "w:doNotIncludeSubdocsInStats", "w:doNotAutoCompressPictures", "w:forceUpgrade",
                 "w:captions", "w:readModeInkLockDown", "w:smartTagType", "w:schemaLibrary", "w:shapeDefaults", "w:doNotEmbedSmartTags",
                 "w:decimalSymbol", "w:listSeparator")
        anchor = next((child for child in settings if any(child.tag == qn(name) for name in later)), None)
        if anchor is not None:                             # The schema fixes the order of the settings.
            anchor.addprevious(update)
        else:
            settings.append(update)
        zoom = settings.find(qn("w:zoom"))
        if zoom is not None and zoom.get(qn("w:percent")) is None:
            zoom.set(qn("w:percent"), "100")               # The template of python-docx leaves this required attribute out.

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(str(path))
