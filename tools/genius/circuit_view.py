#!/usr/bin/env python3
# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""NanoKit Circuit View: an animated wiring picture drawn from a project's hardware manifest.

`generate.py` turns `nanokit.yaml` into a small model (nodes, components, pins, links) and calls
`render()`. The result is one self-contained SVG per project:

  * the real top-view artwork of NanoKit Integrated ESP32, with all 40 header pads numbered
    (Pin 1 top-left, Pin 20 bottom-left, Pin 21 bottom-right, Pin 40 top-right);
  * one card per component, placed beside the pads it uses;
  * one wire per connection, routed in its own lane, coloured by what it carries
    (signal out, signal in, bidirectional, 3V3, 5V, GND) and animated in the direction of flow;
  * dashed wires for hardware that is still Proposed or Blocked.

Everything is plain SVG + CSS, with the artwork embedded, so GitHub shows it inside a README
without scripts. Layout is deterministic: the same manifest always gives the same file.
"""
from __future__ import annotations

from typing import Any
from xml.sax.saxutils import escape

W = 1280                 # canvas width
CX = W / 2
CARD_W = 300
LEFT_X = 40
RIGHT_X = W - 40 - CARD_W
HEAD = 46                # card header height
ROW = 26                 # one pin row
BOARD_TOP = 70           # board offset inside a section
PAD_PITCH = 30.0         # distance between two header pads on screen

COLORS = {
    "out": "#4dd4ff", "in": "#ffd166", "bi": "#c792ea",
    "v33": "#ff9f43", "v5": "#ff5c6c", "gnd": "#a9b6c7", "none": "#5b6b80",
}
KIND_COLORS = {
    "sensor": "#ad8cff", "actuator": "#f0a560", "driver": "#f0a24a", "display": "#e3a0ed",
    "storage": "#9fb0c8", "comm": "#4ed6c4", "power": "#7ccd91", "node": "#66d4ff", "other": "#b0b8c6",
}
STATUS_COLORS = {"confirmed": "#59d98e", "proposed": "#e0c45b", "blocked": "#ef747d"}
# 20 x 20 icons, one per component kind.
ICONS = {
    "sensor": '<circle cx="10" cy="12" r="2.2"/><path d="M5.2 8.2a6.8 6.8 0 0 1 9.6 0M2.6 5.6a10.4 10.4 0 0 1 14.8 0" fill="none"/>',
    "actuator": '<circle cx="10" cy="10" r="3.4" fill="none"/><path d="M10 2.5v3M10 14.5v3M2.5 10h3M14.5 10h3M4.7 4.7l2.1 2.1M13.2 13.2l2.1 2.1M4.7 15.3l2.1-2.1M13.2 6.8l2.1-2.1" fill="none"/>',
    "driver": '<rect x="5" y="5" width="10" height="10" rx="1.6" fill="none"/><path d="M7.5 2.5v2.5M12.5 2.5v2.5M7.5 15v2.5M12.5 15v2.5M2.5 7.5h2.5M2.5 12.5h2.5M15 7.5h2.5M15 12.5h2.5" fill="none"/>',
    "display": '<path d="M10 2.6a5 5 0 0 1 3 9v2.2H7v-2.2a5 5 0 0 1 3-9zM7.6 16.4h4.8" fill="none"/>',
    "storage": '<path d="M5 3h7l3 3v11H5z" fill="none"/><path d="M7.5 3v3.5M10 3v3.5M12 4.2v2.3" fill="none"/>',
    "comm": '<path d="M10 17V9" fill="none"/><circle cx="10" cy="7.4" r="1.6"/><path d="M6 11a5.6 5.6 0 0 1 0-7.2M14 11a5.6 5.6 0 0 0 0-7.2" fill="none"/>',
    "power": '<path d="M11.4 2.4L4.8 11h4.4l-1 6.6L15.2 9h-4.4z" fill="none"/>',
    "node": '<rect x="3" y="5" width="14" height="10" rx="2" fill="none"/><path d="M6 8.5h3M6 11.5h8" fill="none"/>',
    "other": '<path d="M10 2.6l6.4 3.7v7.4L10 17.4l-6.4-3.7V6.3z" fill="none"/>',
}
SIGNAL_WORD = {"out": "OUT", "in": "IN", "bi": "I/O", "v33": "3V3", "v5": "5V", "gnd": "GND", "none": "-"}


def esc(value: Any) -> str:
    return escape(str(value), {'"': "&quot;"})


def trunc(value: Any, limit: int) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= limit else text[: max(1, limit - 1)].rstrip() + "…"


def n(value: float) -> str:
    """Compact number for SVG attributes."""
    text = f"{value:.1f}"
    return text[:-2] if text.endswith(".0") else text


def wrap(text: str, width: int, max_lines: int) -> list[str]:
    words, lines, line = " ".join(str(text).split()).split(" "), [], ""
    for word in words:
        if len(line) + len(word) + 1 <= width or not line:
            line = (line + " " + word).strip()
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = trunc(lines[-1] + " …", width)
    return lines


def signal_class(pin: dict[str, Any]) -> str:
    rail = pin.get("rail")
    if rail == "GND":
        return "gnd"
    if rail == "3V3":
        return "v33"
    if rail == "5V":
        return "v5"
    if rail or pin.get("gpio") is None:
        return "none"
    return {"out": "out", "in": "in"}.get(str(pin.get("dir") or "in"), "bi")


def rounded_path(points: list[tuple[float, float]], radius: float = 8.0) -> tuple[str, float]:
    """SVG path through `points` with rounded corners, and its length."""
    pts = [points[0]]
    for point in points[1:]:
        if abs(point[0] - pts[-1][0]) > 0.05 or abs(point[1] - pts[-1][1]) > 0.05:
            pts.append(point)
    if len(pts) == 1:
        pts.append((pts[0][0] + 0.1, pts[0][1]))
    d = [f"M{n(pts[0][0])} {n(pts[0][1])}"]
    length = 0.0
    for i in range(1, len(pts)):
        ax, ay = pts[i - 1]
        bx, by = pts[i]
        seg = abs(bx - ax) + abs(by - ay)
        length += seg
        if i == len(pts) - 1:
            d.append(f"L{n(bx)} {n(by)}")
            continue
        cx, cy = pts[i + 1]
        nxt = abs(cx - bx) + abs(cy - by)
        r = min(radius, seg / 2, nxt / 2)
        ux, uy = (bx - ax) / seg, (by - ay) / seg
        vx, vy = (cx - bx) / nxt, (cy - by) / nxt
        d.append(f"L{n(bx - ux * r)} {n(by - uy * r)}Q{n(bx)} {n(by)} {n(bx + vx * r)} {n(by + vy * r)}")
    return "".join(d), length


class Section:
    """Layout and drawing of one firmware node: one board, its components and its wires."""

    def __init__(self, node: dict[str, Any], art: dict[str, Any], oy: float, uid: str):
        self.node, self.art, self.oy, self.uid = node, art, oy, uid
        pads = art["pads"]
        self.scale = PAD_PITCH / ((pads[20][1] - pads[1][1]) / 19.0)
        stem = art["stem"]
        self.bx = CX - (stem["left"] + stem["right"]) / 2 * self.scale
        self.by = oy + BOARD_TOP
        self.stem_l = self.bx + stem["left"] * self.scale
        self.stem_r = self.bx + stem["right"] * self.scale
        self.stem_top = self.by + stem["top"] * self.scale
        self.board_bottom = self.by + art["height"] * self.scale
        self.cards: list[dict[str, Any]] = []
        self.groups: list[dict[str, Any]] = []
        self.used: dict[int, str] = {}
        self.bottom = self.board_bottom

    # ------------------------------------------------------------ geometry
    def pad(self, header: int) -> tuple[float, float]:
        x, y = self.art["pads"][header]
        return self.bx + x * self.scale, self.by + y * self.scale

    @staticmethod
    def side_of(header: int) -> str:
        return "L" if header <= 20 else "R"

    def rail_pad(self, rail: str, side: str, counter: dict[str, int]) -> int:
        if rail == "GND":
            return 12 if side == "L" else 31
        if rail == "5V":
            return 11 if side == "L" else 32
        counter["3V3"] = counter.get("3V3", 0) + 1          # both 3V3 pads sit on the left header
        return 13 if counter["3V3"] % 2 else 14

    # -------------------------------------------------------------- layout
    def layout(self) -> None:
        components = self.node["components"]
        heights = {"L": 0.0, "R": 0.0}
        for comp in components:
            score = 0
            for pin in comp["pins"]:
                if pin.get("header"):
                    score += 2 if pin["header"] <= 20 else -2
                elif pin.get("rail") == "3V3":
                    score += 1
            wired = any(pin.get("header") or pin.get("rail") in ("GND", "3V3", "5V") for pin in comp["pins"])
            rows = len(comp["pins"])
            height = HEAD + rows * ROW + 10 + 16 * len(comp["links"]) + (54 * ((len(comp["chips"]) + 1) // 2) + 6 if comp["chips"] else 0)
            if score == 0:                                    # no preference: keep the two columns balanced
                side = "L" if heights["L"] <= heights["R"] else "R"
            else:
                side = "L" if score > 0 else "R"
            heights[side] += height + 16
            self.cards.append({"comp": comp, "side": side, "h": height, "wired": wired})

        counter: dict[str, int] = {}
        for card in self.cards:
            ys = []
            for pin in card["comp"]["pins"]:
                rail = pin.get("rail")
                if rail in ("GND", "3V3", "5V"):
                    pin["pad"] = self.rail_pad(rail, card["side"], counter)
                elif pin.get("header"):
                    pin["pad"] = int(pin["header"])
                else:
                    pin["pad"] = None
                if pin["pad"]:
                    ys.append(self.pad(pin["pad"])[1])
            card["want"] = sum(ys) / len(ys) if ys else None      # rows keep the manifest order: the order on the real part

        by_id = {c["comp"]["id"]: c for c in self.cards}
        for card in self.cards:                               # a part with no board pins sits under the part it hangs on
            partner = by_id.get(card["comp"].get("partner") or "")
            if card["want"] is None and partner is not None and partner["want"] is not None:
                card["side"], card["want"] = partner["side"], partner["want"] + 0.5
        for side, x0 in (("L", LEFT_X), ("R", RIGHT_X)):
            column = [c for c in self.cards if c["side"] == side]
            column.sort(key=lambda c: (c["want"] is None, c["want"] or 0))
            y = self.stem_top - 6
            for card in column:
                top = y if (card["want"] is None or not card["wired"]) else max(y, card["want"] - (HEAD + len(card["comp"]["pins"]) * ROW / 2))
                card["x"], card["y"] = x0, top
                y = top + card["h"] + 16
                self.bottom = max(self.bottom, top + card["h"])
            # pull the column up when it overflows far below the board and there is room above
            overflow = (y - 16) - self.board_bottom
            if overflow > 0 and column:
                slack = column[0]["y"] - (self.stem_top - 6)
                shift = min(overflow, slack)
                if shift > 0:
                    for card in column:
                        card["y"] -= shift
                    self.bottom = max(self.board_bottom, max(c["y"] + c["h"] for c in self.cards if "y" in c))

        # connections, grouped per pad and terminal side so one net shares one lane
        groups: dict[tuple[int, str], dict[str, Any]] = {}
        for card in self.cards:
            term_x = card["x"] + CARD_W if card["side"] == "L" else card["x"]
            for index, pin in enumerate(card["comp"]["pins"]):
                pin["ty"] = card["y"] + HEAD + index * ROW + ROW / 2
                pin["tx"] = term_x
                if not pin["pad"]:
                    continue
                key = (pin["pad"], card["side"])
                group = groups.setdefault(key, {"pad": pin["pad"], "pside": self.side_of(pin["pad"]), "tside": card["side"], "conns": []})
                group["conns"].append({"pin": pin, "card": card})
                self.used[pin["pad"]] = signal_class(pin)
        self.groups = [groups[key] for key in sorted(groups)]
        self.assign_lanes()

    def lane_x(self, side: str, index: int, count: int) -> float:
        zone = 136.0
        step = min(12.0, zone / max(1, count))
        return (self.stem_l - 40 - index * step) if side == "L" else (self.stem_r + 40 + index * step)

    def segments(self, group: dict[str, Any], lanes: dict[str, list[int]], bottoms: list[int]) -> list[list[tuple[float, float]]]:
        gid = id(group)
        px, py = self.pad(group["pad"])
        paths = []
        tl = self.lane_x(group["tside"], lanes[group["tside"]].index(gid), len(lanes[group["tside"]]))
        if group["pside"] == group["tside"]:
            for conn in group["conns"]:
                pin = conn["pin"]
                paths.append([(px, py), (tl, py), (tl, pin["ty"]), (pin["tx"], pin["ty"])])
        else:
            pl = self.lane_x(group["pside"], lanes[group["pside"]].index(gid), len(lanes[group["pside"]]))
            yb = self.board_bottom + 18 + bottoms.index(gid) * 11
            for conn in group["conns"]:
                pin = conn["pin"]
                paths.append([(px, py), (pl, py), (pl, yb), (tl, yb), (tl, pin["ty"]), (pin["tx"], pin["ty"])])
        return paths

    def crossings(self, lanes: dict[str, list[int]], bottoms: list[int]) -> int:
        horizontal, vertical = [], []
        for group in self.groups:
            gid = id(group)
            for path in self.segments(group, lanes, bottoms):
                for (ax, ay), (bx, by) in zip(path, path[1:]):
                    if abs(ay - by) < 0.05:
                        horizontal.append((gid, min(ax, bx), max(ax, bx), ay))
                    else:
                        vertical.append((gid, ax, min(ay, by), max(ay, by)))
        total = 0
        for g1, x1, x2, y in horizontal:
            for g2, x, y1, y2 in vertical:
                if g1 != g2 and x1 + 0.5 < x < x2 - 0.5 and y1 + 0.5 < y < y2 - 0.5:
                    total += 2
            for g2, u1, u2, v in horizontal:
                if g1 < g2 and abs(y - v) < 5 and min(x2, u2) - max(x1, u1) > 4:
                    total += 1           # two different nets drawn on top of each other
        return total

    def assign_lanes(self) -> None:
        def travel(group: dict[str, Any]) -> float:
            py = self.pad(group["pad"])[1]
            return sum(abs(c["pin"]["ty"] - py) for c in group["conns"]) / len(group["conns"])

        lanes = {"L": [], "R": []}
        bottoms: list[int] = []
        for group in sorted(self.groups, key=lambda g: (travel(g), g["pad"])):
            lanes[group["tside"]].append(id(group))
            if group["pside"] != group["tside"]:
                lanes[group["pside"]].append(id(group))
                bottoms.append(id(group))
        best = self.crossings(lanes, bottoms)
        for _ in range(12):                                   # adjacent swaps until no pass improves
            improved = False
            for order in (lanes["L"], lanes["R"], bottoms):
                for i in range(len(order) - 1):
                    if best == 0:
                        break
                    order[i], order[i + 1] = order[i + 1], order[i]
                    score = self.crossings(lanes, bottoms)
                    if score < best:
                        best, improved = score, True
                    else:
                        order[i], order[i + 1] = order[i + 1], order[i]
            if not improved:
                break
        self.lanes, self.bottoms = lanes, bottoms
        if bottoms:
            self.bottom = max(self.bottom, self.board_bottom + 18 + len(bottoms) * 11)

    # ------------------------------------------------------------- drawing
    def draw(self) -> str:
        out: list[str] = []
        art, s = self.art, self.scale
        bw, bh = art["width"] * s, art["height"] * s
        stem = art["stem"]
        out.append(f'<g class="section" data-node="{esc(self.node["id"])}">')

        # title block of the node (top-left) --------------------------------
        tx, ty = LEFT_X, self.oy + 36
        out.append(f'<text x="{tx}" y="{n(ty)}" class="kicker">NANOKIT CIRCUIT VIEW</text>')
        line_y = ty + 34
        for line in wrap(self.node["title"], 29, 2):          # long names continue on a second line
            out.append(f'<text x="{tx}" y="{n(line_y)}" class="title">{esc(line)}</text>')
            line_y += 30
        line_y -= 4
        for line in wrap(self.node["subtitle"], 54, 4):
            out.append(f'<text x="{tx}" y="{n(line_y)}" class="sub">{esc(line)}</text>')
            line_y += 19
        wires = sum(len(g["conns"]) for g in self.groups)
        chips = [f'{len(self.cards)} component{"" if len(self.cards) == 1 else "s"}', f'{wires} wire{"" if wires == 1 else "s"}']
        if self.node.get("wifi"):
            chips.append("Wi-Fi")
        cxp = tx
        for label in chips:
            width = 16 + len(label) * 6.6
            out.append(f'<rect x="{n(cxp)}" y="{n(line_y + 2)}" width="{n(width)}" height="22" rx="11" class="chip"/>'
                       f'<text x="{n(cxp + width / 2)}" y="{n(line_y + 17)}" class="chiptext" text-anchor="middle">{esc(label)}</text>')
            cxp += width + 8
        if self.used:
            pins = ", ".join(f"Pin {h}" for h in sorted(self.used))
            py_ = line_y + 46
            for i, line in enumerate(wrap("Pads in use: " + pins, 56, 3)):
                out.append(f'<text x="{tx}" y="{n(py_ + i * 16)}" class="mute">{esc(line)}</text>')

        # board: vector fallback, then the real artwork ----------------------
        out.append('<g class="board">')
        out.append(f'<rect x="{n(self.stem_l)}" y="{n(self.stem_top - 14)}" width="{n(self.stem_r - self.stem_l)}" height="{n(self.board_bottom - self.stem_top + 14)}" rx="16" class="pcb"/>')
        out.append(f'<rect x="{n(self.bx + 6 * s)}" y="{n(self.by + 100 * s)}" width="{n(bw - 12 * s)}" height="{n((stem["top"] - 100) * s + 6)}" rx="18" class="pcb"/>')
        for header in range(1, 41):                           # visible only if a viewer cannot show the embedded artwork
            px, py = self.pad(header)
            out.append(f'<circle cx="{n(px)}" cy="{n(py)}" r="5.5" class="hole"/>')
        out.append(f'<use href="#cv-board" x="{n(self.bx)}" y="{n(self.by)}"/>')
        out.append("</g>")

        # USB tag and Wi-Fi waves ----------------------------------------------
        ux, uy = self.bx + art["usb"][0] * s, self.by + art["usb"][1] * s
        out.append(f'<path d="M{n(ux - 6)} {n(uy)}H{n(ux - 44)}" class="hint"/><text x="{n(ux - 50)}" y="{n(uy - 3)}" class="mute" text-anchor="end">USB</text>'
                   f'<text x="{n(ux - 50)}" y="{n(uy + 11)}" class="tiny" text-anchor="end">power · upload · Serial Monitor</text>')
        ax, ay = self.bx + art["antenna"][0] * s, self.by + art["antenna"][1] * s
        if self.node.get("wifi"):
            for i, radius in enumerate((16, 28, 40)):
                out.append(f'<path d="M{n(ax - radius * 0.72)} {n(ay - 18 - radius * 0.72)}A{radius} {radius} 0 0 1 {n(ax + radius * 0.72)} {n(ay - 18 - radius * 0.72)}" class="wave" style="animation-delay:{n(i * 0.35)}s"/>')

        # actors linked to the node (browser, PC, other nodes) -------------------
        actor_x, actor_y = RIGHT_X + 70, self.oy + 34
        for actor in self.node["actors"][:4]:
            out.append(f'<g class="actor"><rect x="{n(actor_x)}" y="{n(actor_y)}" width="230" height="58" rx="12" class="actorbox"/>'
                       f'<text x="{n(actor_x + 14)}" y="{n(actor_y + 23)}" class="cardname">{esc(trunc(actor["name"], 30))}</text>'
                       f'<text x="{n(actor_x + 14)}" y="{n(actor_y + 42)}" class="tiny">{esc(trunc(actor["label"], 40))}</text>'
                       f'<path d="M{n(actor_x)} {n(actor_y + 29)}C{n(actor_x - 50)} {n(actor_y + 29)} {n(ax + 60)} {n(ay - 30)} {n(ax + 8)} {n(ay - 6)}" class="link"/></g>')
            actor_y += 68

        # pad numbers 1-40 -----------------------------------------------------
        out.append('<g class="pads">')
        for header in range(1, 41):
            px, py = self.pad(header)
            left = header <= 20
            lx = self.stem_l - 9 if left else self.stem_r + 9
            cls = self.used.get(header)
            if cls:
                out.append(f'<g class="pad on" data-pin="{header}"><circle cx="{n(px)}" cy="{n(py)}" r="7.5" fill="none" stroke="{COLORS[cls]}" stroke-width="2"/>'
                           f'<circle cx="{n(px)}" cy="{n(py)}" r="7.5" fill="none" stroke="{COLORS[cls]}" stroke-width="2" class="pulse"/>'
                           f'<text x="{n(lx)}" y="{n(py + 4)}" class="padno on" text-anchor="{"end" if left else "start"}" fill="{COLORS[cls]}">{header}</text></g>')
            else:
                out.append(f'<text x="{n(lx)}" y="{n(py + 3.5)}" class="padno" text-anchor="{"end" if left else "start"}" data-pin="{header}">{header}</text>')
        out.append("</g>")

        # wires ------------------------------------------------------------------
        out.append('<g class="wires">')
        order = 0
        total = max(1, sum(len(g["conns"]) for g in self.groups))
        for group in self.groups:
            paths = self.segments(group, self.lanes, self.bottoms)
            for conn, points in zip(group["conns"], paths):
                pin, comp = conn["pin"], conn["card"]["comp"]
                cls = signal_class(pin)
                status = pin.get("status", "confirmed")
                d, length = rounded_path(points)
                color = COLORS[cls]
                dash = ' stroke-dasharray="7 6"' if status == "proposed" else (' stroke-dasharray="3 6"' if status == "blocked" else "")
                flow = "" if status == "blocked" else (
                    f'<path d="{d}" class="flow f-{"in" if cls in ("in", "gnd") else ("bi" if cls == "bi" else "out")}" stroke="{color}"/>')
                gpio = "" if pin.get("gpio") is None else f' data-gpio="{pin["gpio"]}"'
                out.append(f'<g class="wire s-{status}" data-pin="{group["pad"]}"{gpio} data-component="{esc(comp["id"])}" data-label="{esc(pin["label"])}" data-signal="{cls}" data-order="{order}">'
                           f'<path d="{d}" class="halo" stroke="{color}" style="animation-delay:{n(order * 0.7)}s;animation-duration:{n(total * 0.7 + 2.1)}s"/>'
                           f'<path d="{d}" class="base" stroke="{color}"{dash}/>{flow}'
                           f'<circle cx="{n(points[-1][0])}" cy="{n(points[-1][1])}" r="4.2" fill="{color}" class="term"/></g>')
                order += 1
            if len(group["conns"]) > 1:                     # junction dots where a net branches
                for conn, points in zip(group["conns"], paths):
                    jx, jy = points[-2]
                    out.append(f'<circle cx="{n(jx)}" cy="{n(jy)}" r="3" fill="{COLORS[signal_class(conn["pin"])]}"/>')
        out.append("</g>")

        # component cards ---------------------------------------------------------
        for card in self.cards:
            out.append(self.draw_card(card))
        # invisible targets over the 40 pads, used by the interactive Circuit Studio page
        for header in range(1, 41):
            px, py = self.pad(header)
            out.append(f'<circle cx="{n(px)}" cy="{n(py)}" r="12" class="hit" data-pin="{header}"/>')
        out.append("</g>")
        return "\n".join(out)

    def draw_card(self, card: dict[str, Any]) -> str:
        comp, x, y, h, side = card["comp"], card["x"], card["y"], card["h"], card["side"]
        kind = comp["kind"] if comp["kind"] in KIND_COLORS else "other"
        kc, status = KIND_COLORS[kind], comp["status"]
        dashed = ' stroke-dasharray="7 5"' if status != "confirmed" else ""
        status_word = {"confirmed": "Confirmed", "proposed": "Proposed", "blocked": "Blocked / TODO"}[status]
        out = [f'<g class="card s-{status}" data-component="{esc(comp["id"])}" data-name="{esc(comp["name"])}">',
               f'<rect x="{n(x)}" y="{n(y)}" width="{CARD_W}" height="{n(h)}" rx="14" class="cardbox" stroke="{kc}"{dashed}/>',
               f'<path d="M{n(x + 14)} {n(y)}h{CARD_W - 28}a14 14 0 0 1 14 14v{HEAD - 14}h-{CARD_W}v-{HEAD - 14}a14 14 0 0 1 14-14z" fill="{kc}" opacity="0.13"/>',
               f'<g transform="translate({n(x + 14)} {n(y + 13)})" class="icon" stroke="{kc}" fill="{kc}">{ICONS[kind]}</g>',
               f'<text x="{n(x + 44)}" y="{n(y + 21)}" class="cardname">{esc(trunc(comp["name"], 33))}</text>',
               f'<circle cx="{n(x + 48)}" cy="{n(y + 34)}" r="3.5" fill="{STATUS_COLORS[status]}"/>',
               f'<text x="{n(x + 57)}" y="{n(y + 38)}" class="tiny">{esc(kind.title())} · {esc(status_word)}</text>']
        for index, pin in enumerate(comp["pins"]):
            ry = y + HEAD + index * ROW
            cls = signal_class(pin)
            color = COLORS[cls]
            if index:
                out.append(f'<path d="M{n(x + 12)} {n(ry)}h{CARD_W - 24}" class="rule"/>')
            if pin["pad"]:
                if pin.get("rail"):
                    tag = f'Pin {pin["pad"]} · {pin["rail"]}'
                else:
                    tag = f'Pin {pin["pad"]} / GPIO{pin["gpio"]}'
            elif pin.get("rail"):
                tag = "external supply" if pin["rail"] != "none" else "no supply pin"
            else:
                tag = "not assigned yet"
            name = trunc(pin["label"], 20)
            if pin.get("warn"):
                name = trunc(pin["label"], 12) + " ⚠ " + pin["warn"]
            word = SIGNAL_WORD[cls] if pin["pad"] else ""
            if side == "L":
                out.append(f'<text x="{n(x + 16)}" y="{n(ry + 17)}" class="pin">{esc(name)}</text>'
                           f'<text x="{n(x + CARD_W - 14)}" y="{n(ry + 17)}" class="tag" text-anchor="end" fill="{color}">{esc(tag)}</text>')
            else:
                out.append(f'<text x="{n(x + 14)}" y="{n(ry + 17)}" class="tag" fill="{color}">{esc(tag)}</text>'
                           f'<text x="{n(x + CARD_W - 16)}" y="{n(ry + 17)}" class="pin" text-anchor="end">{esc(name)}</text>')
            if word and cls in ("out", "in", "bi"):
                wx = x + CARD_W - 14 - len(tag) * 6.3 - 30 if side == "L" else x + 14 + len(tag) * 6.3 + 6
                out.append(f'<rect x="{n(wx)}" y="{n(ry + 6)}" width="26" height="14" rx="4" fill="{color}" opacity="0.16"/>'
                           f'<text x="{n(wx + 13)}" y="{n(ry + 16.5)}" class="word" text-anchor="middle" fill="{color}">{word}</text>')
        fy = y + HEAD + len(comp["pins"]) * ROW + 6
        for link in comp["links"]:
            out.append(f'<text x="{n(x + 16)}" y="{n(fy + 10)}" class="tiny">{esc(trunc(link, 46))}</text>')
            fy += 16
        for index, chip in enumerate(comp["chips"]):
            cx_ = x + 12 + (index % 2) * 140
            cy_ = fy + 6 + (index // 2) * 54
            out.append(f'<rect x="{n(cx_)}" y="{n(cy_)}" width="136" height="46" rx="10" class="actorbox"/>'
                       f'<text x="{n(cx_ + 10)}" y="{n(cy_ + 19)}" class="pin">{esc(trunc(chip["name"], 19))}</text>'
                       f'<text x="{n(cx_ + 10)}" y="{n(cy_ + 35)}" class="tiny">{esc(trunc(chip["label"], 22))}</text>')
        out.append("</g>")
        return "\n".join(out)


STYLE = """
.bg{fill:#0b1220}.frame{fill:none;stroke:#1d2a3d;stroke-width:1.5}
text{font-family:ui-sans-serif,system-ui,-apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;fill:#e8eef6}
.kicker{font-size:11px;font-weight:700;letter-spacing:2.4px;fill:#4dd4ff}
.title{font-size:25px;font-weight:700;fill:#f6f9fd}.sub{font-size:13px;fill:#b3c0d1}
.mute{font-size:11.5px;fill:#8ea0b6}.tiny{font-size:10.5px;fill:#8ea0b6}
.chip{fill:#13233a;stroke:#27405f}.chiptext{font-size:11px;font-weight:600;fill:#cfe3f7}
.pcb{fill:#7a1d22;stroke:#b3323a;stroke-width:1.5}.hole{fill:#d9b56a;stroke:#5a1418;stroke-width:1.5}.hit{fill:#fff;fill-opacity:0}
.hint{stroke:#5b6b80;stroke-width:1.2;stroke-dasharray:3 4;fill:none}
.padno{font-size:10px;fill:#5f7188;font-weight:600}.padno.on{font-size:12px;font-weight:800}
.cardbox{fill:#101b2d;stroke-width:1.6}.cardname{font-size:13.5px;font-weight:700;fill:#f2f6fb}
.icon{stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.pin{font-size:12px;fill:#dbe4ef}.tag{font-size:11.5px;font-weight:700}.word{font-size:8.5px;font-weight:800}
.rule{stroke:#1c2a40;stroke-width:1}
.actorbox{fill:#141c33;stroke:#9ea9ff;stroke-width:1.3;stroke-dasharray:5 4}
.link{fill:none;stroke:#9ea9ff;stroke-width:1.8;stroke-dasharray:2 7;stroke-linecap:round;animation:flowOut 1.6s linear infinite}
.wave{fill:none;stroke:#4ed6c4;stroke-width:2.2;stroke-linecap:round;opacity:.25;animation:wave 1.8s ease-in-out infinite}
.base{fill:none;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round;opacity:.78}
.flow{fill:none;stroke-width:2.8;stroke-linecap:round;stroke-dasharray:1.5 16.5;filter:brightness(1.7)}
.f-out{animation:flowOut 1.25s linear infinite}.f-in{animation:flowIn 1.25s linear infinite}
.f-bi{animation:flowOut 1.25s linear infinite alternate}
.halo{fill:none;stroke-width:9;stroke-linecap:round;stroke-linejoin:round;opacity:0;animation-name:spot;animation-timing-function:ease-in-out;animation-iteration-count:infinite}
.pulse{opacity:0;transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}
.legend text{font-size:11.5px;fill:#b3c0d1}.foot{font-size:11px;fill:#7f90a6}
@keyframes flowOut{to{stroke-dashoffset:-18}}
@keyframes flowIn{to{stroke-dashoffset:18}}
@keyframes spot{0%,12%,100%{opacity:0}3%,8%{opacity:.34}}
@keyframes pulse{0%{opacity:.9;transform:scale(1)}100%{opacity:0;transform:scale(2.3)}}
@keyframes wave{0%,100%{opacity:.18}50%{opacity:.95}}
@media (prefers-reduced-motion:reduce){.flow,.halo,.pulse,.wave,.link{animation:none}}
"""

LEGEND = [("out", "Signal from the board"), ("in", "Signal to the board"), ("bi", "Both directions"),
          ("v33", "3V3 supply"), ("v5", "5 V supply"), ("gnd", "Ground")]


def render(model: dict[str, Any], art: dict[str, Any], embed_data_uri: str) -> str:
    """Return the SVG text for one project."""
    sections: list[Section] = []
    oy = 0.0
    for index, node in enumerate(model["nodes"]):
        section = Section(node, art, oy, f"n{index}")
        section.layout()
        sections.append(section)
        oy = section.bottom + 44
    height = oy + 74
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {n(height)}" width="{W}" height="{n(height)}" role="img" '
           f'aria-labelledby="cv-title cv-desc" data-project="{esc(model["rel"])}">',
           f'<title id="cv-title">Circuit view of {esc(model["name"])} on NanoKit Integrated ESP32</title>',
           f'<desc id="cv-desc">{esc(model["description"])}</desc>',
           f"<style>{STYLE}</style>",
           f'<rect class="bg" width="{W}" height="{n(height)}" rx="18"/>',
           f'<rect class="frame" x="1" y="1" width="{W - 2}" height="{n(height - 2)}" rx="18"/>']
    scale = sections[0].scale
    out.append(f'<defs><image id="cv-board" width="{n(art["width"] * scale)}" height="{n(art["height"] * scale)}" '
               f'preserveAspectRatio="none" href="{embed_data_uri}"/></defs>')
    for index, section in enumerate(sections):
        if index:
            out.append(f'<path d="M40 {n(section.oy - 22)}H{W - 40}" class="rule"/>')
        out.append(section.draw())
    ly = height - 52
    out.append('<g class="legend">')
    lx = 40.0
    for cls, label in LEGEND:
        out.append(f'<path d="M{n(lx)} {n(ly)}h26" stroke="{COLORS[cls]}" stroke-width="3" stroke-linecap="round"/>'
                   f'<text x="{n(lx + 33)}" y="{n(ly + 4)}">{esc(label)}</text>')
        lx += 44 + len(label) * 6.4 + 16
    out.append(f'<path d="M{n(lx)} {n(ly)}h26" stroke="#e0c45b" stroke-width="3" stroke-dasharray="7 6"/><text x="{n(lx + 33)}" y="{n(ly + 4)}">Proposed</text>')
    lx += 44 + 8 * 6.4 + 16
    out.append(f'<path d="M{n(lx)} {n(ly)}h26" stroke="#ef747d" stroke-width="3" stroke-dasharray="3 6"/><text x="{n(lx + 33)}" y="{n(ly + 4)}">Blocked / TODO</text>')
    out.append("</g>")
    out.append(f'<text x="40" y="{n(height - 20)}" class="foot">{esc(model["credit"])}</text>')
    out.append(f'<text x="{W - 40}" y="{n(height - 20)}" class="foot" text-anchor="end">{esc(model["generator"])}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"
