# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""System block diagram of a project, built from nanokit.yaml.

Five layers along the signal flow: outside parts of the inputs, inputs, the controller, outputs, outside parts
of the outputs. `orientation` "LR" suits a slide, "TB" a report page. Every box and wire comes from the
manifest: components, their pins and buses, `externals` and `links`.
"""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from .model import BOARD_NAME, Project
from .scene import Box, Label, Line, Scene, text_lines

INPUT_KINDS = {"sensor", "node", "comm", "storage", "power", "other"}
KIND_FILL = {"sensor": "E3EEFB", "actuator": "FFF0D1", "driver": "FFF0D1", "display": "EFE6FA", "power": "E4F3E5",
             "node": "DFF3F1", "comm": "DFF3F1", "storage": "ECECEC", "other": "ECECEC"}


def _signal_summary(component: dict[str, Any]) -> tuple[str, bool, bool]:
    """Short text for the wire between a component and the controller, and whether data flows in / out of the board."""
    pins = [p for p in component.get("pins") or [] if p.get("gpio") is not None]
    into = any(p.get("dir") in ("in", "bidir") for p in pins)
    out = any(p.get("dir") in ("out", "bidir") for p in pins)
    if component.get("bus"):
        return str(component["bus"]).rstrip("0123456789").upper(), True, True
    if len(pins) == 1:
        kind = str(pins[0].get("type") or "").upper()
        return (kind if kind in {"PWM", "ADC", "UART"} else f"GPIO{pins[0]['gpio']}"), into, out
    if not pins:
        return "", False, False
    return f"{len(pins)} signals", into, out


def summarised(project: Project, limit: int = 9) -> Project:
    """The same project for a drawing that must stay readable when it has many parts.

    Up to `limit` components nothing changes. Above it, parts that are still `blocked` are drawn as one box per
    kind, and the parts of every further firmware node as one box for that node. Nothing is hidden: each box
    says how many parts it stands for, and the component table of the report lists every part by name.
    """
    components = project.components
    if len(components) <= limit:
        return project
    firmwares = [f for f in project.manifest.get("firmware") or [] if f.get("id")]
    main = str(firmwares[0]["id"]) if firmwares else ""
    kept: list[dict[str, Any]] = []
    renamed: dict[str, str] = {}
    blocked: dict[str, list[dict[str, Any]]] = {}
    nodes: dict[str, list[dict[str, Any]]] = {}
    for component in components:
        owner = str(component.get("firmware") or main)
        if owner != main:
            nodes.setdefault(owner, []).append(component)
        elif str(component.get("status", "confirmed")) == "blocked":
            blocked.setdefault(str(component.get("kind", "other")), []).append(component)
        else:
            kept.append(component)
    for kind, members in blocked.items():
        if len(members) == 1:
            kept.append(members[0])
            continue
        box = f"planned_{kind}"
        kept.append({"id": box, "name": f"{len(members)} planned {kind} parts", "kind": kind, "status": "blocked", "pins": [],
                     "summary": "Blocked · listed in the component table"})
        renamed.update({str(m["id"]): box for m in members})
    for firmware in firmwares[1:]:
        members = nodes.get(str(firmware["id"])) or []
        if not members:
            continue
        box = f"node_{firmware['id']}"
        states = {str(m.get("status", "confirmed")) for m in members}
        status = "blocked" if states == {"blocked"} else "proposed" if states - {"confirmed"} else "confirmed"
        kept.append({"id": box, "name": str(firmware.get("name") or firmware["id"]), "kind": "node", "status": status, "pins": [],
                     "summary": f"Second board · {len(members)} parts, {status}"})
        renamed.update({str(m["id"]): box for m in members})
        renamed[str(firmware["id"])] = box
    links: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for link in project.manifest.get("links") or []:
        source, target = renamed.get(str(link["from"]), str(link["from"])), renamed.get(str(link["to"]), str(link["to"]))
        if source == target or (source, target) in seen:
            continue
        seen.add((source, target))
        links.append({**link, "from": source, "to": target})
    manifest = dict(project.manifest)
    manifest["components"], manifest["links"] = kept, links
    return replace(project, manifest=manifest)


def system(project: Project, orientation: str = "LR", box_main: float = 2.0, box_cross: float = 0.9, outer_main: float = 1.65,
           centre_main: float = 1.8, gap_main: float = 0.75, gap_cross: float = 0.2, size: float = 12.0) -> Scene:
    manifest = project.manifest
    lr = orientation == "LR"
    firmware_ids = {str(f["id"]) for f in manifest.get("firmware") or []}
    components = project.components
    layer: dict[str, int] = {c["id"]: (1 if c.get("kind") in INPUT_KINDS else 3) for c in components}
    names = {c["id"]: str(c.get("name", c["id"])) for c in components}
    names.update({e["id"]: str(e.get("name", e["id"])) for e in project.externals})
    links = [l for l in manifest.get("links") or []]
    anchor: dict[str, str] = {}
    note: dict[str, str] = {}
    external_ids = [e["id"] for e in project.externals]
    for _ in range(len(external_ids) + 1):
        for link in links:
            for mine, other in ((link["from"], link["to"]), (link["to"], link["from"])):
                if mine in external_ids and mine not in layer:
                    if other in firmware_ids:
                        layer[mine], anchor[mine] = 2, "@controller"
                    elif other in layer and other not in external_ids:
                        layer[mine], anchor[mine] = (0 if layer[other] == 1 else 4), other
                    elif other in layer:
                        layer[mine], anchor[mine] = layer[other], other
                    else:
                        continue
                    note[mine] = str(link.get("label") or "")
    for external in external_ids:
        if external not in layer:
            layer[external], anchor[external] = 0, ""

    # ---- sizes (main, cross) and text --------------------------------------------------------------------------------
    def box_size(node: str) -> tuple[float, float]:
        return (outer_main if node in external_ids else box_main, box_cross)

    text: dict[str, tuple[str, str]] = {}
    for component in components:
        kind = str(component.get("kind", "other")).title()
        text[component["id"]] = (names[component["id"]], str(component.get("summary") or f"{kind} · {component.get('status', 'confirmed')}"))
    for external in external_ids:
        text[external] = (names[external], note.get(external, ""))
    cross_size: dict[str, float] = {}
    lines: dict[str, list[str]] = {}
    for node, (title, sub) in text.items():
        width = (box_size(node)[0] if lr else box_cross) - 0.14
        lines[node] = text_lines(title, width, size)
        sub_lines = text_lines(sub, width, size - 1.5) if sub else []
        needed = (len(lines[node]) * size * 1.22 + len(sub_lines) * (size - 1.5) * 1.22) / 72 + 0.16
        cross_size[node] = max(needed, box_cross * 0.7) if lr else box_cross
        text[node] = ("\n".join(lines[node]), "\n".join(sub_lines))
    main_size: dict[str, float] = {}
    for node, (title, sub) in text.items():
        if lr:
            main_size[node] = box_size(node)[0]
        else:
            main_size[node] = max((len(title.split("\n")) * size * 1.22 + (len(sub.split("\n")) if sub else 0) * (size - 1.5) * 1.22) / 72 + 0.16, 0.5)

    # ---- cross positions -------------------------------------------------------------------------------------------------
    cross: dict[str, float] = {}

    def stack(nodes: list[str], wanted: list[float] | None = None) -> None:
        if not nodes:
            return
        if wanted is None:
            cursor = 0.0
            for node in nodes:
                cross[node] = cursor + cross_size[node] / 2
                cursor += cross_size[node] + gap_cross
            shift = (cursor - gap_cross) / 2
            for node in nodes:
                cross[node] -= shift
            return
        low, high = list(wanted), list(wanted)
        for i in range(1, len(nodes)):
            low[i] = max(low[i], low[i - 1] + (cross_size[nodes[i - 1]] + cross_size[nodes[i]]) / 2 + gap_cross)
        for i in range(len(nodes) - 2, -1, -1):
            high[i] = min(high[i], high[i + 1] - (cross_size[nodes[i + 1]] + cross_size[nodes[i]]) / 2 - gap_cross)
        for i, node in enumerate(nodes):
            cross[node] = (low[i] + high[i]) / 2

    inputs = [c["id"] for c in components if layer[c["id"]] == 1]
    outputs = [c["id"] for c in components if layer[c["id"]] == 3]
    stack(inputs)
    stack(outputs)

    def wanted_cross(node: str, seen: int = 0) -> float:
        target = anchor.get(node, "")
        if target in cross:
            return cross[target]
        if target in external_ids and seen < 8:
            return wanted_cross(target, seen + 1)
        return 0.0

    for outer in (0, 4):
        nodes = [e for e in external_ids if layer[e] == outer]
        nodes.sort(key=lambda e: (wanted_cross(e), external_ids.index(e)))
        stack(nodes, [wanted_cross(e) for e in nodes])
    spans = [cross[n] - cross_size[n] / 2 for n in cross] + [cross[n] + cross_size[n] / 2 for n in cross]
    lowest, highest = (min(spans), max(spans)) if spans else (-0.6, 0.6)
    beside = [e for e in external_ids if layer[e] == 2]
    controller_low = lowest
    cursor = lowest
    for node in beside:                                    # Parts that talk to the board itself sit before the controller.
        cross[node] = cursor + cross_size[node] / 2
        cursor += cross_size[node] + gap_cross * 2.2
        controller_low = cursor
    controller_high = max(highest, controller_low + 1.2)
    if lr and beside:                                      # Keep the controller as tall as its neighbours.
        shift = controller_low - lowest
        for node in beside:
            cross[node] -= shift
        controller_low = lowest

    # ---- main positions --------------------------------------------------------------------------------------------------
    widths = [outer_main, box_main, centre_main, box_main, outer_main] if lr else None
    used = sorted({layer[n] for n in layer} | {2})
    start: dict[int, float] = {}
    depth: dict[int, float] = {}
    cursor = 0.0
    for index in used:
        if lr:
            depth[index] = widths[index]
        else:
            members = [n for n in layer if layer[n] == index]
            depth[index] = max([main_size[n] for n in members] + ([0.62] if index == 2 else []))
        start[index] = cursor
        cursor += depth[index] + gap_main
    total_main = cursor - gap_main
    main = {n: start[layer[n]] + depth[layer[n]] / 2 for n in layer}
    half_main = {n: (main_size[n] / 2 if not lr else box_size(n)[0] / 2) for n in layer}
    controller_main = start[2] + depth[2] / 2

    margin = 0.08
    all_low = min([controller_low] + [cross[n] - cross_size[n] / 2 for n in cross])
    all_high = max([controller_high] + [cross[n] + cross_size[n] / 2 for n in cross])
    far_links = 0

    def xy(m: float, c: float) -> tuple[float, float]:
        return (m, c) if lr else (c, m)

    scene = Scene(0, 0)
    scene.steps = 4

    def add_box(node: str, m: float, c: float, hm: float, hc: float, title: str, sub: str, fill: str, ink: str, line: str,
                dashed: bool, step: int, shape: str = "card") -> None:
        x, y = xy(m - hm, c - hc)
        w, h = (2 * hm, 2 * hc) if lr else (2 * hc, 2 * hm)
        scene.items.append(Box(x, y, w, h, title, shape, fill=fill, line=line, color=ink, size=size, step=step, sub=sub, dashed=dashed, bold=True))

    # Controller.
    firmware = (manifest.get("firmware") or [{}])[0]
    ctrl_c = (controller_low + controller_high) / 2
    ctrl_hc = (controller_high - controller_low) / 2
    if beside and lr:
        top = max(cross[n] + cross_size[n] / 2 for n in beside) + gap_cross * 1.6
        ctrl_c, ctrl_hc = (top + controller_high) / 2, (controller_high - top) / 2
    title = "\n".join(text_lines(BOARD_NAME, (depth[2] if lr else 2 * ctrl_hc) - 0.16, size + 1))
    sub = "\n".join(text_lines(str(firmware.get("role") or firmware.get("name") or ""), (depth[2] if lr else 2 * ctrl_hc) - 0.16, size - 1.5))
    add_box("@controller", controller_main, ctrl_c, depth[2] / 2, ctrl_hc, title, sub, "1B2A41", "FFFFFF", "1B2A41", False, 0)

    def edge(points: list[tuple[float, float]], step: int, dashed: bool, end: bool, begin: bool, colour: str = "44546A") -> None:
        scene.items.append(Line([xy(*p) for p in points], colour, 1.25, dashed=dashed, step=step, arrow_end=end, arrow_start=begin))

    for component in components:
        node = component["id"]
        proposed = component.get("status", "confirmed") != "confirmed"
        fill = KIND_FILL.get(str(component.get("kind")), "ECECEC")
        step = 1 if layer[node] == 1 else 2
        add_box(node, main[node], cross[node], half_main[node], cross_size[node] / 2, text[node][0], text[node][1], fill, "1B2A41", "44546A", proposed, step)
        summary, into, out = _signal_summary(component)
        if not summary:
            continue
        target_c = min(max(cross[node], ctrl_c - ctrl_hc + 0.12), ctrl_c + ctrl_hc - 0.12)
        if layer[node] == 1:
            a, b = (main[node] + half_main[node], cross[node]), (controller_main - depth[2] / 2, target_c)
        else:
            a, b = (controller_main + depth[2] / 2, target_c), (main[node] - half_main[node], cross[node])
        middle = (a[0] + b[0]) / 2
        points = [a, b] if abs(a[1] - b[1]) < 0.02 else [a, (middle, a[1]), (middle, b[1]), b]
        toward_board = layer[node] == 1
        end = into if toward_board else out
        begin = out if toward_board else into
        edge(points, step, False, end, begin)
        where = xy(middle, a[1] if toward_board else b[1])
        scene.items.append(Label(where[0], where[1], summary, size - 2, "1B2A41", "c", step=step))

    for external in external_ids:
        step = 0 if layer[external] == 2 else 3
        add_box(external, main[external], cross[external], half_main[external], cross_size[external] / 2, text[external][0], text[external][1],
                "FFFFFF", "1B2A41", "7A8699", True, step)

    def geometry(node: str) -> tuple[float, float, float, float]:
        if node in firmware_ids:
            return controller_main, ctrl_c, depth[2] / 2, ctrl_hc
        return main[node], cross[node], half_main[node], cross_size[node] / 2

    for link in links:
        source, target = link["from"], link["to"]
        if (source not in layer and source not in firmware_ids) or (target not in layer and target not in firmware_ids):
            continue
        if source not in external_ids and target not in external_ids:
            continue                                        # Component to component: already shown through the controller.
        (ms, cs, hms, hcs), (mt, ct, hmt, hct) = geometry(source), geometry(target)
        ls = 2 if source in firmware_ids else layer[source]
        lt = 2 if target in firmware_ids else layer[target]
        step = 0 if 2 in (ls, lt) and (source in firmware_ids or target in firmware_ids) else 3
        dashed = link.get("kind") == "dashed"
        both = link.get("kind") == "both"
        if ls == lt:                                        # Same layer: a straight wire across.
            direction = 1 if ct > cs else -1
            points = [(ms, cs + direction * hcs), (mt, ct - direction * hct)]
        elif abs(ls - lt) == 1:
            direction = 1 if mt > ms else -1
            a, b = (ms + direction * hms, cs), (mt - direction * hmt, ct)
            if target in firmware_ids or source in firmware_ids:
                fixed = min(max(cs if target in firmware_ids else ct, ctrl_c - ctrl_hc + 0.12), ctrl_c + ctrl_hc - 0.12)
                a, b = ((a[0], cs), (b[0], fixed)) if target in firmware_ids else ((a[0], fixed), (b[0], ct))
            middle = (a[0] + b[0]) / 2
            points = [a, b] if abs(a[1] - b[1]) < 0.02 else [a, (middle, a[1]), (middle, b[1]), b]
        else:                                               # Far apart: out of the far side, round the outside, in from the far side.
            far_links += 1
            lane = all_high + 0.1 + 0.16 * far_links
            out_s = start[ls] + (depth[ls] + 0.12 + 0.14 * far_links if ls > 2 else -0.12 - 0.14 * far_links)
            out_t = start[lt] + (depth[lt] + 0.12 + 0.14 * far_links if lt > 2 else -0.12 - 0.14 * far_links)
            points = [(ms + (hms if ls > 2 else -hms), cs), (out_s, cs), (out_s, lane), (out_t, lane), (out_t, ct), (mt + (hmt if lt > 2 else -hmt), ct)]
        edge(points, step, True, True, both, "7A8699")

    # Move everything so the drawing starts at the margin, and size the scene around it.
    xs: list[float] = []
    ys: list[float] = []
    for item in scene.items:
        if isinstance(item, Box):
            xs += [item.x, item.x + item.w]
            ys += [item.y, item.y + item.h]
        elif isinstance(item, Line):
            xs += [x for x, _ in item.points]
            ys += [y for _, y in item.points]
    dx, dy = margin - min(xs), margin - min(ys)
    for item in scene.items:
        if isinstance(item, Line):
            item.points = [(x + dx, y + dy) for x, y in item.points]
        else:
            item.x += dx
            item.y += dy
    scene.width, scene.height = max(xs) + dx + margin, max(ys) + dy + margin
    return scene
