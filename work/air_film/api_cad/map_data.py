"""Clip the Census coastal county polygons to the visible Bay Area map."""

import json
import struct
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BOUNDS = (-122.58, 37.73, -122.17, 38.015)


def clip_ring(ring):
    for axis, limit, positive in [(0, BOUNDS[0], True), (0, BOUNDS[2], False),
                                  (1, BOUNDS[1], True), (1, BOUNDS[3], False)]:
        if not ring:
            return []
        clipped = []
        prior = ring[-1]
        for point in ring:
            before = (prior[axis] >= limit) if positive else (prior[axis] <= limit)
            inside = (point[axis] >= limit) if positive else (point[axis] <= limit)
            if before != inside:
                t = (limit - prior[axis]) / (point[axis] - prior[axis])
                clipped.append(tuple(a + (b - a) * t for a, b in zip(prior, point)))
            if inside:
                clipped.append(point)
            prior = point
        ring = clipped
    return ring


shapes = []
with ZipFile(HERE / "us-counties.zip") as archive:
    data = archive.read(next(name for name in archive.namelist() if name.endswith(".shp")))
offset = 100
while offset < len(data):
    _, words = struct.unpack_from(">2i", data, offset)
    record = offset + 8
    offset = record + words * 2
    shape = struct.unpack_from("<i", data, record)[0]
    if shape != 5:
        continue
    x, y, X, Y, part_count, point_count = struct.unpack_from("<4d2i", data, record + 4)
    if X < BOUNDS[0] or x > BOUNDS[2] or Y < BOUNDS[1] or y > BOUNDS[3]:
        continue
    indices = list(struct.unpack_from(f"<{part_count}i", data, record + 44)) + [point_count]
    xy = record + 44 + part_count * 4
    rings = []
    for first, end in zip(indices, indices[1:]):
        ring = [struct.unpack_from("<2d", data, xy + i * 16) for i in range(first, end)]
        clipped = clip_ring(ring)
        if len(clipped) >= 3:
            rings.append(clipped)
    if rings:
        shapes.append(rings)

assert len(shapes) >= 4
(HERE / "bay-shoreline.json").write_text(json.dumps(shapes))
