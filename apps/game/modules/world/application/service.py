"""Application service for Story Mode 3D spatial state."""

from __future__ import annotations

from dataclasses import dataclass

from ..domain.models import (
    InteractableTarget,
    PlayerState,
    SectorLayout,
    TigerEntity,
    Vec3,
    WallBox,
    WorldState,
)


@dataclass(frozen=True)
class WorldSnapshot:
    player: PlayerState
    tiger: TigerEntity
    friend_pos: Vec3
    gate_pos: Vec3
    layouts: list[SectorLayout]
    walls: list[WallBox]
    half_x: float
    min_z: float
    max_z: float


class WorldService:
    """Use-case facade for Story Mode movement, Fear Vision, and tiger pursuit."""

    def __init__(self) -> None:
        self._state = WorldState()

    def step_awakening(self, dt: float) -> None:
        self._state.step_awakening(dt)

    def stand_up(self) -> None:
        self._state.stand_up()

    def is_facing_friend(self, tolerance_deg: float = 55.0) -> bool:
        return self._state.is_facing_friend(tolerance_deg=tolerance_deg)

    def toggle_fear_vision(self) -> bool:
        return self._state.toggle_fear_vision()

    def move(self, forward: float, strafe: float, dt: float, *, sprint: bool = False) -> None:
        self._state.move_player(forward, strafe, dt, sprint=sprint)

    def look(self, dyaw: float, dpitch: float) -> None:
        self._state.rotate_player(dyaw, dpitch)

    def set_tiger_stage(self, stage: int) -> None:
        self._state.set_tiger_stage(stage)

    def step_climax(self, dt: float) -> tuple[bool, bool]:
        return self._state.step_climax(dt)

    def nearest_interactable(self, sector_states: dict[str, str]) -> InteractableTarget | None:
        return self._state.nearest_interactable(sector_states)

    def snapshot(self) -> WorldSnapshot:
        return WorldSnapshot(
            player=self._state.player,
            tiger=self._state.tiger,
            friend_pos=self._state.friend_pos,
            gate_pos=self._state.gate_pos,
            layouts=self._state.layouts,
            walls=self._state.walls,
            half_x=self._state.half_x,
            min_z=self._state.min_z,
            max_z=self._state.max_z,
        )
