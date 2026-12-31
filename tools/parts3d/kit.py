# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Procedural geometry for the part models of Circuit Studio.

Every model in tools/parts3d/models.py is built from the few shapes in this file: boxes, cylinders and the
composites that electronic modules are made of (a circuit board, a pin header, a chip, a screw terminal).
Nothing is traced from a photograph or copied from a manufacturer's model; the shapes are original, and a
model says in registry/parts.yaml how close it is meant to be to a real part.

A model is a set of named nodes. Geometry lives in a node, in millimetres, X to the right, Y to the back,
Z up, with the part standing on Z = 0. A node other than "body" can be animated by the viewer (a servo horn
that sweeps, a shaft that turns): `Model.animate` records how, and the pivot of the node is where it turns.

The file needs numpy only. `write_glb` writes binary glTF 2.0 (metres, Y up) that any 3D program opens, and
`render` draws a transparent picture with a small software rasteriser, so the previews can be rebuilt on any
computer and in CI without a 3D program.
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, field

import numpy as np

# name: (red, green, blue, metallic, roughness)
MATERIALS: dict[str, tuple[float, float, float, float, float]] = {
    "pcb_blue": (0.07, 0.25, 0.55, 0.0, 0.55), "pcb_green": (0.07, 0.38, 0.20, 0.0, 0.55),
    "pcb_red": (0.62, 0.10, 0.12, 0.0, 0.55), "pcb_black": (0.09, 0.10, 0.12, 0.0, 0.55),
    "pcb_purple": (0.33, 0.13, 0.47, 0.0, 0.55), "pcb_yellow": (0.80, 0.62, 0.10, 0.0, 0.6),
    "gold": (0.90, 0.72, 0.30, 1.0, 0.35), "tin": (0.78, 0.80, 0.82, 1.0, 0.35), "steel": (0.62, 0.65, 0.68, 1.0, 0.3),
    "copper": (0.80, 0.47, 0.25, 1.0, 0.4), "black": (0.08, 0.08, 0.09, 0.0, 0.5), "dark": (0.17, 0.18, 0.20, 0.0, 0.6),
    "grey": (0.45, 0.47, 0.50, 0.0, 0.6), "white": (0.93, 0.93, 0.91, 0.0, 0.6), "silk": (0.96, 0.96, 0.94, 0.0, 0.8),
    "relay_blue": (0.10, 0.36, 0.78, 0.0, 0.35), "blue": (0.16, 0.42, 0.85, 0.0, 0.4), "light_blue": (0.45, 0.70, 0.95, 0.0, 0.35),
    "green": (0.12, 0.62, 0.32, 0.0, 0.45), "red": (0.85, 0.14, 0.14, 0.0, 0.4), "orange": (0.95, 0.52, 0.12, 0.0, 0.45),
    "yellow": (0.96, 0.80, 0.16, 0.0, 0.45), "brown": (0.45, 0.28, 0.14, 0.0, 0.6), "beige": (0.85, 0.78, 0.62, 0.0, 0.7),
    "led_red": (1.0, 0.22, 0.18, 0.0, 0.25), "led_green": (0.25, 0.95, 0.40, 0.0, 0.25), "led_blue": (0.30, 0.55, 1.0, 0.0, 0.25),
    "led_white": (0.97, 0.97, 0.93, 0.0, 0.2), "glass": (0.20, 0.26, 0.34, 0.2, 0.12), "screen": (0.03, 0.05, 0.08, 0.2, 0.15),
    "lit": (0.36, 0.95, 0.90, 0.0, 0.2), "wave": (0.30, 0.85, 1.0, 0.0, 0.3),
}
EMISSIVE = {"led_red", "led_green", "led_blue", "led_white", "lit", "wave"}     # drawn brighter than the light alone


@dataclass
class Node:
    name: str
    pivot: tuple[float, float, float] = (0.0, 0.0, 0.0)
    triangles: dict[str, list[np.ndarray]] = field(default_factory=dict)     # material -> list of (n, 3, 3) arrays

    def add(self, material: str, triangles: np.ndarray) -> None:
        if material not in MATERIALS:
            raise KeyError(f"unknown material {material!r}")
        self.triangles.setdefault(material, []).append(np.asarray(triangles, dtype=np.float64).reshape(-1, 3, 3))


def _rot_z(points: np.ndarray, degrees: float, about: tuple[float, float]) -> np.ndarray:
    if not degrees:
        return points
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    out = points.copy()
    x, y = points[..., 0] - about[0], points[..., 1] - about[1]
    out[..., 0], out[..., 1] = about[0] + x * c - y * s, about[1] + x * s + y * c
    return out


class Model:
    """One part. Shapes are added to the node named by `node` (default "body")."""

    def __init__(self, part: str):
        self.part = part
        self.nodes: dict[str, Node] = {"body": Node("body")}
        self.animations: list[dict] = []

    def node(self, name: str, pivot: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> str:
        self.nodes.setdefault(name, Node(name, tuple(float(v) for v in pivot)))
        return name

    # ------------------------------------------------------------------ shapes
    def box(self, w: float, d: float, h: float, x: float, y: float, z: float, mat: str, node: str = "body", rz: float = 0.0) -> None:
        """A box w x d x h whose bottom face is centred on (x, y) at height z, turned rz degrees around its own axis."""
        x0, x1, y0, y1, z0, z1 = x - w / 2, x + w / 2, y - d / 2, y + d / 2, z, z + h
        v = np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0], [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]])
        v = _rot_z(v, rz, (x, y))
        quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]     # outward winding
        tris = [[v[a], v[b], v[c]] for a, b, c, d_ in quads] + [[v[a], v[c], v[d_]] for a, b, c, d_ in quads]
        self.nodes[node].add(mat, np.array(tris))

    def cyl(self, r: float, h: float, x: float, y: float, z: float, mat: str, node: str = "body", axis: str = "z",
            seg: int = 20, r_top: float | None = None) -> None:
        """A cylinder (or cone when r_top differs) of radius r and length h. Its base is centred on (x, y, z) and it
        grows along +axis ("x", "y" or "z")."""
        rt = r if r_top is None else r_top
        angles = np.linspace(0.0, 2 * math.pi, seg, endpoint=False)
        ring0 = np.stack([r * np.cos(angles), r * np.sin(angles), np.zeros(seg)], axis=1)
        ring1 = np.stack([rt * np.cos(angles), rt * np.sin(angles), np.full(seg, h)], axis=1)
        tris = []
        for i in range(seg):
            j = (i + 1) % seg
            tris += [[ring0[i], ring0[j], ring1[j]], [ring0[i], ring1[j], ring1[i]]]
            tris += [[(0, 0, 0), ring0[j], ring0[i]], [(0, 0, h), ring1[i], ring1[j]]]
        t = np.array(tris, dtype=np.float64)
        if axis == "x":
            t = t[..., [2, 0, 1]]
        elif axis == "y":
            t = t[..., [1, 2, 0]]
        t = t + np.array([x, y, z])
        self.nodes[node].add(mat, t)

    def prism(self, outline: list[tuple[float, float]], h: float, z: float, mat: str, node: str = "body") -> None:
        """A convex outline (x, y pairs, counter-clockwise seen from above) extruded from z to z + h."""
        n = len(outline)
        low = [(px, py, z) for px, py in outline]
        high = [(px, py, z + h) for px, py in outline]
        tris = []
        for i in range(1, n - 1):
            tris += [[low[0], low[i + 1], low[i]], [high[0], high[i], high[i + 1]]]
        for i in range(n):
            j = (i + 1) % n
            tris += [[low[i], low[j], high[j]], [low[i], high[j], high[i]]]
        self.nodes[node].add(mat, np.array(tris, dtype=np.float64))

    # -------------------------------------------------------------- composites
    def pcb(self, w: float, d: float, mat: str = "pcb_blue", t: float = 1.6, holes: bool = True, hole_r: float = 1.5, inset: float = 2.8) -> float:
        """A circuit board centred on the origin, lying on Z = 0. Returns the height of its top face."""
        self.box(w, d, t, 0, 0, 0, mat)
        if holes and min(w, d) > 4 * inset:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    hx, hy = sx * (w / 2 - inset), sy * (d / 2 - inset)
                    self.cyl(hole_r + 0.7, 0.06, hx, hy, t, "gold", seg=16)
                    self.cyl(hole_r, 0.08, hx, hy, t, "black", seg=16)
        return t

    def header(self, n: int, x: float, y: float, z: float, axis: str = "x", rows: int = 1, pitch: float = 2.54,
               up: float = 6.0, down: float = 3.0, mat: str = "gold") -> None:
        """A pin header of n positions centred on (x, y), its plastic strip standing on z."""
        along = (1, 0) if axis == "x" else (0, 1)
        across = (0, 1) if axis == "x" else (1, 0)
        length, width = n * pitch, rows * pitch
        self.box(length if axis == "x" else width, width if axis == "x" else length, 2.5, x, y, z, "black")
        for i in range(n):
            for r in range(rows):
                a = (i - (n - 1) / 2) * pitch
                c = (r - (rows - 1) / 2) * pitch
                px, py = x + along[0] * a + across[0] * c, y + along[1] * a + across[1] * c
                self.box(0.64, 0.64, up + 2.5 + down, px, py, z - down, mat)

    def chip(self, w: float, d: float, h: float, x: float, y: float, z: float, legs: int = 0, mat: str = "black", rz: float = 0.0) -> None:
        """An integrated circuit with `legs` leads on each long side and a pin-1 dot."""
        self.box(w, d, h, x, y, z, mat, rz=rz)
        if not rz:
            self.cyl(min(w, d) * 0.07, 0.05, x - w / 2 + min(w, d) * 0.2, y - d / 2 + min(w, d) * 0.2, z + h, "grey", seg=10)
            for i in range(legs):
                lx = x + (i - (legs - 1) / 2) * (w * 0.86 / max(1, legs - 1) if legs > 1 else 0)
                for side in (-1, 1):
                    self.box(min(0.45, w / (legs * 2.2)), 0.7, h * 0.35, lx, y + side * (d / 2 + 0.3), z, "tin")

    def smd(self, x: float, y: float, z: float, w: float = 1.6, d: float = 0.8, h: float = 0.55, mat: str = "beige", rz: float = 0.0) -> None:
        """A small two-terminal part (resistor, capacitor) with tinned ends."""
        self.box(w, d, h, x, y, z, mat, rz=rz)
        for side in (-1, 1):
            ex = x + side * (w / 2 - w * 0.11) * math.cos(math.radians(rz))
            ey = y + side * (w / 2 - w * 0.11) * math.sin(math.radians(rz))
            self.box(w * 0.22, d * 1.04, h * 1.04, ex, ey, z, "tin", rz=rz)

    def led(self, x: float, y: float, z: float, mat: str = "led_red", node: str = "body") -> None:
        self.box(1.6, 0.8, 0.5, x, y, z, "white", node=node)
        self.box(1.0, 0.8, 0.62, x, y, z, mat, node=node)

    def screw_terminal(self, n: int, x: float, y: float, z: float, axis: str = "x", pitch: float = 5.0, mat: str = "blue") -> None:
        """A block of n screw terminals centred on (x, y)."""
        length = n * pitch
        size = (length, 7.6) if axis == "x" else (7.6, length)
        self.box(size[0], size[1], 10.0, x, y, z, mat)
        for i in range(n):
            a = (i - (n - 1) / 2) * pitch
            px, py = (x + a, y) if axis == "x" else (x, y + a)
            self.cyl(1.7, 0.5, px, py, z + 10.0, "steel", seg=14)
            self.box(2.6, 0.5, 0.12, px, py, z + 10.5, "dark", rz=35)

    def electrolytic(self, r: float, h: float, x: float, y: float, z: float) -> None:
        self.cyl(r, h, x, y, z, "dark", seg=18)
        self.cyl(r * 0.92, 0.15, x, y, z + h, "tin", seg=18)

    def wire(self, points: list[tuple[float, float, float]], mat: str = "red", r: float = 0.55, node: str = "body") -> None:
        """A wire through `points` (its centre line). Each piece must run along one axis."""
        for a, b in zip(points, points[1:]):
            a, b = np.array(a, dtype=float), np.array(b, dtype=float)
            mid, size = (a + b) / 2, np.abs(b - a) + 2 * r
            self.box(size[0], size[1], size[2], mid[0], mid[1], mid[2] - size[2] / 2, mat, node=node)

    def animate(self, node: str, kind: str, **settings) -> None:
        """How the viewer may move a node: rotate (axis, from, to in degrees, period in seconds), spin (axis, period),
        slide (axis, distance in mm, period), blink (period), pulse (scale, period). Purely illustrative motion."""
        if node not in self.nodes or node == "body":
            raise KeyError(f"animate needs a named node, got {node!r}")
        self.animations.append({"node": node, "kind": kind, **settings})

    # ------------------------------------------------------------------ output
    def triangles(self) -> list[tuple[str, str, np.ndarray]]:
        """(node, material, triangles) for every non-empty group, in a stable order."""
        out = []
        for name in sorted(self.nodes):
            for material in sorted(self.nodes[name].triangles):
                out.append((name, material, np.concatenate(self.nodes[name].triangles[material])))
        return out

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        points = np.concatenate([t.reshape(-1, 3) for _, _, t in self.triangles()])
        return points.min(axis=0), points.max(axis=0)

    def count(self) -> int:
        return int(sum(len(t) for _, _, t in self.triangles()))


def _normals(triangles: np.ndarray) -> np.ndarray:
    n = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    length = np.linalg.norm(n, axis=1, keepdims=True)
    return n / np.where(length == 0, 1, length)


def write_glb(model: Model, info: dict) -> bytes:
    """Binary glTF 2.0: one glTF node per model node (unindexed triangles, a primitive per material), metres, Y up."""
    def to_gltf(points: np.ndarray) -> np.ndarray:            # mm, Z up  ->  m, Y up
        return np.stack([points[..., 0], points[..., 2], -points[..., 1]], axis=-1) * 0.001

    buffer = bytearray()
    views, accessors, meshes, nodes, materials = [], [], [], [], []
    material_index: dict[str, int] = {}

    def accessor(array: np.ndarray, kind: str) -> int:
        data = array.astype(np.float32).tobytes()
        while len(buffer) % 4:
            buffer.append(0)
        views.append({"buffer": 0, "byteOffset": len(buffer), "byteLength": len(data), "target": 34962})
        buffer.extend(data)
        entry = {"bufferView": len(views) - 1, "componentType": 5126, "count": int(array.shape[0]), "type": kind}
        if kind == "VEC3" and array.shape[0]:
            entry["min"], entry["max"] = [float(v) for v in array.min(axis=0)], [float(v) for v in array.max(axis=0)]
        accessors.append(entry)
        return len(accessors) - 1

    for name in sorted(model.nodes):
        node = model.nodes[name]
        primitives = []
        pivot = np.array(node.pivot)
        for material in sorted(node.triangles):
            tris = np.concatenate(node.triangles[material]) - pivot       # geometry relative to the pivot of the node
            positions = to_gltf(tris.reshape(-1, 3))
            if material not in material_index:
                r, g, b, metal, rough = MATERIALS[material]
                entry = {"name": material, "pbrMetallicRoughness": {"baseColorFactor": [r, g, b, 1.0], "metallicFactor": metal, "roughnessFactor": rough}}
                if material in EMISSIVE:
                    entry["emissiveFactor"] = [r * 0.6, g * 0.6, b * 0.6]
                material_index[material] = len(materials)
                materials.append(entry)
            # No NORMAL attribute: glTF then asks the viewer for flat shading, which is what these models are
            # drawn with, and the file is half the size.
            primitives.append({"attributes": {"POSITION": accessor(positions, "VEC3")}, "material": material_index[material], "mode": 4})
        if not primitives:
            continue
        meshes.append({"name": name, "primitives": primitives})
        nodes.append({"name": name, "mesh": len(meshes) - 1, "translation": [float(v) for v in to_gltf(pivot)]})

    gltf = {
        "asset": {"version": "2.0", "generator": "NanoKit tools/parts3d", "copyright": info.get("copyright", "")},
        "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes, "materials": materials,
        "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(buffer)}],
        # Read by Circuit Studio's viewer: what the model is, how true to a real part, and how it may move.
        "extras": {"nanokit": {**info, "units": "metres", "animations": [
            {**a, **({"axis": [a["axis"][0], a["axis"][2], -a["axis"][1]]} if "axis" in a else {})} for a in model.animations]}},
    }
    text = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    text += b" " * (-len(text) % 4)
    binary = bytes(buffer) + b"\x00" * (-len(buffer) % 4)
    total = 12 + 8 + len(text) + 8 + len(binary)
    return struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(text), 0x4E4F534A) + text + struct.pack("<II", len(binary), 0x004E4942) + binary


def render(model: Model, width: int = 480, height: int = 360, yaw: float = -32.0, pitch: float = 28.0, supersample: int = 3,
           margin: float = 0.07) -> np.ndarray:
    """An RGBA picture (height, width, 4), uint8, transparent background and opaque part, seen from the front left above."""
    w, h = width * supersample, height * supersample
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    rot_z = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    rot_x = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    view = rot_x @ rot_z                                          # the camera then looks along +Y with Z up
    # Nodes whose name starts with "fx_" are effects (sound or light waves): the viewer shows them while it
    # animates, the still picture leaves them out.
    groups = [(material, tris @ view.T) for name, material, tris in model.triangles() if not name.startswith("fx_")]
    points = np.concatenate([tris.reshape(-1, 3) for _, tris in groups])
    low, high = points.min(axis=0), points.max(axis=0)
    scale = min(w * (1 - 2 * margin) / max(high[0] - low[0], 1e-6), h * (1 - 2 * margin) / max(high[2] - low[2], 1e-6))
    ox = w / 2 - (low[0] + high[0]) / 2 * scale
    oy = h / 2 + (low[2] + high[2]) / 2 * scale

    color = np.zeros((h, w, 3), dtype=np.float32)
    alpha = np.zeros((h, w), dtype=np.float32)
    depth = np.full((h, w), np.inf, dtype=np.float32)
    key = np.array([-0.42, -0.62, 0.66]); key /= np.linalg.norm(key)
    fill = np.array([0.66, -0.36, 0.30]); fill /= np.linalg.norm(fill)
    eye = np.array([0.0, -1.0, 0.0])
    half = key + eye; half /= np.linalg.norm(half)

    for material, tris in groups:
        r, g, b, metal, rough = MATERIALS[material]
        base = np.array([r, g, b], dtype=np.float32)
        normals = _normals(tris)
        for tri, normal in zip(tris, normals):
            facing = -normal[1]                                   # towards the camera when positive
            if facing <= 1e-4:
                continue
            xs, ys, zs = tri[:, 0] * scale + ox, oy - tri[:, 2] * scale, tri[:, 1]
            x0, x1 = max(int(math.floor(xs.min())), 0), min(int(math.ceil(xs.max())) + 1, w)
            y0, y1 = max(int(math.floor(ys.min())), 0), min(int(math.ceil(ys.max())) + 1, h)
            if x0 >= x1 or y0 >= y1:
                continue
            area = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0])
            if abs(area) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            w0 = ((xs[1] - gx) * (ys[2] - gy) - (xs[2] - gx) * (ys[1] - gy)) / area
            w1 = ((xs[2] - gx) * (ys[0] - gy) - (xs[0] - gx) * (ys[2] - gy)) / area
            w2 = 1.0 - w0 - w1
            inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            if not inside.any():
                continue
            z = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
            patch = depth[y0:y1, x0:x1]
            nearer = inside & (z < patch)
            if not nearer.any():
                continue
            diffuse = 0.40 + 0.58 * max(0.0, float(normal @ key)) + 0.18 * max(0.0, float(normal @ fill))
            shine = max(0.0, float(normal @ half)) ** (8 + 40 * (1 - rough)) * (0.75 if metal else 0.22) * (1 - rough * 0.5)
            rim = (1.0 - facing) ** 3 * 0.10
            shade = base * (1.35 if material in EMISSIVE else diffuse) + shine + rim
            patch[nearer] = z[nearer]
            color[y0:y1, x0:x1][nearer] = np.clip(shade, 0, 1)
            alpha[y0:y1, x0:x1][nearer] = 1.0

    # Downsample with premultiplied alpha, so the edge of the part does not pick up a dark fringe.
    premultiplied = (color * alpha[..., None]).reshape(height, supersample, width, supersample, 3).mean(axis=(1, 3))
    coverage = alpha.reshape(height, supersample, width, supersample).mean(axis=(1, 3))
    rgb = np.where(coverage[..., None] > 0, premultiplied / np.maximum(coverage[..., None], 1e-6), 0)
    out = np.dstack([rgb, coverage])
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
