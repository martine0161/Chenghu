"""The tiger ships quantized (KHR_mesh_quantization) and must be decoded."""

from pathlib import Path

import numpy as np
from modules.rendering.infrastructure.glb_loader import load_glb_parts

TIGER = next(
    (Path(__file__).resolve().parents[3] / "assets" / "models" / "glb").glob("*tiger*/*.glb")
)


def test_quantized_tiger_is_decoded() -> None:
    parts = load_glb_parts(TIGER, target_height=2.0)
    vertices = np.vstack([p.vertices for p in parts])
    uvs = vertices[:, 6:8]
    spread = np.ptp(vertices[:, :3], axis=0)

    assert uvs.min() >= -0.001
    assert uvs.max() <= 1.001
    # A tiger is clearly longer than it is tall; collapsed parts lose that shape.
    assert max(spread[0], spread[2]) > 1.3 * spread[1]
