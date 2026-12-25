# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Flowchart of a design sheet: reads the Mermaid subset used in `flowchart:` and lays it out as a scene.

Supported syntax, one chain per line:  A([Start]) --> B[Step] -- Yes --> C{Question?} --> D[/Input or output/]
Lines starting with `class` are ignored: the shape comes from the brackets.
The layout is layered: every node gets a rank (longest path from the first node), edges that go back to an
earlier rank run in lanes beside the chart. `orientation` is "TB" (ranks top to bottom) or "LR" (left to right).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .scene import Box, Label, Line, Scene, text_lines

_ID = re.compile(r"[A-Za-z0-9_]+")
_SHAPES = (("([", "])", "terminal"), ("[/", "/]", "io"), ("[", "]", "process"), ("{", "}", "decision"))


@dataclass
class Flow:
    text: dict[str, str] = field(default_factory=dict)
    shape: dict[str, str] = field(default_factory=dict)
    order: list[str] = field(default_factory=list)
    edges: list[tuple[str, str, str]] = field(default_factory=list)


def parse(body: str) -> Flow:
    flow = Flow()
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line.startswith(("class ", "classDef", "%%", "flowchart", "graph")):
            continue
        position, previous, label = 0, None, ""
        while position < len(line):
            match = _ID.match(line, position)
            if not match:
                raise ValueError(f"flowchart: cannot read {line[position:]!r} in line {line!r}")
            node, position = match.group(), match.end()
            if node not in flow.order:
                flow.order.append(node)
                flow.text.setdefault(node, node)
                flow.shape.setdefault(node, "process")
            for opening, closing, shape in _SHAPES:
                if line.startswith(opening, position):
                    end = line.index(closing, position + len(opening))
                    flow.text[node] = line[position + len(opening):end].strip()
                    flow.shape[node] = shape
                    position = end + len(closing)
                    break
            if previous is not None:
                flow.edges.append((previous, node, label))
            rest = line[position:].lstrip()
            position = len(line) - len(rest)
            if not rest:
                break
            if rest.startswith("-->"):
                label, position = "", position + 3
                piped = re.match(r"\s*\|([^|]*)\|", line[position:])
                if piped:
                    label, position = piped.group(1).strip(), position + piped.end()
            elif rest.startswith("--"):
                end = line.index("-->", position)
                label, position = line[position + 2:end].strip(), end + 3
            else:
                raise ValueError(f"flowchart: expected an arrow in line {line!r}")
            previous = node
            position += len(line[position:]) - len(line[position:].lstrip())
    return flow


def _ranks(flow: Flow) -> tuple[dict[str, int], set[int]]:
    """Rank of every node and the indexes of the edges that go back to an earlier node."""
    outgoing: dict[str, list[tuple[int, str]]] = {n: [] for n in flow.order}
    for index, (source, target, _) in enumerate(flow.edges):
        outgoing[source].append((index, target))
    back: set[int] = set()
    state: dict[str, int] = {}

    def visit(node: str) -> None:
        state[node] = 1
        for index, target in outgoing[node]:
            if state.get(target) == 1:
                back.add(index)
            elif target not in state:
                visit(target)
        state[node] = 2

    for node in flow.order:
        if node not in state:
            visit(node)
    rank = {n: 0 for n in flow.order}
    for _ in flow.order:                                   # Longest path over the forward edges.
        changed = False
        for index, (source, target, _) in enumerate(flow.edges):
            if index not in back and rank[target] < rank[source] + 1:
                rank[target], changed = rank[source] + 1, True
        if not changed:
            break
    return rank, back


def layout(body: str, orientation: str = "TB", node_main: float = 0.0, node_cross: float = 2.1, size: float = 10.0,
           rank_gap: float = 0.36, cross_gap: float = 0.28, palette: dict[str, str] | None = None) -> Scene:
    """Scene of the flowchart, in inches. For "LR" pass node_main (the width of a node)."""
    colours = {"ink": "1B2A41", "line": "44546A", "process": "EAF2FB", "decision": "FFF3D6", "io": "E6F4EA",
               "terminal": "1B2A41", "terminal_ink": "FFFFFF", "edge": "44546A", "back": "8A5A00"}
    colours.update(palette or {})
    flow = parse(body)
    rank, back = _ranks(flow)
    lr = orientation == "LR"

    # ---- node sizes: (main, cross) --------------------------------------------------------------------------
    sizes: dict[str, tuple[float, float]] = {}
    lines_of: dict[str, list[str]] = {}
    line_height = size * 1.22 / 72
    text_width_of: dict[str, float] = {}
    for node in flow.order:
        shape = flow.shape[node]
        width = node_main if lr else node_cross
        if shape == "decision":
            # A text block w x h fits in a diamond W x H when w/W + h/H <= 1. Try several shares of the width
            # and keep the flattest diamond.
            width *= 1.25 if lr else 1.1
            best: tuple[float, list[str], float] | None = None
            for share in (0.5, 0.58, 0.66, 0.74):
                lines = text_lines(flow.text[node], width * share, size)
                height = len(lines) * line_height / (1 - share) + 0.06
                if best is None or height < best[0] - 1e-6:
                    best = (height, lines, width * share)
            height, lines_of[node], text_width_of[node] = max(best[0], 0.6), best[1], best[2]
        else:
            usable = width * (0.8 if shape == "io" else 0.92) - 0.1
            lines_of[node] = text_lines(flow.text[node], usable, size)
            height = len(lines_of[node]) * line_height + 0.2
            if shape == "io":
                text_width_of[node] = usable + 0.06
        sizes[node] = (width, height) if lr else (height, width)

    # ---- dummy nodes keep a free track for edges that skip ranks -----------------------------------------------
    members: dict[int, list[str]] = {}
    for node in flow.order:
        members.setdefault(rank[node], []).append(node)
    chains: dict[int, list[str]] = {}
    preds: dict[str, list[str]] = {n: [] for n in flow.order}
    succs: dict[str, list[str]] = {n: [] for n in flow.order}
    for index, (source, target, _) in enumerate(flow.edges):
        if index in back:
            continue
        chain = [source]
        for step in range(rank[source] + 1, rank[target]):
            dummy = f"~{index}.{step}"
            rank[dummy] = step
            sizes[dummy] = (0.0, 0.16)
            members.setdefault(step, []).append(dummy)
            preds[dummy], succs[dummy] = [], []
            chain.append(dummy)
        chain.append(target)
        chains[index] = chain
        for a, b in zip(chain, chain[1:]):
            succs[a].append(b)
            preds[b].append(a)

    # ---- order inside the ranks: barycentre sweeps ------------------------------------------------------------
    last = max(members)
    for sweep in range(7):                                  # Ends with a downward sweep: parents decide.
        down = sweep % 2 == 0
        for r in (range(1, last + 1) if down else range(last - 1, -1, -1)):
            neighbours = preds if down else succs
            other = members[r - 1] if down else members[r + 1]
            index_of = {n: i for i, n in enumerate(other)}
            here = {n: i for i, n in enumerate(members[r])}
            count = len(members[r])                     # Taken now: a list is empty while it is being sorted.

            def key(node: str) -> float:
                linked = [index_of[m] for m in neighbours[node] if m in index_of]
                return sum(linked) / len(linked) if linked else (here[node] + 0.5) * len(other) / count - 0.5

            members[r].sort(key=key)

    # ---- cross coordinate: pull every node towards its neighbours, keep the order and the spacing ---------------
    cross: dict[str, float] = {}
    for r, nodes in members.items():
        cursor = 0.0
        for node in nodes:
            cross[node] = cursor + sizes[node][1] / 2
            cursor += sizes[node][1] + cross_gap
        shift = (cursor - cross_gap) / 2
        for node in nodes:
            cross[node] -= shift
    for sweep in range(12):
        down = sweep % 2 == 0
        for r in (range(1, last + 1) if down else range(last - 1, -1, -1)):
            nodes = members[r]
            neighbours = preds if down else succs
            wanted = []
            for node in nodes:
                linked = [cross[m] for m in neighbours[node]]
                wanted.append(sum(linked) / len(linked) if linked else cross[node])
            low, high = list(wanted), list(wanted)
            for i in range(1, len(nodes)):
                low[i] = max(low[i], low[i - 1] + (sizes[nodes[i - 1]][1] + sizes[nodes[i]][1]) / 2 + cross_gap)
            for i in range(len(nodes) - 2, -1, -1):
                high[i] = min(high[i], high[i + 1] - (sizes[nodes[i + 1]][1] + sizes[nodes[i]][1]) / 2 - cross_gap)
            for i, node in enumerate(nodes):
                cross[node] = (low[i] + high[i]) / 2

    # ---- main coordinate ----------------------------------------------------------------------------------------
    start: dict[int, float] = {}
    depth: dict[int, float] = {}
    cursor = rank_gap * 0.6
    for r in range(last + 1):
        depth[r] = max(sizes[n][0] for n in members[r])
        start[r] = cursor
        cursor += depth[r] + rank_gap
    total_main = cursor - rank_gap * 0.4
    main = {n: start[rank[n]] + depth[rank[n]] / 2 for n in rank}
    half_main = {n: (depth[rank[n]] / 2 if n.startswith("~") else sizes[n][0] / 2) for n in rank}
    half_cross = {n: sizes[n][1] / 2 for n in rank}

    real = [n for n in flow.order]
    low_edge = min(cross[n] - half_cross[n] for n in rank)
    high_edge = max(cross[n] + half_cross[n] for n in rank)

    def blocked(r: int, a: str, to_cross: float) -> bool:
        """True when another node of rank r lies on the sideways run from node a to `to_cross`."""
        lo, hi = sorted((cross[a], to_cross))
        return any(n != a and cross[n] + half_cross[n] > lo and cross[n] - half_cross[n] < hi + 0.02 for n in members[r])

    # ---- edges --------------------------------------------------------------------------------------------------
    paths: list[tuple[list[tuple[float, float]], str, bool, int, str]] = []   # points, label, is_back, step, side
    gap_users: dict[int, list[int]] = {}
    for index, chain in chains.items():
        gap_users.setdefault(rank[chain[0]], []).append(index)
    side_used: dict[str, set[int]] = {}
    for index, chain in sorted(chains.items()):
        source, _, label = flow.edges[index]
        points: list[tuple[float, float]] = []
        side = "main"
        for a, b in zip(chain, chain[1:]):
            r = rank[a]
            gap_start = start[r] + depth[r]
            users = sorted(gap_users.get(r, [index]), key=lambda i: cross[chains[i][0]])
            share = users.index(index) / max(len(users) - 1, 1) if index in users and len(users) > 1 else 0.5
            middle = gap_start + rank_gap * (0.35 + 0.3 * share)
            direction = 1 if cross[b] > cross[a] else -1
            aligned = abs(cross[b] - cross[a]) < 0.02
            if (a == source and flow.shape.get(a) == "decision" and not aligned and
                    direction not in side_used.setdefault(a, set()) and not blocked(r, a, cross[b]) and
                    abs(cross[b] - cross[a]) > half_cross[a] + 0.05):
                side_used[a].add(direction)
                side = "side"
                points += [(main[a], cross[a] + direction * half_cross[a]), (main[a], cross[b]), (main[b] - half_main[b], cross[b])]
            else:
                if not points:
                    points.append((main[a] + half_main[a], cross[a]))
                if aligned:
                    points.append((main[b] - half_main[b], cross[b]))
                else:
                    points += [(middle, cross[a]), (middle, cross[b]), (main[b] - half_main[b], cross[b])]
            if b.startswith("~"):
                points.append((main[b] + half_main[b], cross[b]))
        paths.append((points, label, False, rank[chain[-1]], side))

    # Edges that go back run in lanes beside the chart: on the low side when both ends sit in the low half.
    centre = (low_edge + high_edge) / 2
    loops = [i for i in sorted(back) if flow.edges[i][0] != flow.edges[i][1]]
    high_side = {i: (cross[flow.edges[i][0]] + cross[flow.edges[i][1]]) / 2 >= centre - 0.02 for i in loops}
    lane_of: dict[tuple[bool, str], float] = {}
    for is_high in (True, False):
        targets = sorted({flow.edges[i][1] for i in loops if high_side[i] == is_high}, key=lambda n: rank[n])
        for position, node in enumerate(targets):                       # The longest way back gets the outer lane.
            distance = 0.3 + 0.2 * (len(targets) - 1 - position)
            lane_of[(is_high, node)] = high_edge + distance if is_high else low_edge - distance

    def outermost(node: str, is_high: bool) -> bool:
        others = [cross[n] for n in members[rank[node]] if n != node]
        return not any(c > cross[node] for c in others) if is_high else not any(c < cross[node] for c in others)

    for index in sorted(back):
        source, target, label = flow.edges[index]
        if source == target:                               # A wait: out of the side, round the corner, back in on top.
            direction = 1 if 1 not in side_used.setdefault(source, set()) else -1
            side_used[source].add(direction)
            out = cross[source] + direction * (half_cross[source] + 0.2)
            above = start[rank[source]] - rank_gap * 0.3
            points = [(main[source], cross[source] + direction * half_cross[source]), (main[source], out), (above, out),
                      (above, cross[source] + direction * 0.12), (main[source] - half_main[source] * 0.76, cross[source] + direction * 0.12)]
            paths.append((points, label, True, rank[source], "side"))
            continue
        is_high = high_side[index]
        direction = 1 if is_high else -1
        lane = lane_of[(is_high, target)]
        points = []
        side = "main"
        if outermost(source, is_high) and direction not in side_used.setdefault(source, set()):
            side_used[source].add(direction)
            points += [(main[source], cross[source] + direction * half_cross[source]), (main[source], lane)]
            side = "side"
        else:
            below = start[rank[source]] + depth[rank[source]] + rank_gap * 0.18      # Under the whole rank, not only this node.
            points += [(main[source] + half_main[source], cross[source]), (below, cross[source]), (below, lane)]
        if outermost(target, is_high):
            points += [(main[target], lane), (main[target], cross[target] + direction * half_cross[target])]
        else:
            above = start[rank[target]] - rank_gap * 0.2
            points += [(above, lane), (above, cross[target]), (main[target] - half_main[target], cross[target])]
        paths.append((points, label, True, rank[source], side))

    # ---- to x / y ------------------------------------------------------------------------------------------------
    margin = 0.12
    reach = [c for points, *_ in paths for _, c in points]
    cross_max = max([high_edge] + reach) + margin
    offset = -min([low_edge] + reach) + margin

    def xy(m: float, c: float) -> tuple[float, float]:
        return (m, c + offset) if lr else (c + offset, m)

    scene = Scene(total_main if lr else cross_max + offset, cross_max + offset if lr else total_main)
    for node in real:
        shape = flow.shape[node]
        centre = xy(main[node], cross[node])
        width, height = (sizes[node][0], sizes[node][1]) if lr else (sizes[node][1], sizes[node][0])
        scene.items.append(Box(centre[0] - width / 2, centre[1] - height / 2, width, height, "\n".join(lines_of[node]), shape,
                               fill=colours[shape], line=colours["line"], color=colours["terminal_ink"] if shape == "terminal" else colours["ink"],
                               size=size, step=rank[node], text_w=text_width_of.get(node, 0.0)))
    for points, label, is_back, step, side in paths:
        tidy = [points[0]]
        for point in points[1:]:
            if abs(point[0] - tidy[-1][0]) > 1e-6 or abs(point[1] - tidy[-1][1]) > 1e-6:
                tidy.append(point)
        colour = colours["back"] if is_back else colours["edge"]
        scene.items.append(Line([xy(*p) for p in tidy], colour, 1.25, dashed=is_back, step=step))
        if label:
            # Where the label sits: at the start of an edge that leaves alone, after the bend of an edge that
            # shares its exit with another one.
            shared = side != "side" and len(tidy) >= 4 and not is_back
            if shared:                                       # At the end of the sideways run, on the source's side of it.
                (ma, ca), (mb, cb) = tidy[1], tidy[2]
                back_along = -1 if cb > ca else 1
                if lr:
                    x, y, anchor = mb - 0.05, cb + offset + back_along * 0.13, "r"
                else:
                    x, y, anchor = cb + offset + back_along * 0.06, mb - 0.1, "r" if cb > ca else "l"
            else:
                first = 1 if (is_back and side == "main" and len(tidy) > 2) else 0
                (m0, c0), (m1, c1) = tidy[first], tidy[first + 1]
                along_main = abs(m1 - m0) > abs(c1 - c0)
                forward = 1 if (m1 > m0 if along_main else c1 > c0) else -1
                if lr:
                    if along_main:                           # Horizontal line: text above it.
                        x, y, anchor = m0 + forward * 0.08, c0 + offset - 0.12, "l" if forward > 0 else "r"
                    else:                                    # Vertical line: text beside it.
                        x, y, anchor = m0 + 0.06, c0 + offset + forward * 0.14, "l"
                else:
                    if along_main:                           # Vertical line: text beside it.
                        x, y, anchor = c0 + offset + 0.06, m0 + forward * 0.12, "l"
                    else:                                    # Horizontal line: text above it.
                        x, y, anchor = c0 + offset + forward * 0.08, m0 - 0.1, "l" if forward > 0 else "r"
            scene.items.append(Label(x, y, label, size - 1, colour, anchor, step=step, bold=True))
    scene.steps = last + 1
    return scene


def fitted(body: str, max_width: float, max_height: float, orientation: str = "TB", size: float = 10.0,
           palette: dict[str, str] | None = None) -> tuple[Scene, float]:
    """The layout that keeps the text largest inside max_width x max_height inches.

    Returns the scene and the factor to draw it with (1.0 or smaller). Text is printed at size * factor points.
    """
    best: tuple[Scene, float] | None = None
    for node in (2.3, 2.1, 1.9, 1.75, 1.6, 1.45, 1.3):
        for gap in (0.3, 0.24):
            if orientation == "LR":
                scene = layout(body, "LR", node_main=node, size=size, rank_gap=gap + 0.18, cross_gap=0.22, palette=palette)
            else:
                scene = layout(body, "TB", node_cross=node, size=size, rank_gap=gap, cross_gap=0.3, palette=palette)
            factor = min(1.0, max_width / scene.width, max_height / scene.height)
            if best is None or factor > best[1] + 0.005:
                best = (scene, factor)
    assert best is not None
    return best
