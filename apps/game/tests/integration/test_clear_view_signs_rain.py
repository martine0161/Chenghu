"""Playtest fixes: nobody blocks a puzzle, places have signs, and the rain is light."""

import math
import os

import pygame
import pytest
from modules.audio.public import PygameAudioAdapter
from modules.rendering.infrastructure.moderngl_renderer import SECTOR_LABELS_ES
from modules.rendering.infrastructure.signs import place_signs
from modules.rumor.public import SectorId
from modules.world.public import Vec3, WorldService
from session import GameSession
from shared.clock import FakeClock

RAIN_CHANNEL = 3


def _off_the_line(person: Vec3, start: Vec3, end: Vec3) -> float:
    dx, dz = end.x - start.x, end.z - start.z
    t = max(0.0, min(1.0, ((person.x - start.x) * dx + (person.z - start.z) * dz) / (dx * dx + dz * dz)))
    return math.hypot(person.x - start.x - dx * t, person.z - start.z - dz * t)


@pytest.mark.parametrize("index", [0, 1, 2])
def test_nobody_stands_between_the_player_and_an_open_proof(index: int) -> None:
    clock = FakeClock()
    session = GameSession(clock=clock, skip_awakening=True)
    layout = session.snapshots()[1].layouts[index]
    sector = SectorId(layout.sector_id)
    session._rumor.inspect_clue(sector)
    spot, target = layout.view_pos, layout.view_target
    session._world.teleport_player(Vec3(spot.x, 1.7, spot.z))
    middle = Vec3((spot.x + target.x) / 2, 0.0, (spot.z + target.z) / 2)
    people = session.snapshots()[1].townsfolk
    people[0].pos = middle
    people[7].pos = Vec3(middle.x + 0.3, 0.0, middle.z)

    for _ in range(90):  # three seconds: they walk out, and nobody walks back in
        clock.advance(1 / 30)
        session.step()
    for _ in range(900):
        clock.advance(1 / 30)
        session._world.step_crowd(1 / 30, 1, open_proof=layout.sector_id)
        for person in people:
            assert _off_the_line(person.pos, spot, target) > 1.4, person.ident


def test_people_walk_out_of_the_way_instead_of_jumping() -> None:
    world = WorldService()
    layout = world.snapshot().layouts[0]
    person = world.snapshot().townsfolk[7]
    start = Vec3((layout.view_pos.x + layout.view_target.x) / 2, 0.0, (layout.view_pos.z + layout.view_target.z) / 2)
    person.pos = start

    world.step_crowd(1 / 30, 1, open_proof=layout.sector_id)

    assert 0.0 < person.pos.distance_xz(start) < 0.5


def test_every_place_has_a_sign_by_its_witness_with_the_name_the_guide_uses() -> None:
    layouts = WorldService().snapshot().layouts
    witnesses = [(lay.sector_id, (lay.witness_pos.x, lay.witness_pos.z)) for lay in layouts]

    signs = place_signs(witnesses, SECTOR_LABELS_ES)

    assert [s.text for s in signs] == ["PUESTO DE SEDAS", "CALLEJÓN DE VASIJAS", "PLAZA DE LA PAGODA"]
    for sign, (_, (x, z)) in zip(signs, witnesses, strict=True):
        assert math.hypot(sign.x - x, sign.z - z) < 1.5
        assert sign.bottom > 2.6  # above the heads and their floating labels


def test_the_rain_is_much_quieter_than_the_market(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(os.environ, "SDL_AUDIODRIVER", "dummy")
    pygame.mixer.quit()
    audio = PygameAudioAdapter()
    try:
        audio.start_ambience()

        assert pygame.mixer.Channel(RAIN_CHANNEL).get_volume() < 0.1
    finally:
        pygame.mixer.quit()
