from modules.rendering.infrastructure.claw_shadow import (
    WALL_HEIGHT,
    WALL_WIDTH,
    claw_strokes,
)


def test_the_shadow_stays_on_the_wall_while_it_sways() -> None:
    for tenth in range(100):
        for stroke in claw_strokes(tenth / 10):
            assert abs(stroke.x) <= WALL_WIDTH / 2
            assert 0.0 < stroke.y < WALL_HEIGHT


def test_the_shadow_moves() -> None:
    assert claw_strokes(0.0) != claw_strokes(1.0)
