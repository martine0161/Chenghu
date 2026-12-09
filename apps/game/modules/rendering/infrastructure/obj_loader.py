"""Lightweight Wavefront .obj mesh loader and normalizer for 3D assets."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ObjMesh:
    vertices: list[tuple[float, float, float]]
    faces: list[tuple[int, int, int]]

    def bounds(self) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
        """Return (min_xyz, max_xyz) bounding box of the mesh."""
        if not self.vertices:
            return (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
        xs = [v[0] for v in self.vertices]
        ys = [v[1] for v in self.vertices]
        zs = [v[2] for v in self.vertices]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def compute_face_normal(
    v0: tuple[float, float, float],
    v1: tuple[float, float, float],
    v2: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Compute unit surface normal for a triangle."""
    ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    length = math.sqrt(nx * nx + ny * ny + nz * nz)
    if length <= 1e-8:
        return (0.0, 1.0, 0.0)
    return (nx / length, ny / length, nz / length)


def normalize_mesh(mesh: ObjMesh, target_height: float) -> ObjMesh:
    """Scale uniformly to target_height, center X/Z at 0, and rest base at y=0."""
    if not mesh.vertices or target_height <= 0:
        return mesh
    (min_x, min_y, min_z), (max_x, max_y, max_z) = mesh.bounds()
    height = max_y - min_y
    scale = target_height / height if height > 1e-5 else 1.0
    cx = (min_x + max_x) * 0.5
    cz = (min_z + max_z) * 0.5
    normalized_verts = [
        ((x - cx) * scale, (y - min_y) * scale, (z - cz) * scale)
        for x, y, z in mesh.vertices
    ]
    return ObjMesh(vertices=normalized_verts, faces=list(mesh.faces))


def load_obj(path: Path) -> ObjMesh:
    """Parse vertices and triangulated faces from a Wavefront .obj file."""
    vertices: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int]] = []

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if parts[0] == "v" and len(parts) >= 4:
            vertices.append((float(parts[1]), float(parts[2]), float(parts[3])))
        elif parts[0] == "f" and len(parts) >= 4:
            idx = [int(tok.split("/")[0]) - 1 for tok in parts[1:]]
            for i in range(1, len(idx) - 1):
                faces.append((idx[0], idx[i], idx[i + 1]))

    return ObjMesh(vertices=vertices, faces=faces)
