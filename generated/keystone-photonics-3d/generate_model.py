#!/usr/bin/env python3
"""Generate a printable Keystone Photonics-inspired STL model.

The model is intentionally symbolic rather than a replica:
- wafer-level silicon photonics test sample
- lensed fiber probe / optical probe array
- raised pixel text: KEYSTONE PHOTONICS / PART OF FORMFACTOR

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


def add_waveguide_polyline(mesh: Mesh, points: list[Vec3], radius: float) -> None:
    for start, end in zip(points, points[1:]):
        add_cylinder_between(mesh, start, end, radius, segments=18)
    for point in points[1:-1]:
        add_sphere(mesh, point, radius * 1.08, lat=6, lon=12)


def build_model() -> Mesh:
    mesh = Mesh()
    base_top = 6.0

    # Sturdy display base for reliable printing.
    add_box(mesh, (0, 0, base_top / 2), (150, 80, base_top))
    add_box(mesh, (0, 37.5, base_top + 0.35), (140, 2.2, 0.7))
    add_box(mesh, (0, -37.5, base_top + 0.35), (140, 2.2, 0.7))
    add_box(mesh, (-72.5, 0, base_top + 0.35), (2.2, 70, 0.7))
    add_box(mesh, (72.5, 0, base_top + 0.35), (2.2, 70, 0.7))

    # Wafer and photonic integrated circuit die.
    wafer_center = (-34.0, 8.0)
    add_cylinder(mesh, (wafer_center[0], wafer_center[1], base_top + 1.25), 22.0, 2.5, segments=96)
    add_cylinder(mesh, (wafer_center[0], wafer_center[1], base_top + 2.9), 18.0, 0.45, segments=96)
    add_box(mesh, (wafer_center[0], wafer_center[1], base_top + 3.7), (28, 16, 1.1))

    # Raised grating-coupler bars and waveguide traces on the die.
    for offset in [-5.0, -2.5, 0.0, 2.5, 5.0]:
        add_box(mesh, (wafer_center[0] + 11.8, wafer_center[1] + offset, base_top + 4.55), (2.4, 0.75, 0.75))

    trace_z = base_top + 4.8
    add_waveguide_polyline(
        mesh,
        [
            (wafer_center[0] - 11, wafer_center[1] - 4, trace_z),
            (wafer_center[0] - 5, wafer_center[1] - 4, trace_z),
            (wafer_center[0] - 1, wafer_center[1], trace_z),
            (wafer_center[0] + 8, wafer_center[1], trace_z),
            (wafer_center[0] + 12, wafer_center[1] + 3, trace_z),
        ],
        0.55,
    )
    add_waveguide_polyline(
        mesh,
        [
            (wafer_center[0] - 9, wafer_center[1] + 5, trace_z),
            (wafer_center[0] - 1, wafer_center[1] + 5, trace_z),
            (wafer_center[0] + 4, wafer_center[1] + 1.5, trace_z),
            (wafer_center[0] + 12, wafer_center[1] - 1, trace_z),
        ],
        0.45,
    )

    # Probe carrier, lensed fibers, and posts. Posts keep the angled fibers printable.
    add_box(mesh, (52, 2, base_top + 9), (13, 28, 18))
    add_box(mesh, (52, 2, base_top + 18.7), (17, 32, 2.2))
    for y in [-7.0, 0.0, 7.0]:
        start = (47.0, y + 2.0, base_top + 18.5)
        tip = (-12.5, y + 4.0, base_top + 7.7)
        add_cylinder_between(mesh, start, tip, 1.15, segments=28)
        add_sphere(mesh, tip, 2.2, lat=10, lon=20)
        add_cylinder_between(mesh, (62.0, y + 2.0, base_top + 18.5), start, 1.4, segments=28)

        # Two vertical posts under each fiber path.
        for t in [0.36, 0.68]:
            x = start[0] + (tip[0] - start[0]) * t
            yy = start[1] + (tip[1] - start[1]) * t
            z = start[2] + (tip[2] - start[2]) * t
            add_cylinder_between(mesh, (x, yy, base_top), (x, yy, z - 0.8), 0.95, segments=18)

    # Optical "light path" from lensed probe into the chip.
    for y, z_offset in [(-3.0, 0.0), (3.0, 0.25)]:
        add_waveguide_polyline(
            mesh,
            [
                (-12.0, wafer_center[1] + y, base_top + 6.8 + z_offset),
                (-18.0, wafer_center[1] + y * 0.8, base_top + 6.0 + z_offset),
                (wafer_center[0] + 8.5, wafer_center[1] + y * 0.55, trace_z + 0.35),
            ],
            0.45,
        )

    # Raised logo-text on the front of the base.
    add_pixel_text(
        mesh,
        "KEYSTONE PHOTONICS",
        center_x=0,
        bottom_y=-36.0,
        base_z=base_top,
        scale=0.85,
        height=1.15,
        spacing=0.55,
    )
    add_pixel_text(
        mesh,
        "PART OF FORMFACTOR",
        center_x=0,
        bottom_y=-28.0,
        base_z=base_top,
        scale=0.56,
        height=0.9,
        spacing=0.42,
    )

    # Small keystone-shaped stepped icon: a blocky "K" made with printable masses.
    add_box(mesh, (-65, 25, base_top + 2.3), (7.5, 12, 4.6))
    add_cylinder_between(mesh, (-62, 25, base_top + 4.2), (-51, 34, base_top + 4.2), 1.45, segments=18)
    add_cylinder_between(mesh, (-62, 25, base_top + 3.2), (-51, 16, base_top + 3.2), 1.45, segments=18)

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
