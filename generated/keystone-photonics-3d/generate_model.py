#!/usr/bin/env python3
"""Generate a printable Keystone Photonics-inspired STL statuette.

The model is intentionally symbolic rather than a replica:
- monolithic futuristic keystone silhouette
- raised photonic-core and waveguide details
- raised front text: KEYSTONE PHOTONICS

All geometry is generated with the Python standard library and written as a
binary STL. Dimensions are in millimeters.
"""

from __future__ import annotations

import math
import struct
from pathlib import Path


Vec3 = tuple[float, float, float]
Triangle = tuple[Vec3, Vec3, Vec3]


class Mesh:
    def __init__(self) -> None:
        self.triangles: list[Triangle] = []

    def add_tri(self, a: Vec3, b: Vec3, c: Vec3) -> None:
        self.triangles.append((a, b, c))

    def write_binary_stl(self, path: Path, name: str) -> None:
        header = name.encode("ascii", errors="ignore")[:80].ljust(80, b" ")
        with path.open("wb") as fh:
            fh.write(header)
            fh.write(struct.pack("<I", len(self.triangles)))
            for a, b, c in self.triangles:
                normal = _normal(a, b, c)
                fh.write(struct.pack("<3f", *normal))
                fh.write(struct.pack("<3f", *a))
                fh.write(struct.pack("<3f", *b))
                fh.write(struct.pack("<3f", *c))
                fh.write(struct.pack("<H", 0))


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a: Vec3, k: float) -> Vec3:
    return (a[0] * k, a[1] * k, a[2] * k)


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _length(a: Vec3) -> float:
    return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def _unit(a: Vec3) -> Vec3:
    length = _length(a)
    if length == 0:
        return (0.0, 0.0, 0.0)
    return (a[0] / length, a[1] / length, a[2] / length)


def _normal(a: Vec3, b: Vec3, c: Vec3) -> Vec3:
    return _unit(_cross(_sub(b, a), _sub(c, a)))


def add_box(mesh: Mesh, center: Vec3, size: Vec3) -> None:
    x, y, z = center
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    vertices = [
        (x - sx, y - sy, z - sz),
        (x + sx, y - sy, z - sz),
        (x + sx, y + sy, z - sz),
        (x - sx, y + sy, z - sz),
        (x - sx, y - sy, z + sz),
        (x + sx, y - sy, z + sz),
        (x + sx, y + sy, z + sz),
        (x - sx, y + sy, z + sz),
    ]
    faces = [
        (0, 2, 1),
        (0, 3, 2),
        (4, 5, 6),
        (4, 6, 7),
        (0, 1, 5),
        (0, 5, 4),
        (1, 2, 6),
        (1, 6, 5),
        (2, 3, 7),
        (2, 7, 6),
        (3, 0, 4),
        (3, 4, 7),
    ]
    for i, j, k in faces:
        mesh.add_tri(vertices[i], vertices[j], vertices[k])


def add_extruded_xz_polygon(
    mesh: Mesh, polygon: list[tuple[float, float]], center_y: float, depth: float
) -> None:
    """Extrude an X/Z polygon along Y."""
    front_y = center_y - depth / 2
    back_y = center_y + depth / 2
    front = [(x, front_y, z) for x, z in polygon]
    back = [(x, back_y, z) for x, z in polygon]

    # Fan triangulation is enough for this convex keystone outline.
    for i in range(1, len(polygon) - 1):
        mesh.add_tri(front[0], front[i], front[i + 1])
        mesh.add_tri(back[0], back[i + 1], back[i])

    for i in range(len(polygon)):
        j = (i + 1) % len(polygon)
        mesh.add_tri(front[i], back[i], back[j])
        mesh.add_tri(front[i], back[j], front[j])


def add_cylinder_between(
    mesh: Mesh, p1: Vec3, p2: Vec3, radius: float, segments: int = 32
) -> None:
    axis = _sub(p2, p1)
    w = _unit(axis)
    if _length(w) == 0:
        return

    helper = (0.0, 0.0, 1.0) if abs(w[2]) < 0.95 else (0.0, 1.0, 0.0)
    u = _unit(_cross(w, helper))
    v = _cross(w, u)

    ring1: list[Vec3] = []
    ring2: list[Vec3] = []
    for i in range(segments):
        angle = 2 * math.pi * i / segments
        radial = _add(_mul(u, math.cos(angle) * radius), _mul(v, math.sin(angle) * radius))
        ring1.append(_add(p1, radial))
        ring2.append(_add(p2, radial))

    for i in range(segments):
        j = (i + 1) % segments
        mesh.add_tri(ring1[i], ring2[i], ring2[j])
        mesh.add_tri(ring1[i], ring2[j], ring1[j])
        mesh.add_tri(p1, ring1[j], ring1[i])
        mesh.add_tri(p2, ring2[i], ring2[j])


def add_cylinder(
    mesh: Mesh,
    center: Vec3,
    radius: float,
    height: float,
    segments: int = 64,
) -> None:
    x, y, z = center
    add_cylinder_between(
        mesh,
        (x, y, z - height / 2),
        (x, y, z + height / 2),
        radius,
        segments,
    )


def add_sphere(mesh: Mesh, center: Vec3, radius: float, lat: int = 12, lon: int = 24) -> None:
    cx, cy, cz = center
    top = (cx, cy, cz + radius)
    bottom = (cx, cy, cz - radius)
    rings: list[list[Vec3]] = []

    for i in range(1, lat):
        phi = math.pi / 2 - math.pi * i / lat
        z = cz + radius * math.sin(phi)
        r_xy = radius * math.cos(phi)
        ring = []
        for j in range(lon):
            theta = 2 * math.pi * j / lon
            ring.append((cx + r_xy * math.cos(theta), cy + r_xy * math.sin(theta), z))
        rings.append(ring)

    first = rings[0]
    for j in range(lon):
        mesh.add_tri(top, first[j], first[(j + 1) % lon])

    for i in range(len(rings) - 1):
        a = rings[i]
        b = rings[i + 1]
        for j in range(lon):
            k = (j + 1) % lon
            mesh.add_tri(a[j], b[j], b[k])
            mesh.add_tri(a[j], b[k], a[k])

    last = rings[-1]
    for j in range(lon):
        mesh.add_tri(bottom, last[(j + 1) % lon], last[j])


FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
}


def text_width(text: str, scale: float, spacing: float) -> float:
    width = 0.0
    for ch in text:
        if ch == " ":
            width += 3 * scale
        else:
            width += 5 * scale
        width += spacing
    return max(0.0, width - spacing)


def add_pixel_text(
    mesh: Mesh,
    text: str,
    center_x: float,
    bottom_y: float,
    base_z: float,
    scale: float,
    height: float,
    spacing: float,
) -> None:
    total_width = text_width(text, scale, spacing)
    cursor = center_x - total_width / 2
    pixel = scale * 0.86
    for ch in text:
        if ch == " ":
            cursor += 3 * scale + spacing
            continue
        pattern = FONT[ch]
        for row_idx, row in enumerate(reversed(pattern)):
            for col_idx, value in enumerate(row):
                if value == "1":
                    add_box(
                        mesh,
                        (
                            cursor + col_idx * scale + scale / 2,
                            bottom_y + row_idx * scale + scale / 2,
                            base_z + height / 2,
                        ),
                        (pixel, pixel, height),
                    )
        cursor += 5 * scale + spacing


def add_pixel_text_front(
    mesh: Mesh,
    text: str,
    center_x: float,
    bottom_z: float,
    front_y: float,
    scale: float,
    depth: float,
    spacing: float,
) -> None:
    total_width = text_width(text, scale, spacing)
    cursor = center_x - total_width / 2
    pixel = scale * 0.86
    for ch in text:
        if ch == " ":
            cursor += 3 * scale + spacing
            continue
        pattern = FONT[ch]
        for row_idx, row in enumerate(reversed(pattern)):
            for col_idx, value in enumerate(row):
                if value == "1":
                    add_box(
                        mesh,
                        (
                            cursor + col_idx * scale + scale / 2,
                            front_y - depth / 2,
                            bottom_z + row_idx * scale + scale / 2,
                        ),
                        (pixel, depth, pixel),
                    )
        cursor += 5 * scale + spacing


def add_waveguide_polyline(mesh: Mesh, points: list[Vec3], radius: float) -> None:
    for start, end in zip(points, points[1:]):
        add_cylinder_between(mesh, start, end, radius, segments=18)
    for point in points[1:-1]:
        add_sphere(mesh, point, radius * 1.08, lat=6, lon=12)


def build_model() -> Mesh:
    mesh = Mesh()
    base_height = 8.0
    base_front_y = -29.0
    body_front_y = -11.0

    # One sturdy plinth with front-facing raised text.
    add_box(mesh, (0, 0, base_height / 2), (120, 58, base_height))
    add_box(mesh, (0, 0, base_height + 1.0), (92, 34, 2.0))
    add_pixel_text_front(
        mesh,
        "KEYSTONE PHOTONICS",
        center_x=0,
        bottom_z=1.0,
        front_y=base_front_y,
        scale=0.86,
        depth=1.4,
        spacing=0.45,
    )

    # A single monolithic keystone body: simple, futuristic, and easy to slice.
    body = [
        (-32, base_height),
        (32, base_height),
        (28, 36),
        (19, 56),
        (7, 75),
        (-7, 75),
        (-19, 56),
        (-28, 36),
    ]
    add_extruded_xz_polygon(mesh, body, center_y=0, depth=24)
    add_box(mesh, (0, 0, 8.8), (70, 28, 3.0))

    # Raised photonic-core medallion and thick waveguide ribs on the front.
    add_cylinder_between(mesh, (0, body_front_y - 0.2, 43), (0, body_front_y - 4.8, 43), 12.0, segments=72)
    add_cylinder_between(mesh, (0, body_front_y - 4.9, 43), (0, body_front_y - 7.0, 43), 6.2, segments=64)
    add_sphere(mesh, (0, body_front_y - 7.2, 43), 5.0, lat=10, lon=24)

    for side in [-1, 1]:
        add_waveguide_polyline(
            mesh,
            [
                (0, body_front_y - 5.0, 43),
                (side * 12, body_front_y - 5.0, 38),
                (side * 19, body_front_y - 5.0, 29),
                (side * 24, body_front_y - 5.0, 18),
            ],
            1.8,
        )
        add_waveguide_polyline(
            mesh,
            [
                (0, body_front_y - 5.2, 43),
                (side * 10, body_front_y - 5.2, 52),
                (side * 15, body_front_y - 5.2, 63),
            ],
            1.55,
        )

    add_waveguide_polyline(
        mesh,
        [
            (0, body_front_y - 5.5, 55),
            (0, body_front_y - 5.5, 64),
            (0, body_front_y - 5.5, 72),
        ],
        1.6,
    )

    # Blocky futuristic side ribs visually tie the decoration into the body.
    for z in [18, 26, 34, 58, 66]:
        width = 17 if z < 40 else 10
        add_box(mesh, (-width, body_front_y - 4.0, z), (12, 3.2, 2.4))
        add_box(mesh, (width, body_front_y - 4.0, z), (12, 3.2, 2.4))

    return mesh


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    stl_path = out_dir / "keystone_photonics_printable_symbol.stl"
    mesh = build_model()
    mesh.write_binary_stl(stl_path, "keystone_photonics_printable_symbol")
    print(f"Wrote {stl_path}")
    print(f"Triangles: {len(mesh.triangles)}")


if __name__ == "__main__":
    main()
