"""Lightweight Wavefront .obj mesh loader for Blender/AI low-poly 3D assets."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ObjMesh:
    vertices: list[tuple[float, float, float]]
    faces: list[tuple[int, int, int]]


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
