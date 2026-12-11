"""Pure behaviour of the market townsfolk: strolling, gossiping, reacting and fleeing."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .geometry import Vec3

NOTICE_RADIUS = 1.9
TALK_RADIUS = 2.8
# A neighbour this close to the middle of the view is who the player means.
FOCUS_DEG = 35.0
FLEE_SPEED = 3.6
SPEECH_SECONDS = 4.5
STREET_HALF_X = 8.8
STREET_MIN_Z, STREET_MAX_Z = -25.0, 23.0
# Two people never stand closer than this.
PERSONAL_SPACE = 0.9
# While a proof is open, nobody stays this close to the line of sight.
SIGHT_HALF_WIDTH = 1.8
MAKE_WAY_SPEED = 4.0

# What people say, indexed by how many voices the rumor already has.
LINES: dict[int, tuple[str, ...]] = {
    1: (
        "Dicen que alguien vio algo... yo solo vine por fideos.",
        "¿Un tigre? ¿En pleno mercado? Qué ocurrencia.",
        "Mi vecina lo escuchó de un primo del mercader.",
        "Si lo repiten mucho, hasta yo me lo voy a creer.",
        "¿Tú lo viste? Porque nadie que conozca lo vio.",
        "Pregunta en el puesto de sedas, allí empezó todo.",
    ),
    2: (
        "¡Ya son dos los que juran haberlo visto!",
        "Voy a cerrar el puesto antes de que sea tarde.",
        "No salgas solo. Vi una sombra junto a la pagoda.",
        "Antes no lo creía... ahora ya no sé qué pensar.",
        "Si dos lo dicen, algo habrá, ¿no?",
        "Alguien tiene que comprobarlo con sus propios ojos.",
    ),
    3: (
        "¡EL TIGRE! ¡CORRE!",
        "¡Es real! ¡Todos lo dijimos y es real!",
        "¡Al portón, al portón!",
    ),
}


@dataclass
class Townsperson:
    ident: int
    pos: Vec3
    route: tuple[tuple[float, float], ...]
    speed: float = 1.1
    variant: int = 0
    chats: bool = False
    heading: float = 0.0
    walk: float = 0.0
    phase: float = 0.0
    gesture: float = 0.0
    speech: str | None = None
    speech_left: float = 0.0
    speech_cue: str = ""
    next_stop: int = 0
    lines_said: int = 0
    clock: float = 0.0

    def face(self, x: float, z: float) -> None:
        dx, dz = x - self.pos.x, z - self.pos.z
        if abs(dx) + abs(dz) > 1e-6:
            self.heading = math.atan2(dx, dz)

    def yield_to(self, other: Vec3, distance: float) -> None:
        """Move out of the way of someone closer than ``distance``."""
        ox, oz = self.pos.x - other.x, self.pos.z - other.z
        gap = math.hypot(ox, oz)
        if gap >= distance:
            return
        nx, nz = (ox / gap, oz / gap) if gap > 1e-6 else (1.0, 0.0)
        x = max(-STREET_HALF_X, min(STREET_HALF_X, other.x + nx * distance))
        z = max(STREET_MIN_Z, min(STREET_MAX_Z, other.z + nz * distance))
        self.pos = Vec3(x, 0.0, z)

    def slide_around(self, x: float, z: float, radius: float) -> None:
        """Step to the edge of an obstacle, a little to one side so nobody gets stuck."""
        ox, oz = self.pos.x - x, self.pos.z - z
        side = 1.0 if self.ident % 2 else -1.0
        angle = math.atan2(oz, ox) + side * 0.12
        self.pos = Vec3(
            max(-STREET_HALF_X, min(STREET_HALF_X, x + math.cos(angle) * radius)),
            0.0,
            max(STREET_MIN_Z, min(STREET_MAX_Z, z + math.sin(angle) * radius)),
        )

    def advance(self, dx: float, dz: float, speed: float, dt: float) -> None:
        length = math.hypot(dx, dz)
        if length < 1e-6:
            return
        step = speed * dt
        nx = max(-STREET_HALF_X, min(STREET_HALF_X, self.pos.x + dx / length * step))
        nz = max(STREET_MIN_Z, min(STREET_MAX_Z, self.pos.z + dz / length * step))
        self.heading = math.atan2(dx, dz)
        self.pos = Vec3(nx, 0.0, nz)
        self.walk = 1.0
        self.phase += step * 4.6


def _walker(ident: int, variant: int, speed: float, *route: tuple[float, float]) -> Townsperson:
    x, z = route[0]
    return Townsperson(ident, Vec3(x, 0.0, z), route, speed=speed, variant=variant, next_stop=1)


def _chatter(ident: int, variant: int, pos: tuple[float, float], partner: tuple[float, float]) -> Townsperson:
    person = Townsperson(ident, Vec3(pos[0], 0.0, pos[1]), (partner,), variant=variant, chats=True)
    person.face(*partner)
    person.clock = ident * 1.9
    return person


def default_townsfolk() -> list[Townsperson]:
    """Walkers use the lanes behind the stalls and the sides of the street."""
    return [
        _walker(0, 0, 1.0, (2.4, 14.0), (2.4, 1.0), (1.8, -6.0), (2.4, 1.0)),
        _walker(1, 1, 0.8, (-0.4, -12.0), (-0.3, 2.0), (-0.8, 14.0), (-0.3, 2.0)),
        _walker(2, 0, 1.3, (8.4, 18.0), (8.4, -22.0)),
        _walker(3, 1, 1.1, (-8.4, -20.0), (-8.4, 20.0)),
        _walker(4, 0, 0.9, (3.2, -23.5), (5.2, -23.5), (5.2, -19.8), (3.2, -19.8)),
        _chatter(5, 0, (-3.9, 14.2), (-2.9, 13.5)),
        _chatter(6, 1, (-2.9, 13.5), (-3.9, 14.2)),
        _chatter(7, 1, (4.4, 0.2), (3.6, 1.0)),
        _chatter(8, 0, (3.6, 1.0), (4.4, 0.2)),
        _chatter(9, 0, (-4.0, -12.6), (-3.0, -12.2)),
        _chatter(10, 1, (-3.0, -12.2), (-4.0, -12.6)),
    ]


def step_townsfolk(
    people: list[Townsperson],
    dt: float,
    *,
    player_pos: Vec3,
    voices: int,
    tiger_pos: Vec3 | None,
    obstacles: list[tuple[float, float, float]] = (),
) -> None:
    if dt <= 0:
        return
    for person in people:
        person.clock += dt
        person.speech_left = max(0.0, person.speech_left - dt)
        if person.speech_left == 0.0:
            person.speech = None
        person.walk = 0.0
        person.gesture = 0.0

        if tiger_pos is not None:
            person.gesture = 1.0
            away_x = person.pos.x - tiger_pos.x
            away_z = person.pos.z - tiger_pos.z
            # Run directly away from the beast, mostly along the street.
            person.advance(away_x * 0.35, abs(away_z) + 2.0 if away_z >= 0 else away_z, FLEE_SPEED, dt)
        elif person.pos.distance_xz(player_pos) <= NOTICE_RADIUS:
            person.face(player_pos.x, player_pos.z)
            person.gesture = 0.8 if person.speech else 0.0
        elif person.chats:
            person.face(*person.route[0])
            # Partners take turns talking.
            person.gesture = max(0.05, math.sin(person.clock * 1.4))
        else:
            tx, tz = person.route[person.next_stop]
            dx, dz = tx - person.pos.x, tz - person.pos.z
            if math.hypot(dx, dz) < 0.25:
                person.next_stop = (person.next_stop + 1) % len(person.route)
            else:
                nervous = 1.7 if voices >= 2 else 1.0
                person.advance(dx, dz, person.speed * nervous, dt)
    _keep_apart(people, obstacles)


def _keep_apart(people: list[Townsperson], obstacles: list[tuple[float, float, float]]) -> None:
    """Push people off each other and off the objects, sliding around them."""
    for _ in range(3):
        for index, person in enumerate(people):
            for other in people[index + 1 :]:
                gap = person.pos.distance_xz(other.pos)
                if gap < PERSONAL_SPACE:
                    middle = Vec3((person.pos.x + other.pos.x) / 2, 0.0, (person.pos.z + other.pos.z) / 2)
                    person.yield_to(middle, PERSONAL_SPACE / 2)
                    other.yield_to(middle, PERSONAL_SPACE / 2)
        for person in people:
            for x, z, radius in obstacles:
                if math.hypot(person.pos.x - x, person.pos.z - z) < radius:
                    person.slide_around(x, z, radius)


def make_way(people: list[Townsperson], start: Vec3, end: Vec3, dt: float) -> None:
    """Walk out of the line between ``start`` and ``end``, and stay out."""
    dx, dz = end.x - start.x, end.z - start.z
    length_sq = dx * dx + dz * dz
    if length_sq < 1e-6:
        return
    for person in people:
        t = ((person.pos.x - start.x) * dx + (person.pos.z - start.z) * dz) / length_sq
        t = max(0.0, min(1.0, t))
        near = Vec3(start.x + dx * t, 0.0, start.z + dz * t)
        gap = person.pos.distance_xz(near)
        if gap >= SIGHT_HALF_WIDTH:
            continue
        if gap > 1e-6:
            ox, oz = (person.pos.x - near.x) / gap, (person.pos.z - near.z) / gap
        else:
            side = 1.0 if person.ident % 2 else -1.0
            ox, oz = -dz * side / math.sqrt(length_sq), dx * side / math.sqrt(length_sq)
        step = min(MAKE_WAY_SPEED * dt, SIGHT_HALF_WIDTH - gap)
        person.advance(ox, oz, step / dt, dt)


def nearest_townsperson(people: list[Townsperson], pos: Vec3) -> Townsperson | None:
    near = [p for p in people if p.pos.distance_xz(pos) <= TALK_RADIUS]
    return min(near, key=lambda p: p.pos.distance_xz(pos), default=None)


def voice_cue(voices: int, line: str, variant: int) -> str:
    """The recording of one line, said by one of the two kinds of neighbour."""
    level = max(1, min(3, voices))
    return f"neighbour_{level}_{LINES[level].index(line)}_{variant}"


def neighbour_voice_lines() -> list[tuple[str, int, str]]:
    """(cue, variant, text) of every line a neighbour can be asked for."""
    # At three voices everybody is running away and nobody stops to chat.
    return [
        (voice_cue(level, line, variant), variant, line)
        for level in (1, 2)
        for line in LINES[level]
        for variant in (0, 1)
    ]


def speak(person: Townsperson, voices: int) -> str:
    lines = LINES[max(1, min(3, voices))]
    line = lines[(person.ident + person.lines_said) % len(lines)]
    person.lines_said += 1
    person.speech = line
    person.speech_left = SPEECH_SECONDS
    person.speech_cue = voice_cue(voices, line, person.variant)
    return line
