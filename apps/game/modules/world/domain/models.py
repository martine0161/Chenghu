"""Pure 3D spatial domain for guided Story Mode street, Awakening, and Fear Vision."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import StrEnum

from .crowd import (
    FOCUS_DEG,
    TALK_RADIUS,
    Townsperson,
    default_townsfolk,
    make_way,
    nearest_townsperson,
    speak,
    step_townsfolk,
)
from .geometry import Vec3
from .viewpoint import angle_match, view_pitch, view_yaw

BODY_DISTANCE = 0.8
UNDERFOOT = 0.6
# Farther than this from a picture, the player is not looking at it.
PUZZLE_RANGE = 9.0
TIGER_WINDUP_SEC = 1.5
# The roar opens on the tiger; this much of it is spent turning the player to the exit.
TURN_TO_GATE_SEC = 0.7
# The exit gate needs this long to swing open, so there is always a real chase.
GATE_OPENS_SEC = 8.0
TIGER_SPAWN_GAP = 9.0
# The chase: the tiger stays on the player's heels and can only catch them by
# pouncing, which it announces by crouching.
TIGER_CHASE_SPEED = 5.6
TIGER_CATCHUP_SPEED = 13.0
TIGER_CATCHUP_DISTANCE = 9.0
FOLLOW_DISTANCE = 3.0
# After a catch the tiger stands here, facing the player, so it can be seen.
CATCH_VIEW_DISTANCE = 3.0
POUNCE_RANGE = 8.0
POUNCE_WARNING_SEC = 1.0
POUNCE_COOLDOWN_SEC = 1.8
POUNCE_STUMBLE_SEC = 0.7
DODGE_DISTANCE = 1.3
STAMINA_SPRINT_SEC = 3.0
STAMINA_RECHARGE_SEC = 4.0
STAMINA_RECOVERED = 0.35
GATE_HALF_WIDTH = 3.5


# Barrels, the cart, the guardian lions and the garland poles: (x, z, radius).
BARRELS = ((5.1, 8.2), (-4.9, -4.5), (4.8, -10.0), (-5.2, -16.8), (5.0, -17.5))
STREET_FURNITURE: tuple[tuple[float, float, float], ...] = (
    *((x, z, 0.8) for x, z in BARRELS),
    (-5.0, 7.6, 1.5),
    (-3.5, 16.0, 1.0),
    (3.5, 16.0, 1.0),
    *((x, z, 0.45) for x in (-5.4, 5.4) for z in (11.0, 3.0, -4.5, -11.0, -18.0, -22.5)),
)


class TargetKind(StrEnum):
    FRIEND = "friend"
    CLUE = "clue"
    DECOY = "decoy"
    WITNESS = "witness"
    GATE = "gate"


@dataclass(frozen=True)
class InteractableTarget:
    kind: TargetKind
    sector_id: str | None
    distance: float


@dataclass(frozen=True)
class WallBox:
    cx: float
    cz: float
    sx: float
    sz: float
    height: float = 3.4


@dataclass(frozen=True)
class SectorLayout:
    sector_id: str
    lantern_pos: Vec3
    clue_pos: Vec3
    decoy_pos: Vec3
    witness_pos: Vec3
    # Where to stand so the proof makes sense, and the point to look at (y = height).
    view_pos: Vec3
    view_target: Vec3

    @property
    def view_yaw_deg(self) -> float:
        return view_yaw((self.view_pos.x, self.view_pos.z), (self.view_target.x, self.view_target.z))

    @property
    def view_pitch_deg(self) -> float:
        return view_pitch(
            (self.view_pos.x, self.view_pos.z),
            (self.view_target.x, self.view_target.z),
            self.view_target.y,
        )


def default_sector_layouts() -> list[SectorLayout]:
    """Prejudice -> Gossip -> Condemnation down the street, in a zigzag.

    Walking from the entrance the player meets each witness first, and then finds
    their proof further on, across the street.
    """
    return [
        SectorLayout(
            sector_id="prejudice",
            lantern_pos=Vec3(-4.5, 0.0, 5.0),
            clue_pos=Vec3(-4.0, 0.0, 3.0),
            decoy_pos=Vec3(3.2, 0.0, 3.0),
            witness_pos=Vec3(4.6, 0.0, 8.0),
            view_pos=Vec3(-1.63, 0.0, 5.83),
            view_target=Vec3(-3.92, 1.35, 3.23),
        ),
        SectorLayout(
            sector_id="gossip",
            lantern_pos=Vec3(4.5, 0.0, -8.0),
            clue_pos=Vec3(4.0, 0.0, -10.0),
            decoy_pos=Vec3(-2.5, 0.0, -9.0),
            witness_pos=Vec3(-4.8, 0.0, -4.0),
            view_pos=Vec3(0.45, 0.0, -11.3),
            view_target=Vec3(4.0, 0.7, -10.0),
        ),
        SectorLayout(
            sector_id="condemnation",
            lantern_pos=Vec3(-4.5, 0.0, -20.0),
            clue_pos=Vec3(-3.9, 0.0, -23.4),
            decoy_pos=Vec3(2.5, 0.0, -21.5),
            witness_pos=Vec3(4.1, 0.0, -17.0),
            view_pos=Vec3(-0.9, 0.0, -18.9),
            view_target=Vec3(-1.15, 2.45, -25.3),
        ),
    ]


def default_walls() -> list[WallBox]:
    """Market stall facades lining the guided street."""
    return [
        WallBox(cx=-6.5, cz=12.0, sx=2.0, sz=5.0),
        WallBox(cx=6.5, cz=12.0, sx=2.0, sz=5.0),
        WallBox(cx=-6.5, cz=-1.0, sx=2.0, sz=6.0),
        WallBox(cx=6.5, cz=-1.0, sx=2.0, sz=6.0),
        WallBox(cx=-6.5, cz=-14.0, sx=2.0, sz=6.0),
        WallBox(cx=6.5, cz=-14.0, sx=2.0, sz=6.0),
    ]


@dataclass
class PlayerState:
    pos: Vec3 = field(default_factory=lambda: Vec3(0.0, 0.5, 21.0))
    yaw_deg: float = 180.0
    pitch_deg: float = 0.0
    roll_deg: float = 8.0
    speed: float = 4.8
    sprint_multiplier: float = 1.45
    bob_phase: float = 0.0
    fear_vision: bool = False
    stamina: float = 1.0
    exhausted: bool = False


@dataclass
class TigerEntity:
    stage: int = 1
    pos: Vec3 = field(default_factory=lambda: Vec3(0.0, 0.0, -26.0))
    speed: float = TIGER_CHASE_SPEED
    windup_sec: float = 0.0
    pounce_warning_sec: float = 0.0
    pounce_cooldown_sec: float = 0.0
    stumble_sec: float = 0.0
    chase_elapsed_sec: float = 0.0
    # Where the leap is aimed: from the tiger to where the player stood.
    pounce_aim: Vec3 | None = None

    @property
    def active(self) -> bool:
        return self.stage >= 3

    @property
    def gate_opens_in_sec(self) -> float:
        return max(0.0, GATE_OPENS_SEC - self.chase_elapsed_sec)


@dataclass
class WorldState:
    half_x: float = 8.0
    min_z: float = -25.0
    max_z: float = 23.0
    interact_radius: float = 3.0
    player_radius: float = 0.6
    friend_pos: Vec3 = field(default_factory=lambda: Vec3(0.0, 0.0, 17.5))
    gate_pos: Vec3 = field(default_factory=lambda: Vec3(0.0, 0.0, 23.5))
    awakening_elapsed: float = 0.0
    player: PlayerState = field(default_factory=PlayerState)
    tiger: TigerEntity = field(default_factory=TigerEntity)
    layouts: list[SectorLayout] = field(default_factory=default_sector_layouts)
    walls: list[WallBox] = field(default_factory=default_walls)
    townsfolk: list[Townsperson] = field(default_factory=default_townsfolk)

    def step_awakening(self, dt: float) -> None:
        self.awakening_elapsed += max(0.0, dt)
        t = min(1.0, self.awakening_elapsed / 3.0)
        eye_y = 0.5 + 1.2 * t
        roll = (1.0 - t) * 8.0 * math.sin(self.awakening_elapsed * 2.5)
        self.player.pos = Vec3(self.player.pos.x, eye_y, self.player.pos.z)
        self.player.roll_deg = roll

    def stand_up(self) -> None:
        self.player.pos = Vec3(self.player.pos.x, 1.7, self.player.pos.z)
        self.player.roll_deg = 0.0

    def is_facing_friend(self, tolerance_deg: float = 55.0) -> bool:
        dx = self.friend_pos.x - self.player.pos.x
        dz = self.friend_pos.z - self.player.pos.z
        desired_yaw = math.degrees(math.atan2(dx, dz)) % 360.0
        rel = abs((desired_yaw - self.player.yaw_deg + 180.0) % 360.0 - 180.0)
        return rel <= tolerance_deg

    def look_from(self, layout: SectorLayout) -> None:
        """Put the player exactly on the angle from which the proof makes sense."""
        self.player.pos = Vec3(layout.view_pos.x, 1.7, layout.view_pos.z)
        self.player.yaw_deg = layout.view_yaw_deg
        self.player.pitch_deg = layout.view_pitch_deg

    def angle_match(self, layout: SectorLayout) -> float:
        return angle_match(
            self.player.pos.distance_xz(layout.view_pos),
            self.player.yaw_deg - layout.view_yaw_deg,
        )

    def toggle_fear_vision(self) -> bool:
        self.player.fear_vision = not self.player.fear_vision
        return self.player.fear_vision

    def move_player(
        self, forward: float, strafe: float, dt: float, *, sprint: bool = False
    ) -> None:
        moving = forward != 0 or strafe != 0
        sprint = self._spend_stamina(dt, wants_sprint=sprint and moving)
        if self.tiger.pounce_warning_sec > 0 and strafe != 0:
            forward = 0.0  # a dodge is a full sidestep, even with forward held
        if dt <= 0 or not moving:
            return
        # While the camera is still turning, forward already means "to the exit".
        heading = self._yaw_to(self.gate_pos) if self.tiger.windup_sec > 0 else self.player.yaw_deg
        yaw_rad = math.radians(heading)
        fx, fz = math.sin(yaw_rad), math.cos(yaw_rad)
        # Right-handed OpenGL basis: right = forward x up = (-cos(yaw), 0, sin(yaw))
        rx, rz = -math.cos(yaw_rad), math.sin(yaw_rad)

        dx = fx * forward + rx * strafe
        dz = fz * forward + rz * strafe
        length = math.hypot(dx, dz)
        if length > 0:
            dx /= length
            dz /= length

        speed = self.player.speed * (self.player.sprint_multiplier if sprint else 1.0)
        step = speed * dt
        nx = max(-self.half_x, min(self.half_x, self.player.pos.x + dx * step))
        nz = max(self.min_z, min(self.max_z, self.player.pos.z + dz * step))
        old_x, old_z = self.player.pos.x, self.player.pos.z
        if not self._collides_with_walls(nx, self.player.pos.z):
            self.player.pos = Vec3(nx, self.player.pos.y, self.player.pos.z)
        if not self._collides_with_walls(self.player.pos.x, nz):
            self.player.pos = Vec3(self.player.pos.x, self.player.pos.y, nz)

        self._slide_around_people(dx, dz, step)
        self._nudge_townsfolk()

        moved = math.hypot(self.player.pos.x - old_x, self.player.pos.z - old_z)
        if moved > 1e-4:
            self.player.bob_phase += dt * (11.5 if sprint else 8.0)
            bob_y = 1.7 + 0.055 * math.sin(self.player.bob_phase)
            self.player.pos = Vec3(self.player.pos.x, bob_y, self.player.pos.z)

    def _spend_stamina(self, dt: float, *, wants_sprint: bool) -> bool:
        """Only the chase tires the player; return whether they can sprint now."""
        player = self.player
        if not self.tiger.active:
            player.stamina, player.exhausted = 1.0, False
            return wants_sprint
        if wants_sprint and not player.exhausted:
            player.stamina = max(0.0, player.stamina - dt / STAMINA_SPRINT_SEC)
            player.exhausted = player.stamina <= 0.0
            return True
        player.stamina = min(1.0, player.stamina + max(0.0, dt) / STAMINA_RECHARGE_SEC)
        if player.stamina >= STAMINA_RECOVERED:
            player.exhausted = False
        return False

    def _slide_around_people(self, dx: float, dz: float, step: float) -> None:
        """Slide past the story characters, who stand their ground."""
        if self.tiger.active:
            return  # they leave the stage when the tiger is real
        for body in [self.friend_pos, *(layout.witness_pos for layout in self.layouts)]:
            ox, oz = self.player.pos.x - body.x, self.player.pos.z - body.z
            dist = math.hypot(ox, oz)
            if dist >= BODY_DISTANCE:
                continue
            nx, nz = (ox / dist, oz / dist) if dist > 1e-6 else (-dx, -dz)
            side = -1.0 if (-nz * dx + nx * dz) < -1e-6 else 1.0
            sx = nx - nz * side * step / BODY_DISTANCE
            sz = nz + nx * side * step / BODY_DISTANCE
            length = math.hypot(sx, sz) or 1.0
            px = max(-self.half_x, min(self.half_x, body.x + sx / length * BODY_DISTANCE))
            pz = max(self.min_z, min(self.max_z, body.z + sz / length * BODY_DISTANCE))
            if not self._collides_with_walls(px, pz):
                self.player.pos = Vec3(px, self.player.pos.y, pz)

    def _nudge_townsfolk(self) -> None:
        """Townsfolk step aside, so a group of them can never trap the player."""
        for person in self.townsfolk:
            person.yield_to(self.player.pos, BODY_DISTANCE)

    def step_crowd(self, dt: float, voices: int, open_proof: str | None = None) -> None:
        step_townsfolk(
            self.townsfolk,
            dt,
            player_pos=self.player.pos,
            voices=voices,
            tiger_pos=self.tiger.pos if self.tiger.active else None,
            obstacles=self.obstacles(),
        )
        if dt > 0 and not self.tiger.active:
            self._clear_the_view(dt, open_proof)

    def _clear_the_view(self, dt: float, open_proof: str | None) -> None:
        """Nobody walks between the picture and whoever is looking at it."""
        for layout in self.layouts:
            if layout.sector_id != open_proof:
                continue
            target = layout.view_target
            make_way(self.townsfolk, layout.view_pos, target, dt)
            # The player is still looking for the spot: keep their own view clear too.
            if self.player.pos.distance_xz(target) <= PUZZLE_RANGE:
                make_way(self.townsfolk, self.player.pos, target, dt)

    def obstacles(self) -> list[tuple[float, float, float]]:
        """(x, z, radius) of everything the townsfolk must walk around."""
        spots = [*STREET_FURNITURE, (self.friend_pos.x, self.friend_pos.z, 0.9)]
        for layout in self.layouts:
            spots += [
                (layout.clue_pos.x, layout.clue_pos.z, 1.1),
                (layout.decoy_pos.x, layout.decoy_pos.z, 1.1),
                (layout.witness_pos.x, layout.witness_pos.z, 1.0),
                (layout.lantern_pos.x, layout.lantern_pos.z, 0.5),
                # Nobody may block the view of a puzzle.
                (layout.view_pos.x, layout.view_pos.z, 1.2),
            ]
        return spots

    def nearby_townsperson(self) -> Townsperson | None:
        return nearest_townsperson(self.townsfolk, self.player.pos)

    def angle_off_view(self, pos: Vec3) -> float:
        """Degrees between where the player looks and where ``pos`` is."""
        if self.player.pos.distance_xz(pos) < UNDERFOOT:
            return 0.0  # right at their feet: there is no direction to speak of
        return abs((self._yaw_to(pos) - self.player.yaw_deg + 180.0) % 360.0 - 180.0)

    def townsperson_in_view(self) -> Townsperson | None:
        """The neighbour within reach that the player is looking at."""
        facing = [
            (angle, person.ident, person)
            for person in self.townsfolk
            if person.pos.distance_xz(self.player.pos) <= TALK_RADIUS
            and (angle := self.angle_off_view(person.pos)) <= FOCUS_DEG
        ]
        return min(facing)[2] if facing else None

    def talk_to_townsperson(self, voices: int, person: Townsperson | None = None) -> str | None:
        person = person or self.nearby_townsperson()
        return None if person is None else speak(person, voices)

    def _collides_with_walls(self, x: float, z: float) -> bool:
        r = self.player_radius
        for w in self.walls:
            hx, hz = w.sx * 0.5 + r, w.sz * 0.5 + r
            if abs(x - w.cx) < hx and abs(z - w.cz) < hz:
                return True
        return False

    def rotate_player(self, dyaw: float, dpitch: float) -> None:
        self.player.yaw_deg = (self.player.yaw_deg + dyaw) % 360.0
        self.player.pitch_deg = max(-75.0, min(75.0, self.player.pitch_deg + dpitch))

    def set_tiger_stage(self, stage: int) -> None:
        self.tiger.stage = max(1, min(3, stage))
        if stage == 2:
            # A warning in the corner of the eye: beside the street, never in the way.
            self.tiger.pos = Vec3(6.8, 0.0, -23.0)
        elif stage >= 3:
            # Born behind the player, never on top of them, and it roars before charging.
            self.tiger.pos = Vec3(0.0, 0.0, self.player.pos.z - TIGER_SPAWN_GAP)
            self.tiger.windup_sec = TIGER_WINDUP_SEC
            self.tiger.pounce_cooldown_sec = POUNCE_COOLDOWN_SEC * 0.5
            self.tiger.pounce_warning_sec = 0.0
            self.tiger.stumble_sec = 0.0
            self.tiger.chase_elapsed_sec = 0.0
            self.player.yaw_deg = self._yaw_to(self.tiger.pos)
            self.player.pitch_deg = 0.0

    def _yaw_to(self, target: Vec3) -> float:
        dx, dz = target.x - self.player.pos.x, target.z - self.player.pos.z
        return math.degrees(math.atan2(dx, dz)) % 360.0

    def _turn_to_gate(self, dt: float) -> None:
        """Swing the camera so that it faces the exit exactly when the roar ends."""
        delta = (self._yaw_to(self.gate_pos) - self.player.yaw_deg + 180.0) % 360.0 - 180.0
        share = min(1.0, dt / max(self.tiger.windup_sec, dt))
        self.player.yaw_deg = (self.player.yaw_deg + delta * share) % 360.0

    def step_climax(self, dt: float) -> tuple[bool, bool]:
        """Advance the chase and return (caught, escaped)."""
        tiger = self.tiger
        if not tiger.active or dt <= 0:
            return False, False
        tiger.chase_elapsed_sec += dt
        if tiger.gate_opens_in_sec <= 0 and self._reached_gate():
            return False, True
        if tiger.windup_sec > 0:
            if tiger.windup_sec - dt <= TURN_TO_GATE_SEC:
                self._turn_to_gate(dt)
            tiger.windup_sec -= dt
            return False, False
        if tiger.stumble_sec > 0:
            tiger.stumble_sec -= dt
            return False, False
        if tiger.pounce_warning_sec > 0:
            tiger.pounce_warning_sec -= dt
            return (False, False) if tiger.pounce_warning_sec > 0 else (self._leap(), False)

        dx = self.player.pos.x - tiger.pos.x
        dz = self.player.pos.z - tiger.pos.z
        dist = math.hypot(dx, dz)
        tiger.pounce_cooldown_sec -= dt
        if tiger.pounce_cooldown_sec <= 0 and dist <= POUNCE_RANGE:
            # It crouches: this is the moment to jump aside.
            tiger.pounce_warning_sec = POUNCE_WARNING_SEC
            tiger.pounce_aim = Vec3(self.player.pos.x, 0.0, self.player.pos.z)
            return False, False

        speed = TIGER_CATCHUP_SPEED if dist > TIGER_CATCHUP_DISTANCE else tiger.speed
        step = min(speed * dt, max(0.0, dist - FOLLOW_DISTANCE))
        if step > 0:
            tiger.pos = Vec3(tiger.pos.x + dx / dist * step, 0.0, tiger.pos.z + dz / dist * step)
        return False, False

    def _leap(self) -> bool:
        """Land the pounce: it catches a player who did not step aside."""
        tiger = self.tiger
        aim = tiger.pounce_aim or self.player.pos
        # "Aside" is relative to where the player looks, so A and D always work.
        yaw = math.radians(self.player.yaw_deg)
        rx, rz = -math.cos(yaw), math.sin(yaw)
        sideways = abs((self.player.pos.x - aim.x) * rx + (self.player.pos.z - aim.z) * rz)
        tiger.pounce_cooldown_sec = POUNCE_COOLDOWN_SEC
        tiger.stumble_sec = POUNCE_STUMBLE_SEC
        if sideways >= DODGE_DISTANCE:
            tiger.pos = Vec3(aim.x, 0.0, aim.z)
            return False
        tiger.pos = Vec3(
            self.player.pos.x + math.sin(yaw) * CATCH_VIEW_DISTANCE,
            0.0,
            self.player.pos.z + math.cos(yaw) * CATCH_VIEW_DISTANCE,
        )
        return True

    def _reached_gate(self) -> bool:
        """The whole mouth of the gate counts, not just its exact centre."""
        pos = self.player.pos
        return pos.z >= self.max_z - 0.7 and abs(pos.x - self.gate_pos.x) <= GATE_HALF_WIDTH

    def nearest_interactable(
        self, sector_states: dict[str, str], only: str | None = None
    ) -> InteractableTarget | None:
        best: InteractableTarget | None = None
        for layout in self.layouts:
            if only is not None and layout.sector_id != only:
                continue
            state = sector_states.get(layout.sector_id, "pending")
            # A proof can be looked at again until its witness is settled.
            if state in ("pending", "clue_found"):
                d_clue = self.player.pos.distance_xz(layout.clue_pos)
                if d_clue <= self.interact_radius and (best is None or d_clue < best.distance):
                    best = InteractableTarget(TargetKind.CLUE, layout.sector_id, d_clue)
            if state == "pending":
                d_decoy = self.player.pos.distance_xz(layout.decoy_pos)
                if d_decoy <= self.interact_radius and (best is None or d_decoy < best.distance):
                    best = InteractableTarget(TargetKind.DECOY, layout.sector_id, d_decoy)
            if state in ("pending", "clue_found"):
                d_wit = self.player.pos.distance_xz(layout.witness_pos)
                if d_wit <= self.interact_radius and (best is None or d_wit < best.distance):
                    best = InteractableTarget(TargetKind.WITNESS, layout.sector_id, d_wit)
        return best
