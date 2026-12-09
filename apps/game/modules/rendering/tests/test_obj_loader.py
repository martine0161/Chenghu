"""Unit tests for Wavefront .obj mesh loader."""

from pathlib import Path

from modules.rendering.infrastructure.obj_loader import load_obj


def test_load_obj_triangulates_quads_and_reads_vertices(tmp_path: Path) -> None:
    obj_file = tmp_path / "quad.obj"
    obj_file.write_text(
        "# simple quad\n"
        "v 0 0 0\n"
        "v 1 0 0\n"
        "v 1 1 0\n"
        "v 0 1 0\n"
        "f 1/1/1 2/2/1 3/3/1 4/4/1\n",
        encoding="utf-8",
    )
    mesh = load_obj(obj_file)
    assert len(mesh.vertices) == 4
    assert mesh.faces == [(0, 1, 2), (0, 2, 3)]
