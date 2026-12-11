"""Headless Story Mode session coordinating rumor, world, and audio modules."""

from __future__ import annotations

import math
import random
from collections import Counter
from dataclasses import dataclass

from modules.archive.public import MatchArchivePort
from modules.audio.public import AudioPort, NullAudioAdapter
from modules.rumor.public import (
    ENDING_NARRATIONS,
    INTERROGATIONS,
    SILENCE_REACTION,
    STEP_HINTS,
    Answer,
    BeliefEscalated,
    GameOutcome,
    MatchEnded,
    RumorService,
    RumorSnapshot,
    SectorDebunked,
    SectorId,
    TigerMaterialized,
    ending_story,
    reply_cue,
)
from modules.world.public import InteractableTarget, TargetKind, Vec3, WorldService, WorldSnapshot
from shared.clock import ClockPort
from shared.events import EventBus

from packages.contracts import EndingType, MatchResultCreate

FRIEND_GREETING = "¡Ey! Dicen que hay un tigre. Nadie lo vio... pero ya todos lo repiten."
# Close enough to see who is talking.
CALLOUT_RADIUS = 5.0
QUESTION_SEC = 30.0
# How long the drawing of a proof stays on screen.
CLUE_CARD_SEC = 7.0
# Walking this far from the proof puts its drawing away.
CLUE_CARD_REACH = 1.5
# A message older than this is stale and leaves the screen.
BANNER_SEC = 8.0
FLASH_SEC = 3.0
# After picking an answer the options move, so a double press would pick one blind.
ANSWER_LOCK_SEC = 1.0
ENDINGS = (
    GameOutcome.VICTORY_FULL,
    GameOutcome.VICTORY_BITTER,
    GameOutcome.DEFEAT_CAUGHT,
    GameOutcome.DEFEAT_TIMEOUT,
)


@dataclass
class ActiveDialogue:
    """One question on screen. Wrong answers disappear once chosen."""

    sector_id: SectorId
    speaker: str
    step: int
    step_label: str
    witness_line: str
    answers: list[Answer]
    deadline: float
    clue: str
    reaction: str = ""
    hint: str = ""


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
        # Without an RNG the answers keep the script order (deterministic tests).
        self._rng = rng
        self.active_dialogue: ActiveDialogue | None = None
        self._answers_open_at = clock.now()
        self._announced_sectors: set[SectorId] = set()
        self._tiger_buildup_sec: float = 0.0
        self._dilation_sec: float = 0.0
        self.mistakes: list[str] = []
        self._mistake_cause = ""
        self._escaped = False
        self._caught = False
        self._flash: tuple[str, float] | None = None
        self._examined: tuple[str, float, Vec3] | None = None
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
            "Ve al Puesto de Sedas. Pulsa [F] y la prueba verdadera brillará."
        )

    @property
    def status_banner(self) -> str:
        return self._banner

    @status_banner.setter
    def status_banner(self, text: str) -> None:
        self._banner = text
        self._banner_since = self._clock.now()

    @property
    def is_over(self) -> bool:
        return self._rumor.snapshot().outcome in ENDINGS

    def toggle_fear_vision(self) -> None:
        if not self.started:
            return
        enabled = self._world.toggle_fear_vision()
        self._audio.play_cue("fear_vision_on" if enabled else "fear_vision_off")

    def _on_belief_escalated(self, event: BeliefEscalated) -> None:
        self.mistakes.append(self._mistake_cause or "pasaron 3 minutos sin ningún avance")
        self._mistake_cause = ""
        self._world.set_tiger_stage(event.voices)
        self._audio.set_tension(event.voices)
        if event.voices == 2:
            # No warning on purpose: it says who believes now, not what comes next.
            self._flash = ("error", self._clock.now())
            self._audio.play_cue("tiger_shadow")

    def _on_sector_debunked(self, event: SectorDebunked) -> None:
        self._flash = ("calm", self._clock.now())
        self._audio.play_cue(f"debunk_{event.sector_id}")

    def _on_tiger_materialized(self, _event: TigerMaterialized) -> None:
        self.active_dialogue = None
        self._world.set_tiger_stage(3)
        self._audio.set_tension(3)
        self._audio.play_cue("tiger_roar")
        self._flash = ("tiger", self._clock.now())
        self._tiger_buildup_sec = 2.8
        self._dilation_sec = 4.5
        self.status_banner = "¡TRES VOCES! ¡EL TIGRE COBRA VIDA — CORRE A LA PUERTA!"

    def time_dilation_strength(self) -> float:
        """Smooth 0..1 Sandevistan-style time dilation strength during climax."""
        if self._dilation_sec <= 0.0:
            return 0.0
        # 0.5s ramp-in from 4.5s down to 4.0s, 0.8s ramp-out below 0.8s
        if self._dilation_sec > 4.0:
            return max(0.0, min(1.0, (4.5 - self._dilation_sec) / 0.5))
        if self._dilation_sec < 0.8:
            return max(0.0, min(1.0, self._dilation_sec / 0.8))
        return 1.0

    def _on_match_ended(self, event: MatchEnded) -> None:
        self._audio.set_tension(1)
        if event.outcome == GameOutcome.DEFEAT_CAUGHT.value:
            self._audio.play_cue("screamer")
            self._flash = ("screamer", self._clock.now())
        else:
            self._audio.play_cue(f"ending_{self._ending_story()}")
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

    def _ending_story(self) -> str:
        return ending_story(self._rumor.snapshot().outcome, escaped=self._escaped)

    @property
    def escaped(self) -> bool:
        """The player ran out through the city gate."""
        return self._escaped

    def ending_narration(self) -> str:
        """What the narrator is saying about this ending, for the subtitles."""
        return ENDING_NARRATIONS[self._ending_story()] if self.is_over else ""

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
            env_scale = 1.0 - 0.65 * self.time_dilation_strength()
            self._world.step_crowd(dt * env_scale, snap.belief_voices)

        if snap.outcome == GameOutcome.AWAKENING:
            self._world.step_awakening(dt)
            self._world.look(dyaw, dpitch)
            return

        if snap.outcome in ENDINGS:
            self.active_dialogue = None
            return

        if self.active_dialogue is not None and now >= self.active_dialogue.deadline:
            self._answer_with_silence()
            snap = self._rumor.snapshot()

        if self.active_dialogue is None:
            self._world.look(dyaw, dpitch)
            stride = self._stride()
            self._world.move(forward, strafe, dt, sprint=sprint)
            if self._stride() != stride:
                self._audio.play_cue("footstep")
            if snap.outcome == GameOutcome.IN_PROGRESS:
                self._check_proximity_callouts(snap)

        if snap.outcome == GameOutcome.CLIMAX_CHASE:
            if self._tiger_buildup_sec > 0.0:
                self._tiger_buildup_sec = max(0.0, self._tiger_buildup_sec - dt)
                climax_dt = dt * 0.15
            else:
                if self._dilation_sec > 0.0:
                    self._dilation_sec = max(0.0, self._dilation_sec - dt)
                climax_dt = dt * (1.0 - 0.65 * self.time_dilation_strength())
            caught, escaped = self._world.step_climax(climax_dt)
            if caught:
                self._caught = True
                self._rumor.mark_caught_by_tiger()
            elif escaped:
                self._escaped = True
                self._rumor.mark_escaped_gate()

    def _stride(self) -> int:
        """Index of the current step, derived from the head-bob cycle."""
        return int(self._world.snapshot().player.bob_phase // math.pi)

    def _check_proximity_callouts(self, snap: RumorSnapshot) -> None:
        if self._audio.is_voice_playing():
            return
        # The banner may be holding a clue the player is still reading: speak, but keep it.
        clue_pending = any(s.state.value == "clue_found" for s in snap.sectors.values())
        wsnap = self._world.snapshot()
        for layout in wsnap.layouts:
            sid = SectorId(layout.sector_id)
            if sid in self._announced_sectors:
                continue
            info = snap.sectors[sid]
            if info.state.value not in ("pending", "clue_found"):
                continue
            if wsnap.player.pos.distance_xz(layout.witness_pos) <= CALLOUT_RADIUS:
                self._announced_sectors.add(sid)
                self._audio.play_cue(f"witness_{sid.value}")
                if not clue_pending:
                    self.status_banner = f'{info.name}: "{info.witness_claim}"'
                break

    def interact(self) -> None:
        if not self.started:
            return
        if self.dismiss_clue_card():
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

        if snap.outcome != GameOutcome.IN_PROGRESS or self.active_dialogue is not None:
            return

        target = self.nearest_target()
        if target is None or target.sector_id is None:
            neighbour = self._world.nearby_townsperson()
            line = self._world.talk_to_townsperson(snap.belief_voices)
            if neighbour is not None and line is not None:
                self._audio.play_cue(neighbour.speech_cue)
                self.status_banner = f'Vecino: "{line}"'
            else:
                self.status_banner = "No hay nadie cerca con quien hablar."
            return

        sector_id = SectorId(target.sector_id)
        sector = snap.sectors[sector_id]
        if target.kind == TargetKind.CLUE:
            self._rumor.inspect_clue(sector_id)
            self._audio.play_cue("clue_found")
            here = self._world.snapshot().player.pos
            self._examined = (sector_id.value, self._clock.now(), here)
            self.status_banner = f"Encontraste: {sector.clue_text} Ahora habla con el testigo."
        elif target.kind == TargetKind.DECOY:
            self.status_banner = f"{sector.decoy_text} Esto no explica el rumor."
        elif target.kind == TargetKind.WITNESS:
            if sector.state.value == "debunked":
                self.status_banner = "Ya desmentiste a este testigo."
                return
            if sector.state.value == "convinced":
                self.status_banner = "Este testigo no quiere hablar contigo; ya cree en el tigre."
                return
            if sector_id not in self._announced_sectors:
                self._announced_sectors.add(sector_id)
                self._audio.play_cue(f"witness_{sector_id.value}")
            if sector.state.value != "clue_found":
                self.status_banner = (
                    f'"{sector.witness_claim}" Necesitas encontrar más evidencias cerca.'
                )
                return
            self._ask(sector_id, step=0)

    def _ask(self, sector_id: SectorId, step: int) -> None:
        self._examined = None
        interrogation = INTERROGATIONS[sector_id]
        question = interrogation.questions[step]
        self._audio.play_cue(f"witness_{sector_id.value}" if step == 0 else f"ask_{sector_id.value}")
        answers = list(question.answers)
        if self._rng is not None:
            self._rng.shuffle(answers)
        self.active_dialogue = ActiveDialogue(
            sector_id=sector_id,
            speaker=interrogation.speaker,
            step=step,
            step_label=question.step_label,
            witness_line=question.witness_line,
            answers=answers,
            deadline=self._clock.now() + QUESTION_SEC,
            clue=self._rumor.snapshot().sectors[sector_id].clue_text,
        )

    def choose_dialogue_option(self, option: int) -> None:
        dialogue = self.active_dialogue
        if not self.started or dialogue is None or not 1 <= option <= len(dialogue.answers):
            return
        if self._clock.now() < self._answers_open_at:
            return
        self._answers_open_at = self._clock.now() + ANSWER_LOCK_SEC
        answer = dialogue.answers[option - 1]
        reply = reply_cue(dialogue.sector_id, dialogue.step, answer)
        if not answer.correct:
            dialogue.answers.remove(answer)
            self._fail_question(dialogue, answer.reaction, "respondiste mal a", reply)
        elif dialogue.step == 0:
            self._audio.play_cue("clue_found")
            self._ask(dialogue.sector_id, step=1)
        else:
            self.active_dialogue = None
            self.status_banner = f'{dialogue.speaker}: "{answer.reaction}"'
            # Spoken before the verdict, so an ending narration queues after it.
            self._audio.play_cue(reply)
            self._rumor.confront_witness(dialogue.sector_id, present_evidence=True)

    def _answer_with_silence(self) -> None:
        dialogue = self.active_dialogue
        if dialogue is not None:
            cue = f"silence_{dialogue.sector_id.value}"
            self._fail_question(dialogue, SILENCE_REACTION, "te quedaste callado ante", cue)

    def _fail_question(
        self, dialogue: ActiveDialogue, reaction: str, what: str, voice_cue: str
    ) -> None:
        dialogue.reaction = reaction
        dialogue.hint = STEP_HINTS[dialogue.step]
        dialogue.deadline = self._clock.now() + QUESTION_SEC
        speaker = dialogue.speaker[0].lower() + dialogue.speaker[1:]
        self._mistake_cause = f"{what} {speaker}".replace(" a el ", " al ")
        self._audio.play_cue("rumor_grows")
        self._audio.play_cue(voice_cue)
        # A new believer raises its own flash while the answer is processed.
        if self._rumor.answer_wrong(dialogue.sector_id, self._mistake_cause):
            self._flash = ("warning", self._clock.now())
        self._mistake_cause = ""

    def time_to_answer(self) -> float:
        """Fraction of the answering time left, from 1.0 down to 0.0."""
        if self.active_dialogue is None:
            return 0.0
        return max(0.0, min(1.0, (self.active_dialogue.deadline - self._clock.now()) / QUESTION_SEC))

    def clue_card(self) -> str | None:
        """The sector whose proof should be drawn on screen right now, if any."""
        if self._examined is None or self.active_dialogue is not None:
            return None
        sector_id, since, where = self._examined
        if self._rumor.snapshot().outcome != GameOutcome.IN_PROGRESS:
            return None
        if self._world.snapshot().player.pos.distance_xz(where) > CLUE_CARD_REACH:
            return None
        return sector_id if self._clock.now() - since < CLUE_CARD_SEC else None

    def dismiss_clue_card(self) -> bool:
        """Put the proof away. Return False when none was on screen."""
        if self.clue_card() is None:
            return False
        self._examined = None
        return True

    def flash(self) -> tuple[str, float] | None:
        """The latest big event ("calm", "error" or "tiger") and its fading strength."""
        if self._flash is None:
            return None
        kind, since = self._flash
        strength = 1.0 - (self._clock.now() - since) / FLASH_SEC
        return (kind, strength) if strength > 0 else None

    def ending_summary(self) -> list[str]:
        """Why the match ended the way it did, in the player's words."""
        snap = self._rumor.snapshot()
        solved = f"{snap.debunked_count} de {snap.total_sectors}"
        if snap.outcome == GameOutcome.VICTORY_FULL:
            return ["GANASTE porque desmentiste a los 3 testigos sin equivocarte."]
        if snap.outcome == GameOutcome.DEFEAT_TIMEOUT:
            return [f"PERDISTE porque se acabaron los 5 minutos con {solved} rumores desmentidos."]
        if snap.outcome == GameOutcome.VICTORY_BITTER:
            first = (
                f"GANASTE, a medias: escapaste del tigre y desmentiste {solved} rumores."
                if self._escaped
                else "GANASTE, a medias: desmentiste a los 3, pero el rumor alcanzó a crecer."
            )
        elif snap.outcome == GameOutcome.DEFEAT_CAUGHT:
            if self._escaped:
                first = "PERDISTE: sobreviviste, pero la mentira ganó. No desmentiste ningún rumor."
            elif self._caught:
                first = "PERDISTE porque el tigre te alcanzó."
            else:
                first = "PERDISTE porque no llegaste al portón a tiempo."
        else:
            return []
        reasons = [
            f"El rumor creció porque {cause}{f' ({times} veces)' if times > 1 else ''}."
            for cause, times in Counter(self.mistakes).items()
        ]
        return [first, *reasons]

    def nearest_target(self) -> InteractableTarget | None:
        snap = self._rumor.snapshot()
        states = {sid.value: info.state.value for sid, info in snap.sectors.items()}
        return self._world.nearest_interactable(states)

    def prompt_lines(self) -> list[str]:
        if not self.started:
            return []
        snap = self._rumor.snapshot()
        # The chase and the endings have their own screens.
        if snap.outcome in (*ENDINGS, GameOutcome.CLIMAX_CHASE):
            return []
        if snap.outcome == GameOutcome.AWAKENING:
            if self._world.is_facing_friend():
                return [
                    f'Amigo: "{FRIEND_GREETING}"',
                    "Pulsa [E] para levantarte y averiguar la verdad.",
                ]
            return [
                "Alguien te está hablando...",
                "Mueve el mouse para mirar a tu amigo y pulsa [E].",
            ]
        if self.active_dialogue is not None:
            return []
        target = self.nearest_target()
        if target is not None:
            action = "hablar con el testigo" if target.kind == TargetKind.WITNESS else "examinar el objeto"
            return [f"Pulsa [E] para {action}", self._fresh_banner()]
        if self._world.has_townsperson_nearby():
            return ["Pulsa [E] para escuchar al vecino", self._fresh_banner()]
        return [self._fresh_banner()]

    def _fresh_banner(self) -> str:
        return self._banner if self._clock.now() - self._banner_since < BANNER_SEC else ""

    def snapshots(self) -> tuple[RumorSnapshot, WorldSnapshot]:
        return self._rumor.snapshot(), self._world.snapshot()
