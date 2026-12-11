"""The scattered pieces must form each picture from one angle only."""

import math

import pytest
from modules.rendering.infrastructure.illusion import (
    EYE_HEIGHT,
    HEIGHTS,
    TIGERS,
    TRUTHS,
    blend,
    build_pieces,
    cells,
    scatter,
    viewing_basis,
)
from modules.world.public import WorldService

LAYOUTS = {layout.sector_id: layout for layout in WorldService().snapshot().layouts}


def _view(sector: str):
    layout = LAYOUTS[sector]
    spot = (layout.view_pos.x, layout.view_pos.z)
    target = (layout.view_target.x, layout.view_target.y, layout.view_target.z)
    return spot, target


def _seen_from(sector: str, eye_offset: float, position) -> tuple[float, float]:
    """Where a point lands on the picture for an eye moved sideways from the spot."""
    spot, target = _view(sector)
    right, up, forward = viewing_basis(spot, target)
    eye = (spot[0] + right[0] * eye_offset, EYE_HEIGHT, spot[1] + right[2] * eye_offset)
    ray = [p - e for p, e in zip(position, eye, strict=True)]
    along = sum(a * b for a, b in zip(ray, forward, strict=True))
    reach = math.dist((spot[0], EYE_HEIGHT, spot[1]), target)
    return tuple(
        sum(a * b for a, b in zip(ray, axis, strict=True)) / along * reach for axis in (right, up)
    )


@pytest.mark.parametrize("sector", TIGERS)
def test_both_pictures_are_rectangles_of_the_same_size(sector: str) -> None:
    sizes = {(len(rows), len(row)) for rows in (TIGERS[sector], TRUTHS[sector]) for row in rows}

    assert len(sizes) == 1


@pytest.mark.parametrize("sector", TIGERS)
@pytest.mark.parametrize(("pictures", "end"), [(TIGERS, "tiger"), (TRUTHS, "truth")])
def test_from_the_spot_the_pieces_cover_the_whole_picture(sector, pictures, end) -> None:
    spot, target = _view(sector)

    seen = [
        _seen_from(sector, 0.0, getattr(piece, end).position)
        for piece in build_pieces(sector, spot, target)
        if getattr(piece, end).size > 0
    ]

    expected = [(across, rise) for across, rise, _ in cells(pictures[sector], HEIGHTS[sector])]
    assert len(seen) == len(expected)
    for point in expected:
        assert min(math.dist(point, other) for other in seen) < 1e-6, point


@pytest.mark.parametrize("sector", TIGERS)
def test_from_two_metres_aside_it_falls_apart(sector: str) -> None:
    pieces = build_pieces(sector, *_view(sector))

    moved = [
        math.dist(
            _seen_from(sector, 2.0, piece.tiger.position),
            _seen_from(sector, 0.0, piece.tiger.position),
        )
        for piece in pieces
    ]

    # Not just shifted together: neighbours drift apart from each other.
    assert max(moved) - min(moved) > 0.8


@pytest.mark.parametrize("sector", TIGERS)
def test_no_piece_sinks_into_the_ground(sector: str) -> None:
    for piece in build_pieces(sector, *_view(sector)):
        assert min(piece.tiger.position[1], piece.truth.position[1]) >= 0.0


def test_the_camera_the_game_uses_faces_the_picture() -> None:
    """The heading and tilt that lock the player match the geometry of the pieces."""
    for sector, layout in LAYOUTS.items():
        yaw, pitch = math.radians(layout.view_yaw_deg), math.radians(layout.view_pitch_deg)
        camera = (math.sin(yaw) * math.cos(pitch), math.sin(pitch), math.cos(yaw) * math.cos(pitch))

        assert viewing_basis(*_view(sector))[2] == pytest.approx(camera, abs=1e-6)


def test_the_blend_goes_from_the_tiger_to_the_truth() -> None:
    piece = build_pieces("gossip", *_view("gossip"))[0]

    assert blend(piece, 0.0).position == pytest.approx(piece.tiger.position)
    assert blend(piece, 1.0).position == pytest.approx(piece.truth.position)


def test_pieces_start_tumbling_only_after_leaving_the_spot() -> None:
    spot = (1.0, 5.0)

    assert scatter(spot, spot) == 0.0
    assert scatter((4.0, 5.0), spot) == 1.0
