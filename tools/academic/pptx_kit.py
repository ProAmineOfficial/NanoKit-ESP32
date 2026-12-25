# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Small kit on top of python-pptx: theme, slide frames, text, cards, tables, builds and transitions."""
from __future__ import annotations

import datetime
import re
from pathlib import Path
from xml.sax.saxutils import escape

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE, MSO_THEME_COLOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

from .scene import flat, text_lines

NAVY, TINT, AMBER, MUTED, WHITE, INK = "1B2A41", "EEF3F9", "F2A33A", "5B6779", "FFFFFF", "1B2A41"
FONT, MATH_FONT = "Calibri", "Cambria Math"
WIDTH, HEIGHT = 13.333, 7.5
LEFT, RIGHT, TOP, BOTTOM = 0.6, 12.73, 1.5, 6.75          # Content area of a slide, in inches.
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
_FIELD = re.compile(r"(\[[^\[\]]+\])")


class Deck:
    def __init__(self, title: str, footer: str, animations: bool = True) -> None:
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(WIDTH), Inches(HEIGHT)
        self.animations = animations
        self._theme()
        self._master(footer)
        properties = self.prs.core_properties
        properties.title = title
        properties.created = properties.modified = datetime.datetime(2026, 1, 1)
        properties.last_modified_by = ""

    # -------------------------------------------------------------------------------------------- theme and master
    def _theme(self) -> None:
        """Colours of the deck live in the theme, so the whole deck can be restyled in PowerPoint in one place."""
        master_part = self.prs.slide_master.part
        theme = next(rel.target_part for rel in master_part.rels.values() if rel.reltype.endswith("/theme"))
        xml = theme.blob.decode("utf-8")
        colours = {"dk2": NAVY, "lt2": TINT, "accent1": AMBER, "accent2": "1F8A8A", "accent3": "6B5CA5", "accent4": "3C8D5A",
                   "accent5": "C8553D", "accent6": "7A8699"}
        for name, value in colours.items():
            xml = re.sub(rf"(<a:{name}>\s*<a:srgbClr val=\")[0-9A-Fa-f]{{6}}", rf"\g<1>{value}", xml)
        xml = re.sub(r'(<a:clrScheme name=")[^"]*', r"\g<1>NanoKit graduation", xml)
        theme._blob = xml.encode("utf-8")

    def _master(self, footer: str) -> None:
        master = self.prs.slide_master
        for placeholder in master.placeholders:
            kind = placeholder.placeholder_format.type
            name = str(kind)
            if "TITLE" in name:
                placeholder.left, placeholder.top, placeholder.width, placeholder.height = Inches(LEFT), Inches(0.42), Inches(RIGHT - LEFT), Inches(0.9)
            elif "BODY" in name:
                placeholder.left, placeholder.top, placeholder.width, placeholder.height = Inches(LEFT), Inches(TOP), Inches(RIGHT - LEFT), Inches(BOTTOM - TOP)
            else:                                          # Date, footer and number fields of the template are not used.
                placeholder._element.getparent().remove(placeholder._element)
        styles = master._element.find(qn("p:txStyles"))
        level = styles.find(qn("p:titleStyle")).find(qn("a:lvl1pPr"))
        level.set("algn", "l")
        run = level.find(qn("a:defRPr"))
        run.set("sz", "3200")
        run.set("b", "1")
        for child in list(run):
            if child.tag == qn("a:solidFill"):
                run.remove(child)
        run.insert(0, parse_xml(f'<a:solidFill xmlns:a="{A_NS}"><a:schemeClr val="tx2"/></a:solidFill>'))
        title_shape = next(p for p in master.placeholders if "TITLE" in str(p.placeholder_format.type))
        title_shape.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        # Footer and slide number sit on the master, so every slide shows them and they are edited in one place.
        tree = master._element.find(qn("p:cSld")).find(qn("p:spTree"))
        next_id = max(int(e.get("id")) for e in tree.iter(qn("p:cNvPr"))) + 1
        colour = f'<a:solidFill><a:srgbClr val="{MUTED}"/></a:solidFill>'
        number = '<a:fld id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}" type="slidenum"><a:rPr lang="en-US" sz="1000">' + colour + "</a:rPr><a:t>‹#›</a:t></a:fld>"
        text = f'<a:r><a:rPr lang="en-US" sz="1000">{colour}</a:rPr><a:t>{escape(footer)}</a:t></a:r>'
        for name, x, width, align, content in (("Footer", LEFT, 10.9, "l", text), ("Slide number", RIGHT - 1.0, 1.0, "r", number)):
            tree.append(parse_xml(
                f'<p:sp xmlns:p="{P_NS}" xmlns:a="{A_NS}"><p:nvSpPr><p:cNvPr id="{next_id}" name="{name}"/><p:cNvSpPr txBox="1"/><p:nvPr userDrawn="1"/></p:nvSpPr>'
                f'<p:spPr><a:xfrm><a:off x="{int(Inches(x))}" y="{int(Inches(7.0))}"/><a:ext cx="{int(Inches(width))}" cy="{int(Inches(0.3))}"/></a:xfrm>'
                f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
                f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" anchor="t"><a:noAutofit/></a:bodyPr><a:lstStyle/>'
                f'<a:p><a:pPr algn="{align}"/>{content}</a:p></p:txBody></p:sp>'))
            next_id += 1

    # ------------------------------------------------------------------------------------------------------ slides
    def slide(self, title: str, notes: str = ""):
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[5])
        slide.shapes.title.text = title
        self._finish(slide, notes)
        return slide

    def dark(self, notes: str = ""):
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        back = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(WIDTH), Inches(HEIGHT))
        back.name = "Background"
        back.fill.solid()
        back.fill.fore_color.theme_color = MSO_THEME_COLOR.TEXT_2
        back.line.fill.background()
        flat(back)
        self._finish(slide, notes)
        return slide

    def _finish(self, slide, notes: str) -> None:
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
        if self.animations:
            slide._element.append(parse_xml(f'<p:transition xmlns:p="{P_NS}" spd="med"><p:fade/></p:transition>'))

    # -------------------------------------------------------------------------------------------------------- text
    def _write(self, frame, paragraphs: list[tuple], margin: float = 0.05, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
               field_colour: str = "B45309", spacing: float = 6) -> None:
        """paragraphs: (text, size, bold, colour[, font]). A [bracketed field] is coloured for the student."""
        frame.word_wrap = True
        frame.vertical_anchor = anchor
        frame.margin_left = frame.margin_right = Inches(margin)
        frame.margin_top = frame.margin_bottom = Inches(margin / 2)
        first = True
        for item in paragraphs:
            text, size, bold, colour = item[:4]
            font = item[4] if len(item) > 4 else FONT
            paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
            first = False
            paragraph.alignment = align
            paragraph.space_after = Pt(spacing)
            for piece in _FIELD.split(str(text)):
                if not piece:
                    continue
                run = paragraph.add_run()
                run.text = piece
                run.font.size = Pt(size)
                run.font.bold = bold
                run.font.name = font
                is_field = piece.startswith("[") and piece.endswith("]")
                run.font.color.rgb = RGBColor.from_string(field_colour if is_field else colour)

    def text(self, shapes, x: float, y: float, w: float, h: float, paragraphs: list[tuple], name: str = "Text", **look):
        box = shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        box.name = name
        self._write(box.text_frame, paragraphs, **look)
        return box

    def panel(self, shapes, x: float, y: float, w: float, h: float, fill: str | None = TINT, line: str | None = None, name: str = "Panel",
              dashed: bool = False, radius: float = 0.08):
        shape = shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shape.name = name
        shape.adjustments[0] = min(0.5, radius / max(min(w, h), 0.01))
        flat(shape)
        if fill is None:
            shape.fill.background()
        elif fill == TINT:
            shape.fill.solid()
            shape.fill.fore_color.theme_color = MSO_THEME_COLOR.BACKGROUND_2
        elif fill == NAVY:
            shape.fill.solid()
            shape.fill.fore_color.theme_color = MSO_THEME_COLOR.TEXT_2
        else:
            shape.fill.solid()
            shape.fill.fore_color.rgb = RGBColor.from_string(fill)
        if line is None:
            shape.line.fill.background()
        else:
            shape.line.color.rgb = RGBColor.from_string(line)
            shape.line.width = Pt(1.25)
            if dashed:
                shape.line.dash_style = MSO_LINE.DASH
        return shape

    def badge(self, shapes, x: float, y: float, size: float, text: str, fill: str = NAVY, colour: str = WHITE):
        shape = shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(size), Inches(size))
        shape.name = f"Badge {text}"
        shape.fill.solid()
        if fill == NAVY:
            shape.fill.fore_color.theme_color = MSO_THEME_COLOR.TEXT_2
        else:
            shape.fill.fore_color.rgb = RGBColor.from_string(fill)
        shape.line.fill.background()
        flat(shape)
        self._write(shape.text_frame, [(text, round(size * 30), True, colour)], margin=0, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, spacing=0)
        return shape

    def bullets(self, shapes, x: float, y: float, w: float, items: list[str], size: float = 15, colour: str = INK, gap: float = 0.16,
                marker: str = AMBER) -> float:
        """A list with a small round marker per item. Returns the y below the list."""
        for item in items:
            lines = text_lines(item, w - 0.36, size)
            height = len(lines) * size * 1.22 / 72 + 0.06
            dot = shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.04), Inches(y + size * 0.42 / 72), Inches(0.11), Inches(0.11))
            dot.name = "Marker"
            dot.fill.solid()
            dot.fill.fore_color.theme_color = MSO_THEME_COLOR.ACCENT_1 if marker == AMBER else MSO_THEME_COLOR.TEXT_2
            dot.line.fill.background()
            flat(dot)
            self.text(shapes, x + 0.3, y, w - 0.3, height, [(item, size, False, colour)], name="List item", margin=0, spacing=0)
            y += height + gap
        return y

    # ------------------------------------------------------------------------------------------------------ tables
    @staticmethod
    def row_height(values: list[str], widths: list[float], size: float) -> float:
        lines = max(len(text_lines(str(v), w - 0.2, size)) for v, w in zip(values, widths))
        return lines * size * 1.2 / 72 + 0.16

    def table(self, slide, x: float, y: float, headers: list[str], rows: list[list[str]], widths: list[float], size: float = 14):
        heights = [self.row_height(headers, widths, size)] + [self.row_height(r, widths, size) for r in rows]
        frame = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(sum(widths)), Inches(sum(heights)))
        frame.name = "Table"
        table = frame.table
        style = frame._element.graphic.graphicData.tbl.tblPr
        style.set("bandRow", "0")
        style.set("firstRow", "1")
        for index, width in enumerate(widths):
            table.columns[index].width = Inches(width)
        for r, values in enumerate([headers] + rows):
            table.rows[r].height = Inches(heights[r])
            for c, value in enumerate(values):
                cell = table.cell(r, c)
                cell.fill.solid()
                if r == 0:
                    cell.fill.fore_color.theme_color = MSO_THEME_COLOR.TEXT_2
                elif r % 2 == 0:
                    cell.fill.fore_color.theme_color = MSO_THEME_COLOR.BACKGROUND_2
                else:
                    cell.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                cell.margin_left = cell.margin_right = Inches(0.1)
                cell.margin_top = cell.margin_bottom = Inches(0.04)
                frame_text = cell.text_frame
                self._write(frame_text, [(str(value), size, r == 0, WHITE if r == 0 else INK)], margin=0.1, anchor=MSO_ANCHOR.MIDDLE, spacing=0)
        return frame, sum(heights)

    def best_size(self, headers: list[str], rows: list[list[str]], widths: list[float], room: float, sizes=(18, 16, 14)) -> float:
        """The largest text size at which the whole table fits in `room` inches; the smallest one otherwise."""
        for size in sizes:
            if self.row_height(headers, widths, size) + sum(self.row_height(r, widths, size) for r in rows) <= room:
                return size
        return sizes[-1]

    def paged(self, rows: list[list[str]], headers: list[str], widths: list[float], size: float, room: float) -> list[list[list[str]]]:
        """Split rows over slides so that each table fits in `room` inches."""
        pages: list[list[list[str]]] = [[]]
        used = self.row_height(headers, widths, size)
        for row in rows:
            height = self.row_height(row, widths, size)
            if pages[-1] and used + height > room:
                pages.append([])
                used = self.row_height(headers, widths, size)
            pages[-1].append(row)
            used += height
        return pages

    # ---------------------------------------------------------------------------------------------------- builds
    def build(self, slide, clicks: list[list]) -> None:
        """Reveal shapes click by click with a fade. Only groups and pictures are passed in: they need no text build list."""
        clicks = [[s for s in step if s is not None] for step in clicks]
        clicks = [step for step in clicks if step]
        if not self.animations or not clicks:
            return
        counter = [2]

        def next_id() -> int:
            counter[0] += 1
            return counter[0]

        parts = []
        for step in clicks:
            effects = []
            for index, shape in enumerate(step):
                node = "clickEffect" if index == 0 else "withEffect"
                effects.append(
                    f'<p:par><p:cTn id="{next_id()}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" nodeType="{node}">'
                    f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                    f'<p:set><p:cBhvr><p:cTn id="{next_id()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                    f'<p:tgtEl><p:spTgt spid="{shape.shape_id}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
                    f'<p:to><p:strVal val="visible"/></p:to></p:set>'
                    f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{next_id()}" dur="400"/>'
                    f'<p:tgtEl><p:spTgt spid="{shape.shape_id}"/></p:tgtEl></p:cBhvr></p:animEffect>'
                    f'</p:childTnLst></p:cTn></p:par>')
            parts.append(
                f'<p:par><p:cTn id="{next_id()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>'
                f'<p:par><p:cTn id="{next_id()}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                + "".join(effects) + '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')
        timing = (f'<p:timing xmlns:p="{P_NS}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
                  f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
                  + "".join(parts) +
                  '</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
                  '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
                  '</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')
        slide._element.append(parse_xml(timing))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.prs.save(str(path))
