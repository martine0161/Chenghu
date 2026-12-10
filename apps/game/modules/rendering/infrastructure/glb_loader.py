"""GLB/GLTF 3D model loader using trimesh, producing GPU-ready interleaved buffers."""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image


@dataclass(frozen=True)
class GlbMeshPart:
    """Single textured or colored triangle soup ready for ModernGL VBO upload."""

    vertices: np.ndarray  # shape (N, 8) float32: px, py, pz, nx, ny, nz, u, v
    texture_rgba: bytes | None
    texture_size: tuple[int, int] | None
    base_color: tuple[float, float, float, float]


def _extract_material(mesh: trimesh.Trimesh) -> tuple[
    bytes | None, tuple[int, int] | None, tuple[float, float, float, float]
]:
    base_color = (0.85, 0.85, 0.85, 1.0)
    tex_rgba: bytes | None = None
    tex_size: tuple[int, int] | None = None

    visual = getattr(mesh, "visual", None)
    mat = getattr(visual, "material", None)
    if mat is not None:
        raw_col = getattr(mat, "baseColorFactor", None)
        if raw_col is not None and len(raw_col) >= 3:
            arr = np.asarray(raw_col, dtype=np.float32)
            if arr.max() > 1.0:
                arr = arr / 255.0
            a = float(arr[3]) if len(arr) >= 4 else 1.0
            base_color = (float(arr[0]), float(arr[1]), float(arr[2]), a)
        img = getattr(mat, "baseColorTexture", None) or getattr(mat, "image", None)
        if isinstance(img, Image.Image):
            rgba_img = img.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            tex_rgba = rgba_img.tobytes()
            tex_size = rgba_img.size
    return tex_rgba, tex_size, base_color


# KHR_mesh_quantization stores positions as normalized int16 and UVs as normalized uint16.
_INT16_MAX = 32767.0
_UINT16_MAX = 65535.0


def _is_quantized(path: Path) -> bool:
    """Whether a .glb declares KHR_mesh_quantization, which trimesh does not decode."""
    with path.open("rb") as handle:
        header = handle.read(20)
        if header[:4] != b"glTF":
            return False
        chunk = handle.read(struct.unpack("<I", header[12:16])[0])
    return "KHR_mesh_quantization" in json.loads(chunk).get("extensionsRequired", [])


def _dequantize(scene: trimesh.Scene) -> None:
    for geometry in scene.geometry.values():
        vertices = np.asarray(geometry.vertices, dtype=np.float64)
        if np.abs(vertices).max(initial=0.0) > 2.0:
            geometry.vertices = vertices / _INT16_MAX
        uv = getattr(geometry.visual, "uv", None)
        if uv is not None and np.max(uv, initial=0.0) > 2.0:
            geometry.visual.uv = np.asarray(uv, dtype=np.float64) / _UINT16_MAX


def decimate(vertices: np.ndarray, cell: float) -> np.ndarray:
    """Vertex-clustering simplification of an (N, 8) triangle soup.

    Vertices sharing a grid cell collapse into their average, triangles that become
    degenerate are dropped and normals are smoothed per cluster. UVs stay per corner.
    """
    keys = np.floor(vertices[:, :3] / cell).astype(np.int64)
    _, cluster = np.unique(keys, axis=0, return_inverse=True)
    cluster = cluster.reshape(-1)
    count = int(cluster.max()) + 1
    sums = np.zeros((count, 3), dtype=np.float64)
    np.add.at(sums, cluster, vertices[:, :3])
    centers = (sums / np.bincount(cluster, minlength=count)[:, None]).astype(np.float32)

    tris = cluster.reshape(-1, 3)
    keep = (
        (tris[:, 0] != tris[:, 1]) & (tris[:, 1] != tris[:, 2]) & (tris[:, 0] != tris[:, 2])
    )
    tris = tris[keep]
    uvs = vertices[:, 6:8].reshape(-1, 3, 2)[keep]

    corners = centers[tris]
    face_normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normals = np.zeros((count, 3), dtype=np.float32)
    for corner in range(3):
        np.add.at(normals, tris[:, corner], face_normals)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-8)

    flat = tris.reshape(-1)
    return np.ascontiguousarray(
        np.hstack([centers[flat], normals[flat], uvs.reshape(-1, 2)]), dtype=np.float32
    )


def load_glb_parts(
    path: Path,
    *,
    target_height: float = 2.0,
    rotate_y_deg: float = 0.0,
    detail_cell: float | None = None,
) -> list[GlbMeshPart]:
    """Load a .glb/.gltf model, normalize to target_height resting at y=0, and pack VBOs."""
    loaded = trimesh.load(str(path), force="scene")
    if isinstance(loaded, trimesh.Scene) and _is_quantized(path):
        _dequantize(loaded)
    if isinstance(loaded, trimesh.Trimesh):
        meshes = [loaded]
    elif isinstance(loaded, trimesh.Scene):
        meshes = [
            g for g in loaded.dump(concatenate=False) if isinstance(g, trimesh.Trimesh)
        ]
    else:
        return []

    if not meshes:
        return []

    # Compute combined world bounding box across all sub-meshes
    all_verts = np.vstack([np.asarray(m.vertices, dtype=np.float32) for m in meshes])
    min_xyz = all_verts.min(axis=0)
    max_xyz = all_verts.max(axis=0)
    height = float(max_xyz[1] - min_xyz[1])
    scale = target_height / height if height > 1e-5 else 1.0
    cx = float((min_xyz[0] + max_xyz[0]) * 0.5)
    cz = float((min_xyz[2] + max_xyz[2]) * 0.5)
    min_y = float(min_xyz[1])

    rad = np.deg2rad(rotate_y_deg)
    c_rot, s_rot = float(np.cos(rad)), float(np.sin(rad))
    rot_m = np.array(
        [[c_rot, 0.0, s_rot], [0.0, 1.0, 0.0], [-s_rot, 0.0, c_rot]], dtype=np.float32
    )

    parts: list[GlbMeshPart] = []
    for mesh in meshes:
        faces = np.asarray(mesh.faces, dtype=np.int32)
        if faces.size == 0:
            continue
        verts = np.asarray(mesh.vertices, dtype=np.float32).copy()
        verts[:, 0] = (verts[:, 0] - cx) * scale
        verts[:, 1] = (verts[:, 1] - min_y) * scale
        verts[:, 2] = (verts[:, 2] - cz) * scale
        if rotate_y_deg != 0.0:
            verts = verts @ rot_m.T

        flat_idx = faces.reshape(-1)
        tri_verts = verts[flat_idx]

        # Fast pure-numpy face normals (avoids trimesh's slow scipy sparse fallback)
        v0 = tri_verts[0::3]
        v1 = tri_verts[1::3]
        v2 = tri_verts[2::3]
        fn = np.cross(v1 - v0, v2 - v0)
        lens = np.linalg.norm(fn, axis=1, keepdims=True)
        fn = np.where(lens > 1e-8, fn / np.maximum(lens, 1e-8), np.array([0.0, 1.0, 0.0], dtype=np.float32))
        tri_normals = np.repeat(fn, 3, axis=0)

        uv = getattr(getattr(mesh, "visual", None), "uv", None)
        if uv is not None and len(uv) == len(verts):
            tri_uvs = np.asarray(uv, dtype=np.float32)[flat_idx, :2]
        else:
            tri_uvs = np.zeros((len(tri_verts), 2), dtype=np.float32)

        packed = np.hstack([tri_verts, tri_normals, tri_uvs]).astype(
            np.float32, copy=False
        )
        if detail_cell is not None:
            packed = decimate(packed, detail_cell)
            if len(packed) == 0:
                # Smaller than one grid cell: invisible, and the GPU rejects empty buffers.
                continue
        tex_rgba, tex_size, base_color = _extract_material(mesh)
        parts.append(
            GlbMeshPart(
                vertices=np.ascontiguousarray(packed),
                texture_rgba=tex_rgba,
                texture_size=tex_size,
                base_color=base_color,
            )
        )
    return parts
