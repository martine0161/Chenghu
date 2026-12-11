"""The floating diamond over the witness the player has to talk to."""

from __future__ import annotations

import math

import numpy as np

HEIGHT = 2.78
HALF_WIDTH = 0.17
HALF_HEIGHT = 0.24
# Gold: come and listen. Green: you have the proof, come back.
LISTEN_RGB = (1.0, 0.76, 0.22)
READY_RGB = (0.30, 1.0, 0.50)


def marker_scale(distance: float) -> float:
    """It grows with distance, so it still reads from the entrance."""
    return 1.0 + min(1.4, max(0.0, distance - 4.0) * 0.14)


def diamond_vertices() -> np.ndarray:
    """An octahedron as (position, flat normal, uv) triangles."""
    top, bottom = (0.0, HALF_HEIGHT, 0.0), (0.0, -HALF_HEIGHT, 0.0)
    ring = [
        (HALF_WIDTH * math.cos(k * math.pi / 2), 0.0, HALF_WIDTH * math.sin(k * math.pi / 2))
        for k in range(4)
    ]
    rows = []
    for k in range(4):
        a, b = ring[k], ring[(k + 1) % 4]
        for face in ((top, b, a), (bottom, a, b)):
            p0, p1, p2 = (np.array(p) for p in face)
            normal = np.cross(p1 - p0, p2 - p0)
            normal /= np.linalg.norm(normal)
            rows += [(*p, *normal, 0.0, 0.0) for p in face]
    return np.asarray(rows, dtype=np.float32)
