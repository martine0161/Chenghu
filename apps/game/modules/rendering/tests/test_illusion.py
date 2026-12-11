"""The scattered pieces must form the picture from one spot only."""

import math

import pytest
from modules.rendering.infrastructure.illusion import (
    CENTRE_HEIGHT,
    DISTANCE,
    EYE_HEIGHT,
    PICTURE_HEIGHT,
    PICTURES,
    build_pieces,
    scatter,
    viewing_basis,
)

SPOT = (1.0, 5.0)


def _seen_from(eye_x: float, position: tuple[float, float, float]) -> tuple[float, float]:
    """Where a point lands on the picture plane for an eye at the given x."""
    right, up, forward = viewing_basis()
    eye = (eye_x, EYE_HEIGHT, SPOT[1])
    ray = [p - e for p, e in zip(position, eye, strict=True)]
    along = sum(a * b for a, b in zip(ray, forward, strict=True))
    reach = math.hypot(DISTANCE, CENTRE_HEIGHT - EYE_HEIGHT)
    return tuple(sum(a * b for a, b in zip(ray, axis, strict=True)) / along * reach for axis in (right, up))


def _flat_picture(sector: str) -> list[tuple[float, float]]:
    picture = PICTURES[sector]
    cell = PICTURE_HEIGHT / len(picture)
    return [
        ((column - (len(picture[0]) - 1) / 2) * cell, ((len(picture) - 1) / 2 - row) * cell)
        for row, line in enumerate(picture)
        for column, key in enumerate(line)
        if key != "."
    ]


@pytest.mark.parametrize("sector", PICTURES)
def test_every_picture_is_a_rectangle(sector: str) -> None:
    assert len({len(line) for line in PICTURES[sector]}) == 1


@pytest.mark.parametrize("sector", PICTURES)
def test_from_the_spot_the_pieces_form_the_picture(sector: str) -> None:
    pieces = build_pieces(sector, SPOT)

    for piece, expected in zip(pieces, _flat_picture(sector), strict=True):
        assert _seen_from(SPOT[0], piece.position) == pytest.approx(expected, abs=1e-6)


@pytest.mark.parametrize("sector", PICTURES)
def test_from_two_metres_aside_it_falls_apart(sector: str) -> None:
    pieces = build_pieces(sector, SPOT)

    moved = [
        math.dist(_seen_from(SPOT[0] + 2.0, piece.position), _seen_from(SPOT[0], piece.position))
        for piece in pieces
    ]

    # Not just shifted together: neighbours drift apart from each other.
    assert max(moved) - min(moved) > 1.0


def test_pieces_start_tumbling_only_after_leaving_the_spot() -> None:
    assert scatter(SPOT, SPOT) == 0.0
    assert scatter((SPOT[0] + 3.0, SPOT[1]), SPOT) == 1.0
