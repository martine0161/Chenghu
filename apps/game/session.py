"""Headless Story Mode session coordinating rumor, world, and audio modules."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

from modules.archive.public import MatchArchivePort
from modules.audio.public import AudioPort, NullAudioAdapter
from modules.rumor.public import (
    BeliefEscalated,
    GameOutcome,
    MatchEnded,
    RumorService,
    RumorSnapshot,
    SectorDebunked,
    SectorId,
    TigerMaterialized,
)
from modules.world.public import InteractableTarget, TargetKind, WorldService, WorldSnapshot
from shared.clock import ClockPort
from shared.events import EventBus

from packages.contracts import EndingType, MatchResultCreate


@dataclass
class ActiveDialogue:
    sector_id: SectorId
    sector_name: str
    aura_label: str
    witness_claim: str
    option_1_text: str
    option_2_text: str
    has_clue: bool
    truth_option: int = 1


class GameSession:
    """Orchestrates the 5-minute Story Mode match across modules."""

    def __init__(
        self,
        clock: ClockPort,
        *,
        started: bool = True,
        skip_awakening: bool = False,
        audio: AudioPort | None = None,
        archive: MatchArchivePort | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self._clock = clock
        self._bus = EventBus()
        self._rumor = RumorService(clock=clock, event_bus=self._bus)
        self._world = WorldService()
        self._audio: AudioPort = audio or NullAudioAdapter()
        self._archive: MatchArchivePort | None = archive
        self.started = started
        # Without an RNG the truthful answer is always option 1 (deterministic tests).
        self._rng = rng
        self.active_dialogue: ActiveDialogue | None = None
        self._announced_sectors: set[SectorId] = set()
        self.status_banner: str = (
            'Amigo: "¿Qué haces tirado? ¿Un tigre?" — Pulsa [E] para levantarte y entrar al mercado.'
        )
        self._last_step_time = clock.now()

        self._bus.subscribe(BeliefEscalated, self._on_belief_escalated)
        self._bus.subscribe(SectorDebunked, self._on_sector_debunked)
        self._bus.subscribe(TigerMaterialized, self._on_tiger_materialized)
        self._bus.subscribe(MatchEnded, self._on_match_ended)

        if skip_awakening:
            self._finish_awakening()

    def start(self) -> None:
        self.started = True
        self._last_step_time = self._clock.now()
        self._rumor.reset_clock()
        self._audio.start_ambience()
        self._audio.play_cue("awakening_friend")

    def _finish_awakening(self) -> None:
        self._rumor.finish_awakening()
        self._world.stand_up()
        self._audio.play_cue("guide_start")
        self.status_banner = (
            "Avanza al Puesto de Sedas. Pulsa [F] (Vista del Miedo) para hallar la prueba [E]."
        )

    @property
    def is_over(self) -> bool:
        return self._rumor.snapshot().outcome in (
            GameOutcome.VICTORY_FULL,
            GameOutcome.VICTORY_BITTER,
            GameOutcome.DEFEAT_CAUGHT,
            GameOutcome.DEFEAT_TIMEOUT,
        )

    def toggle_fear_vision(self) -> None:
        if not self.started:
            return
        enabled = self._world.toggle_fear_vision()
        self._audio.play_cue("fear_vision_on" if enabled else "fear_vision_off")

    def _on_belief_escalated(self, event: BeliefEscalated) -> None:
        self._world.set_tiger_stage(event.voices)
        self._audio.set_tension(event.voices)
        if event.voices == 2:
            self._audio.play_cue("tiger_shadow")
            self.status_banner = "¡2/3 VOCES! Una sombra de tigre ya acecha en el mercado..."

    def _on_sector_debunked(self, event: SectorDebunked) -> None:
        self._audio.play_cue(f"debunk_{event.sector_id}")

    def _on_tiger_materialized(self, _event: TigerMaterialized) -> None:
        self.active_dialogue = None
        self._world.set_tiger_stage(3)
        self._audio.set_tension(3)
        self._audio.play_cue("tiger_roar")
        self.status_banner = "¡3/3 VOCES! ¡EL TIGRE ES REAL! ¡CORRE AL PORTÓN VERDE!"

    def _on_match_ended(self, event: MatchEnded) -> None:
        self._audio.set_tension(1)
        self._audio.play_cue(f"ending_{event.outcome}")
        if self._archive is not None:
            snap = self._rumor.snapshot()
            self._archive.record(
                MatchResultCreate(
                    outcome=EndingType(event.outcome),
                    belief_voices=snap.belief_voices,
                    debunked_count=snap.debunked_count,
                    elapsed_sec=min(300.0, 300.0 - snap.remaining_sec),
                )
            )

    def step(
        self,
        forward: float = 0.0,
        strafe: float = 0.0,
        dyaw: float = 0.0,
        dpitch: float = 0.0,
        *,
        sprint: bool = False,
    ) -> None:
        now = self._clock.now()
        dt = max(0.0, now - self._last_step_time)
        self._last_step_time = now

        if not self.started:
            return

        snap = self._rumor.update()
        if snap.outcome in (
            GameOutcome.AWAKENING,
            GameOutcome.IN_PROGRESS,
            GameOutcome.CLIMAX_CHASE,
        ):
            self._world.step_crowd(dt, snap.belief_voices)

        if snap.outcome == GameOutcome.AWAKENING:
            self._world.step_awakening(dt)
            self._world.look(dyaw, dpitch)
            return

        if snap.outcome in (
            GameOutcome.VICTORY_FULL,
            GameOutcome.VICTORY_BITTER,
            GameOutcome.DEFEAT_CAUGHT,
            GameOutcome.DEFEAT_TIMEOUT,
        ):
            return

        if self.active_dialogue is None:
            self._world.look(dyaw, dpitch)
            stride = self._stride()
            self._world.move(forward, strafe, dt, sprint=sprint)
            if self._stride() != stride:
                self._audio.play_cue("footstep")
            if snap.outcome == GameOutcome.IN_PROGRESS:
                self._check_proximity_callouts(snap)

        if snap.outcome == GameOutcome.CLIMAX_CHASE:
            caught, escaped = self._world.step_climax(dt)
            if caught:
                self._rumor.mark_caught_by_tiger()
            elif escaped:
                self._rumor.mark_escaped_gate()

    def _stride(self) -> int:
        """Index of the current step, derived from the head-bob cycle."""
        return int(self._world.snapshot().player.bob_phase // math.pi)

    def _check_proximity_callouts(self, snap: RumorSnapshot) -> None:
        if self._audio.is_voice_playing():
            return
        wsnap = self._world.snapshot()
        for layout in wsnap.layouts:
            sid = SectorId(layout.sector_id)
            if sid in self._announced_sectors:
                continue
            info = snap.sectors[sid]
            if info.state.value not in ("pending", "clue_found"):
                continue
            if wsnap.player.pos.distance_xz(layout.witness_pos) <= 10.5:
                self._announced_sectors.add(sid)
                self._audio.play_cue(f"witness_{sid.value}")
                self.status_banner = f'{info.name}: "{info.witness_claim}"'
                break

    def interact(self) -> None:
        if not self.started:
            return
        snap = self._rumor.snapshot()
        if snap.outcome == GameOutcome.AWAKENING:
            if self._world.is_facing_friend():
                self._finish_awakening()
            else:
                self.status_banner = (
                    "Mira hacia tu amigo frente a ti y pulsa [E] para despertar tu Vista del Miedo."
                )
            return

        if snap.outcome != GameOutcome.IN_PROGRESS:
            return
        if self.active_dialogue is not None:
            # Without evidence both answers fail, so the player may walk away.
            if not self.active_dialogue.has_clue:
                self.active_dialogue = None
                self.status_banner = "Busca la prueba con [F] y vuelve con el testigo."
            return

        target = self.nearest_target()
        if target is None or target.sector_id is None:
            line = self._world.talk_to_townsperson(snap.belief_voices)
            if line is not None:
                self._audio.play_cue("townsfolk_talk")
                self.status_banner = f'Vecino: "{line}"'
            return

        sector_id = SectorId(target.sector_id)
        sector = snap.sectors[sector_id]
        if target.kind == TargetKind.CLUE:
            self._rumor.inspect_clue(sector_id)
            self._audio.play_cue("clue_found")
            self.status_banner = (
                f"Examinaste: {sector.clue_text} -> Ahora confronta al testigo [E]."
            )
        elif target.kind == TargetKind.DECOY:
            self.status_banner = f"Examinaste: {sector.decoy_text}"
        elif target.kind == TargetKind.WITNESS:
            has_clue = sector.state.value == "clue_found"
            if sector_id not in self._announced_sectors:
                self._announced_sectors.add(sector_id)
                self._audio.play_cue(f"witness_{sector_id.value}")
            truth_option = 1 if self._rng is None else self._rng.choice((1, 2))
            options = (sector.option_truth_text, sector.option_wrong_text)
            if truth_option == 2:
                options = options[::-1]
            self.active_dialogue = ActiveDialogue(
                sector_id=sector_id,
                sector_name=sector.name,
                aura_label=sector.aura_label,
                witness_claim=sector.witness_claim,
                option_1_text=options[0],
                option_2_text=options[1],
                has_clue=has_clue,
                truth_option=truth_option,
            )

    def choose_dialogue_option(self, option: int) -> None:
        if not self.started or self.active_dialogue is None or option not in (1, 2):
            return
        dlg = self.active_dialogue
        self.active_dialogue = None
        if option == dlg.truth_option:
            self._rumor.confront_witness(dlg.sector_id, present_evidence=True)
            if self._rumor.sector_state(dlg.sector_id).value == "debunked":
                self.status_banner = f"¡{dlg.sector_name} calmado! Avanza por la calle."
            else:
                self.status_banner = (
                    "¡Acusaste sin prueba! El testigo entró en pánico y alimentó al Tigre."
                )
        else:
            self._rumor.confront_witness(dlg.sector_id, present_evidence=False)
            self.status_banner = "¡Seguiste la corriente al miedo! El Tigre tomó más forma."

    def nearest_target(self) -> InteractableTarget | None:
        snap = self._rumor.snapshot()
        states = {sid.value: info.state.value for sid, info in snap.sectors.items()}
        return self._world.nearest_interactable(states)

    def prompt_lines(self) -> list[str]:
        if not self.started:
            return []
        snap = self._rumor.snapshot()
        if snap.outcome in (
            GameOutcome.VICTORY_FULL,
            GameOutcome.VICTORY_BITTER,
            GameOutcome.DEFEAT_CAUGHT,
            GameOutcome.DEFEAT_TIMEOUT,
        ):
            return []
        if snap.outcome == GameOutcome.AWAKENING:
            if self._world.is_facing_friend():
                return [
                    'Amigo: "¡Ey! ¿Qué haces tirado? ¿Soñaste con un tigre?"',
                    "Pulsa [E] para levantarte y activar tu Vista del Miedo.",
                ]
            return [
                "Gira la cámara hacia tu amigo frente a ti...",
                "Míralo y pulsa [E] para levantarte.",
            ]
        if self.active_dialogue is not None:
            clue_note = (
                "(Pista examinada)"
                if self.active_dialogue.has_clue
                else "(Aún no examinaste la pista brillante con [F])"
            )
            lines = [
                f"{self.active_dialogue.sector_name} | {self.active_dialogue.aura_label}",
                f'"{self.active_dialogue.witness_claim}" {clue_note}',
                f"[1] {self.active_dialogue.option_1_text}",
                f"[2] {self.active_dialogue.option_2_text}",
            ]
            if not self.active_dialogue.has_clue:
                lines.append("[E] Volver a investigar")
            return lines
        target = self.nearest_target()
        if target is not None:
            labels = {
                TargetKind.CLUE: "Inspeccionar OBJETO BRILLANTE",
                TargetKind.DECOY: "Inspeccionar OBJETO PÁLIDO",
                TargetKind.WITNESS: "Hablar con TESTIGO",
            }
            return [f"Pulsa [E] para: {labels.get(target.kind, 'Interactuar')}", self.status_banner]
        if self._world.has_townsperson_nearby():
            return ["Pulsa [E] para: Escuchar al vecino", self.status_banner]
        return [self.status_banner]

    def snapshots(self) -> tuple[RumorSnapshot, WorldSnapshot]:
        return self._rumor.snapshot(), self._world.snapshot()
