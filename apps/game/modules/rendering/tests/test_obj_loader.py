"""Unit tests for Wavefront .obj mesh loader and normalizer."""

from pathlib import Path

from modules.rendering.infrastructure.obj_loader import load_obj, normalize_mesh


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


def test_normalize_mesh_scales_and_grounds_at_zero(tmp_path: Path) -> None:
    obj_file = tmp_path / "tall.obj"
    obj_file.write_text(
        "v 10 2 10\nv 12 2 10\nv 12 6 12\nv 10 6 12\nf 1 2 3 4\n",
        encoding="utf-8",
    )
    norm = normalize_mesh(load_obj(obj_file), target_height=2.0)
    (min_x, min_y, min_z), (max_x, max_y, max_z) = norm.bounds()
    assert abs(min_y) < 1e-5
    assert abs((max_y - min_y) - 2.0) < 1e-5
    assert abs((min_x + max_x) * 0.5) < 1e-5
    assert abs((min_z + max_z) * 0.5) < 1e-5


def test_real_obj_assets_are_valid_and_normalizable() -> None:
    models_dir = Path(__file__).resolve().parents[3] / "assets" / "models"
    for filename, height in (
        ("street_lamp.obj", 7.8),
        ("ceramic_vase.obj", 0.95),
        ("wooden_bench.obj", 1.0),
    ):
        mesh = load_obj(models_dir / filename)
        assert len(mesh.vertices) > 100
        assert len(mesh.faces) > 100
        n_verts = len(mesh.vertices)
        for a, b, c in mesh.faces[:50]:
            assert 0 <= a < n_verts and 0 <= b < n_verts and 0 <= c < n_verts
        norm = normalize_mesh(mesh, target_height=height)
        (_, min_y, _), (_, max_y, _) = norm.bounds()
        assert abs(min_y) < 1e-4
        assert abs((max_y - min_y) - height) < 1e-3
