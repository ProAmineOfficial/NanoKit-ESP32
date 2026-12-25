# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""A drawing described once and rendered twice: as a picture for Word and as editable shapes for PowerPoint.

All coordinates are inches from the top left corner of the scene. `step` says in which build step an item
appears; the PowerPoint renderer puts every step in its own group so the slide can reveal them one by one.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# Width of a character as a share of the font size. Slightly wider than Calibri, close to Arial,
# so a line that fits here also fits in Word, PowerPoint and LibreOffice.
_NARROW = set("iljtfrI.,:;'|!()[] ")
_WIDE = set("mwMW@%")


def text_width(text: str, size: float) -> float:
    """Estimated width of `text` in inches at `size` points."""
    units = 0.0
    for char in text:
        if char in _NARROW:
            units += 0.30
        elif char in _WIDE:
            units += 0.86
        elif char.isupper():
            units += 0.66
        elif char.isdigit():
            units += 0.56
        else:
            units += 0.53
    return units * size / 72


def text_lines(text: str, width: float, size: float) -> list[str]:
    """Break `text` into lines no wider than `width` inches."""
    lines: list[str] = []
    for paragraph in str(text).split("\n"):
        current = ""
        for word in paragraph.split():
            trial = f"{current} {word}".strip()
            if current and text_width(trial, size) > width:
                lines.append(current)
                current = word
            else:
                current = trial
        lines.append(current)
    return lines or [""]


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float
    text: str
    shape: str = "process"            # process | terminal | decision | io | card
    fill: str = "FFFFFF"
    line: str = "44546A"
    color: str = "1B2A41"
    size: float = 10.0
    step: int = 0
    sub: str = ""                     # Second, smaller line under the text.
    dashed: bool = False
    bold: bool = False
    text_w: float = 0.0               # Width of the text block when it is narrower than the shape (diamond, parallelogram).


@dataclass
class Line:
    points: list[tuple[float, float]]
    color: str = "44546A"
    width: float = 1.25               # points
    dashed: bool = False
    step: int = 0
    arrow_end: bool = True
    arrow_start: bool = False


@dataclass
class Label:
    x: float
    y: float
    text: str
    size: float = 9.0
    color: str = "44546A"
    anchor: str = "l"                 # l | c | r : which point of the text sits on x
    step: int = 0
    bold: bool = False


@dataclass
class Scene:
    width: float
    height: float
    items: list = field(default_factory=list)
    steps: int = 1


# ------------------------------------------------------------------------------------------------ picture (Pillow)

_FONT_FILES = {False: ("calibri.ttf", "Carlito-Regular.ttf", "arial.ttf", "Arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"),
               True: ("calibrib.ttf", "Carlito-Bold.ttf", "arialbd.ttf", "Arial Bold.ttf", "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf")}


def _font(pixels: int, bold: bool = False):
    from PIL import ImageFont
    for name in _FONT_FILES[bold]:
        try:
            return ImageFont.truetype(name, pixels)
        except OSError:
            continue
    return ImageFont.load_default(pixels)


def _rgb(colour: str) -> tuple[int, int, int]:
    return tuple(int(colour[i:i + 2], 16) for i in (0, 2, 4))


def _outline(box: Box) -> list[tuple[float, float]]:
    """Corner points of the shapes that are polygons."""
    x, y, w, h = box.x, box.y, box.w, box.h
    if box.shape == "decision":
        return [(x + w / 2, y), (x + w, y + h / 2), (x + w / 2, y + h), (x, y + h / 2)]
    skew = min(0.16, w * 0.12)
    return [(x + skew, y), (x + w, y), (x + w - skew, y + h), (x, y + h)]


def _dashes(points: list[tuple[float, float]], dash: float, gap: float) -> list[list[tuple[float, float]]]:
    pieces: list[list[tuple[float, float]]] = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        length = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        position = 0.0
        while position < length:
            end = min(position + dash, length)
            pieces.append([(x0 + (x1 - x0) * position / length, y0 + (y1 - y0) * position / length),
                           (x0 + (x1 - x0) * end / length, y0 + (y1 - y0) * end / length)])
            position = end + gap
    return pieces


def to_png(scene: Scene, path: Path, dpi: int = 200) -> Path:
    """Draw the scene as a PNG. It is drawn at twice the size and reduced, which smooths the edges."""
    from PIL import Image, ImageDraw

    scale = dpi * 2
    image = Image.new("RGB", (max(2, round(scene.width * scale)), max(2, round(scene.height * scale))), "white")
    draw = ImageDraw.Draw(image)

    def px(point: tuple[float, float]) -> tuple[float, float]:
        return (point[0] * scale, point[1] * scale)

    for item in (i for i in scene.items if isinstance(i, Line)):
        colour = _rgb(item.color)
        width = max(2, round(item.width / 72 * scale))
        segments = _dashes(item.points, 0.07, 0.05) if item.dashed else [item.points]
        for segment in segments:
            draw.line([px(p) for p in segment], fill=colour, width=width, joint="curve")
        for tip, tail, wanted in ((item.points[-1], item.points[-2], item.arrow_end), (item.points[0], item.points[1], item.arrow_start)):
            if not wanted:
                continue
            dx, dy = tip[0] - tail[0], tip[1] - tail[1]
            length = (dx * dx + dy * dy) ** 0.5 or 1.0
            ux, uy = dx / length, dy / length
            head, half = 0.085, 0.04
            base = (tip[0] - ux * head, tip[1] - uy * head)
            draw.polygon([px(tip), px((base[0] - uy * half, base[1] + ux * half)), px((base[0] + uy * half, base[1] - ux * half))], fill=colour)

    for item in (i for i in scene.items if isinstance(i, Box)):
        edge = max(2, round(1.1 / 72 * scale))
        fill, line = _rgb(item.fill), _rgb(item.line)
        if item.shape in ("decision", "io"):
            draw.polygon([px(p) for p in _outline(item)], fill=fill, outline=line, width=edge)
        else:
            radius = (item.h / 2 if item.shape == "terminal" else 0.07) * scale
            box = [item.x * scale, item.y * scale, (item.x + item.w) * scale, (item.y + item.h) * scale]
            draw.rounded_rectangle(box, radius=radius, fill=fill, outline=None if item.dashed else line, width=edge)
            if item.dashed:
                corners = [(item.x, item.y), (item.x + item.w, item.y), (item.x + item.w, item.y + item.h), (item.x, item.y + item.h), (item.x, item.y)]
                for segment in _dashes(corners, 0.06, 0.045):
                    draw.line([px(p) for p in segment], fill=line, width=edge)
        font = _font(round(item.size / 72 * scale), item.bold or bool(item.sub))
        small = _font(round((item.size - 1.5) / 72 * scale))
        lines = [(text, font) for text in item.text.split("\n")] + ([(text, small) for text in item.sub.split("\n")] if item.sub else [])
        step = item.size * 1.22 / 72 * scale
        top = (item.y + item.h / 2) * scale - step * len(lines) / 2
        for index, (text, used) in enumerate(lines):
            width = draw.textlength(text, font=used)
            draw.text(((item.x + item.w / 2) * scale - width / 2, top + index * step + step * 0.08), text, font=used, fill=_rgb(item.color))

    for item in (i for i in scene.items if isinstance(i, Label)):
        font = _font(round(item.size / 72 * scale), item.bold)
        width = draw.textlength(item.text, font=font)
        height = item.size * 1.2 / 72 * scale
        left = item.x * scale - (width if item.anchor == "r" else width / 2 if item.anchor == "c" else 0)
        top = item.y * scale - height / 2
        pad = 0.02 * scale
        draw.rectangle([left - pad, top, left + width + pad, top + height], fill="white")
        draw.text((left, top), item.text, font=font, fill=_rgb(item.color))

    path.parent.mkdir(parents=True, exist_ok=True)
    small = image.resize((image.width // 2, image.height // 2), Image.LANCZOS)
    # A diagram has few colours: a 128-colour palette keeps the smooth edges and makes the file three times smaller.
    small.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, dpi=(dpi, dpi), optimize=True)
    return path


# ------------------------------------------------------------------------------------- editable shapes (PowerPoint)

def flat(shape) -> None:
    """Remove the shadow a shape takes from the theme, for PowerPoint and for LibreOffice."""
    from pptx.oxml.ns import qn
    shape.shadow.inherit = False
    style = shape._element.find(qn("p:style"))
    if style is not None and style.find(qn("a:effectRef")) is not None:
        style.find(qn("a:effectRef")).set("idx", "0")


def to_slide(scene: Scene, shapes, left: float, top: float, clicks: int = 0, font: str = "Calibri") -> list:
    """Draw the scene as native shapes. Returns one group per build step (or one group for everything)."""
    from pptx.dml.color import RGBColor
    from pptx.enum.dml import MSO_LINE
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu, Inches, Pt

    kinds = {"process": MSO_SHAPE.ROUNDED_RECTANGLE, "card": MSO_SHAPE.ROUNDED_RECTANGLE, "terminal": MSO_SHAPE.ROUNDED_RECTANGLE,
             "decision": MSO_SHAPE.DIAMOND, "io": MSO_SHAPE.PARALLELOGRAM}
    buckets = max(1, min(clicks or 1, scene.steps))

    def bucket(step: int) -> int:
        return min(buckets - 1, step * buckets // max(scene.steps, 1))

    groups = [shapes.add_group_shape() for _ in range(buckets)]
    for index, group in enumerate(groups):
        group.name = f"Build step {index + 1}"

    def emu(value: float, origin: float) -> int:
        return int(Inches(value + origin))

    for item in (i for i in scene.items if isinstance(i, Line)):
        target = groups[bucket(item.step)].shapes
        points = [(emu(x, left), emu(y, top)) for x, y in item.points]
        builder = target.build_freeform(points[0][0], points[0][1])
        builder.add_line_segments(points[1:], close=False)
        shape = builder.convert_to_shape()
        shape.name = "Connector"
        shape.fill.background()
        shape.line.color.rgb = RGBColor.from_string(item.color)
        shape.line.width = Pt(item.width)
        flat(shape)
        if item.dashed:
            shape.line.dash_style = MSO_LINE.DASH
        ln = shape.line._get_or_add_ln()
        for tag, wanted in (("a:headEnd", item.arrow_start), ("a:tailEnd", item.arrow_end)):
            if wanted:
                end = ln.makeelement(qn(tag), {"type": "triangle", "w": "med", "len": "med"})
                ln.append(end)

    for item in (i for i in scene.items if isinstance(i, Box)):
        target = groups[bucket(item.step)].shapes
        shape = target.add_shape(kinds[item.shape], emu(item.x, left), emu(item.y, top), Inches(item.w), Inches(item.h))
        shape.name = item.text.split("\n")[0][:40] or "Box"
        if item.shape in ("process", "card"):
            shape.adjustments[0] = min(0.5, 0.07 / max(min(item.w, item.h), 0.01))
        elif item.shape == "terminal":
            shape.adjustments[0] = 0.5
        elif item.shape == "io":
            shape.adjustments[0] = min(0.16, item.w * 0.12) / item.h
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(item.fill)
        shape.line.color.rgb = RGBColor.from_string(item.line)
        shape.line.width = Pt(1.0)
        flat(shape)
        if item.dashed:
            shape.line.dash_style = MSO_LINE.DASH
        if item.text_w:                    # PowerPoint keeps text in the middle of a diamond: use a text box of our own width.
            holder = target.add_textbox(emu(item.x + (item.w - item.text_w) / 2, left), emu(item.y, top), Inches(item.text_w), Inches(item.h))
            holder.name = f"Text of {shape.name}"[:40]
            frame = holder.text_frame
            frame.margin_left = frame.margin_right = Emu(0)
        else:
            frame = shape.text_frame
            frame.margin_left = frame.margin_right = Inches(0.04)
        frame.word_wrap = True
        frame.vertical_anchor = MSO_ANCHOR.MIDDLE
        frame.margin_top = frame.margin_bottom = Inches(0.02)
        first = True
        for text, size, bold in [(item.text.replace("\n", " "), item.size, item.bold or bool(item.sub))] + ([(item.sub.replace("\n", " "), item.size - 1.5, False)] if item.sub else []):
            paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
            first = False
            paragraph.alignment = PP_ALIGN.CENTER
            run = paragraph.add_run()
            run.text = text
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.name = font
            run.font.color.rgb = RGBColor.from_string(item.color)

    for item in (i for i in scene.items if isinstance(i, Label)):
        target = groups[bucket(item.step)].shapes
        width = text_width(item.text, item.size) + 0.1
        height = item.size * 1.25 / 72 + 0.02
        x = item.x - (width if item.anchor == "r" else width / 2 if item.anchor == "c" else 0)
        box = target.add_textbox(emu(x, left), emu(item.y - height / 2, top), Inches(width), Inches(height))
        box.name = f"Label {item.text}"[:40]
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        frame = box.text_frame
        frame.word_wrap = False
        frame.margin_left = frame.margin_right = Inches(0.03)
        frame.margin_top = frame.margin_bottom = Emu(0)
        paragraph = frame.paragraphs[0]
        paragraph.alignment = PP_ALIGN.CENTER
        run = paragraph.add_run()
        run.text = item.text
        run.font.size = Pt(item.size)
        run.font.bold = item.bold
        run.font.name = font
        run.font.color.rgb = RGBColor.from_string(item.color)

    kept = []
    for group in groups:                       # A step without items would be an empty group: remove it.
        if len(group.shapes) == 0:
            group._element.getparent().remove(group._element)
        else:
            kept.append(group)
    return kept
