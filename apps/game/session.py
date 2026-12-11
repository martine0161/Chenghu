"""Headless Story Mode session coordinating rumor, world, and audio modules."""

from __future__ import annotations

import itertools
import math
import random
from collections import Counter
from dataclasses import dataclass

from modules.archive.public import MatchArchivePort
from modules.audio.public import AudioPort, NullAudioAdapter
from modules.rumor.public import (
    ENDING_NARRATIONS,
    INTERROGATIONS,
    RETURNING,
    SEEING,
    SILENCE_REACTION,
    STEP_HINTS,
    TRUTH,
    WONDERING,
    Answer,
    BeliefEscalated,
    GameOutcome,
    MatchEnded,
    RumorService,
    RumorSnapshot,
    SectorDebunked,
    SectorId,
    TigerMaterialized,
    decoy_thought,
    ending_story,
    reply_cue,
)
from modules.world.public import (
    InteractableTarget,
    TargetKind,
    Townsperson,
    Vec3,
    WorldService,
    WorldSnapshot,
)
from name_entry import ANONYMOUS
from shared.clock import ClockPort
from shared.events import EventBus

from packages.contracts import EndingType, MatchResultCreate

FRIEND_GREETING = "¡Ey! Dicen que hay un tigre. Nadie lo vio... pero ya todos lo repiten."
# Close enough to see who is talking.
CALLOUT_RADIUS = 5.0
QUESTION_SEC = 30.0
# The meter of the angle hunt shows up within this distance of what to look at.
HUNT_RANGE = 12.0
# Hold the right angle this long and the pieces lock.
HOLD_SEC = 0.8
# After this long hunting, footprints show where to stand.
HINT_AFTER_SEC = 20.0
# The reveal: the tiger, then the same pieces turning into the truth.
MORPH_AT_SEC = 3.0
MORPH_SEC = 1.4
REVEAL_SEC = 6.5
# Each of these readings plays a higher beep.
METER_STEPS = (0.4, 0.65, 0.85)
# How long the drawing of a proof stays on screen.
CLUE_CARD_SEC = 7.0
# Walking this far from the proof puts its drawing away.
CLUE_CARD_REACH = 1.5
# A message older than this is stale and leaves the screen.
BANNER_SEC = 8.0
# The floor trail is help for whoever is stuck: it waits this long on one step,
# fades in, and leaves once the player is this close.
TRAIL_AFTER_SEC = 12.0
TRAIL_FADE_SEC = 1.5
TRAIL_ARRIVED = 3.5
FLASH_SEC = 3.0
# After picking an answer the options move, so a double press would pick one blind.
ANSWER_LOCK_SEC = 1.0
ENDINGS = (
    GameOutcome.VICTORY_FULL,
    GameOutcome.VICTORY_BITTER,
    GameOutcome.DEFEAT_CAUGHT,
    GameOutcome.DEFEAT_TIMEOUT,
)


def deal_places(rng: random.Random) -> list[int]:
    """Where the right answer goes in each of the six questions of a match.

    Pure chance often repeats the same key, which feels rigged: every place is
    used twice and never two questions in a row.
    """
    places = [0, 0, 1, 1, 2, 2]
    while True:
        rng.shuffle(places)
        if all(a != b for a, b in itertools.pairwise(places)):
            return places


@dataclass(frozen=True)
class AngleHunt:
    """The player is looking for the angle from which a proof makes sense."""

    sector_id: str
    match: float
    hold: float
    hint: bool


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
        # What the result is filed under; the title screen fills it in.
        self.player_alias = ""
        # Without an RNG the answers keep the script order (deterministic tests).
        self._rng = rng
        self._places = deal_places(rng) if rng is not None else []
        self._place_of: dict[tuple[SectorId, int], int] = {}
        self.active_dialogue: ActiveDialogue | None = None
        self._answers_open_at = clock.now()
        self._announced_sectors: set[SectorId] = set()
        # The current story step, and since when the player has been on it.
        self._step: tuple[str, str] | None = None
        self._step_since = 0.0
        # Whether they went to a scene out of turn during this step.
        self._lost = False
        # A "go back to the witness" thought waiting for the voice to be free.
        self._return_due: SectorId | None = None
        # Angle hunt: since when each proof is waiting, and which are understood.
        self._hunt_since: dict[SectorId, float] = {}
        self._solved: set[SectorId] = set()
        self._aligned: tuple[SectorId, float] | None = None
        self._reveal: tuple[SectorId, float] | None = None
        self._truth_told = False
        self._meter_step = 0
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
        self.status_banner = "Escucha a la vendedora de sedas. Después busca su prueba: con [F] brilla."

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
        self._reveal = None
        self._world.set_tiger_stage(3)
        self._audio.set_tension(3)
        self._audio.play_cue("tiger_roar")
        self._flash = ("tiger", self._clock.now())
        self.status_banner = ""

    def _on_match_ended(self, event: MatchEnded) -> None:
        self._audio.set_tension(1)
        result = self._rumor.snapshot()
        if result.outcome == GameOutcome.DEFEAT_CAUGHT and not self._escaped:
            # The scream goes first: the narrator waits for it to end.
            self._audio.play_cue("screamer")
            self._flash = ("screamer", self._clock.now())
        self._audio.play_cue(f"ending_{self._ending_story()}")
        won = result.outcome in (GameOutcome.VICTORY_FULL, GameOutcome.VICTORY_BITTER)
        if won and result.debunked_count == result.total_sectors:
            # The last witness: this must not look like one more rumor calmed.
            self._flash = ("won", self._clock.now())
        if self._archive is not None:
            snap = self._rumor.snapshot()
            self._archive.record(
                MatchResultCreate(
                    player_alias=self.player_alias.strip() or ANONYMOUS,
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
        if (step := self._next_step()) != self._step:
            self._step, self._step_since, self._lost = step, now, False
        if self._at_the_wrong_scene():
            # They were told to follow the trail: it stays until this step is done.
            self._lost = True
        self._say_where_to_return(step)
        if snap.outcome in (
            GameOutcome.AWAKENING,
            GameOutcome.IN_PROGRESS,
            GameOutcome.CLIMAX_CHASE,
        ):
            open_proof = next(
                (sid.value for sid, s in snap.sectors.items() if s.state.value == "clue_found"),
                None,
            )
            self._world.step_crowd(dt, snap.belief_voices, open_proof)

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

        if self._reveal is not None and snap.outcome == GameOutcome.IN_PROGRESS:
            self._play_reveal(now)  # the player watches: no moving until it ends
        elif self.active_dialogue is None:
            self._world.look(dyaw, dpitch)
            stride = self._stride()
            self._world.move(forward, strafe, dt, sprint=sprint)
            if self._stride() != stride:
                self._audio.play_cue("footstep")
            if snap.outcome == GameOutcome.IN_PROGRESS:
                self._check_angle(now)
                self._check_proximity_callouts(snap)

        if snap.outcome == GameOutcome.CLIMAX_CHASE:
            caught, escaped = self._world.step_climax(dt)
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
            if sid in self._announced_sectors or sid != self.current_sector():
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

    def _layout(self, sector_id: SectorId):
        return next(
            layout
            for layout in self._world.snapshot().layouts
            if layout.sector_id == sector_id.value
        )

    def _hunted(self) -> SectorId | None:
        """The nearest examined proof that still needs its angle."""
        snap = self._rumor.snapshot()
        if snap.outcome != GameOutcome.IN_PROGRESS or self.active_dialogue is not None:
            return None
        here = self._world.snapshot().player.pos
        near = [
            (here.distance_xz(self._layout(sector_id).view_target), sector_id)
            for sector_id, info in snap.sectors.items()
            if info.state.value == "clue_found" and sector_id not in self._solved
        ]
        distance, sector_id = min(near, key=lambda item: item[0], default=(math.inf, None))
        return sector_id if distance <= HUNT_RANGE else None

    def angle_hunt(self) -> AngleHunt | None:
        sector_id = self._hunted()
        if sector_id is None or self._reveal is not None:
            return None
        now = self._clock.now()
        hold = 0.0
        if self._aligned is not None and self._aligned[0] == sector_id:
            hold = min(1.0, (now - self._aligned[1]) / HOLD_SEC)
        waited = now - self._hunt_since.get(sector_id, now)
        return AngleHunt(
            sector_id=sector_id.value,
            match=self._world.angle_match(self._layout(sector_id)),
            hold=hold,
            hint=waited >= HINT_AFTER_SEC,
        )

    def _check_angle(self, now: float) -> None:
        hunt = self.angle_hunt()
        if hunt is None:
            self._aligned = None
            self._meter_step = 0
            return
        sector_id = SectorId(hunt.sector_id)
        step = sum(hunt.match >= level for level in METER_STEPS)
        if step > self._meter_step:
            self._audio.play_cue(f"tune_{step}")
        self._meter_step = step
        if hunt.match < 1.0:
            self._aligned = None
        elif self._aligned is None or self._aligned[0] != sector_id:
            self._aligned = (sector_id, now)
        elif now - self._aligned[1] >= HOLD_SEC:
            self._start_reveal(sector_id, now)

    def _start_reveal(self, sector_id: SectorId, now: float) -> None:
        self._world.look_from(self._layout(sector_id))
        self._aligned, self._examined = None, None
        self._reveal, self._truth_told = (sector_id, now), False
        self._audio.play_cue("angle_locked")
        self._audio.play_cue(f"thought_see_{sector_id.value}")
        self.status_banner = SEEING[sector_id]

    def _play_reveal(self, now: float) -> None:
        sector_id, since = self._reveal
        if not self._truth_told and now - since >= MORPH_AT_SEC:
            self._truth_told = True
            self._audio.play_cue(f"thought_truth_{sector_id.value}")
            self.status_banner = TRUTH[sector_id]
        if now - since >= REVEAL_SEC:
            self._reveal = None
            self._solved.add(sector_id)
            self._return_due = sector_id
            self.status_banner = f"{TRUTH[sector_id]} Ahora habla con el testigo."

    def _say_where_to_return(self, step: tuple[str, str] | None) -> None:
        """Once the truth has been said, the inner voice names who to go back to."""
        sector_id = self._return_due
        if sector_id is None or self._reveal is not None:
            return
        if step != (sector_id.value, "witness") or self.active_dialogue is not None:
            self._return_due = None  # they are already there
        elif not self._audio.is_voice_playing():
            self._return_due = None
            self._audio.play_cue(f"thought_return_{sector_id.value}")
            self.status_banner = RETURNING[sector_id]

    def witness_marker(self) -> tuple[float, float, bool] | None:
        """(x, z, has the proof) of the witness the player has to talk to now."""
        step = self._next_step()
        if (
            not self.started
            or self._rumor.snapshot().outcome != GameOutcome.IN_PROGRESS
            or self.active_dialogue is not None
            or step is None
            or step[1] not in ("listen", "witness")
        ):
            return None
        layout = next(lay for lay in self._world.snapshot().layouts if lay.sector_id == step[0])
        return layout.witness_pos.x, layout.witness_pos.z, step[1] == "witness"

    def reveal(self) -> tuple[str, float] | None:
        """The sector being revealed and how far its tiger has turned into the truth."""
        if self._reveal is None:
            return None
        sector_id, since = self._reveal
        morph = (self._clock.now() - since - MORPH_AT_SEC) / MORPH_SEC
        return sector_id.value, max(0.0, min(1.0, morph))

    def solved_scenes(self) -> tuple[str, ...]:
        """Sectors whose proof the player has seen from the right angle."""
        return tuple(sorted(sector.value for sector in self._solved))

    def interact(self) -> None:
        if not self.started or self._reveal is not None:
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
        if (looked_at := self._neighbour_in_focus(target)) is not None:
            self._hear(looked_at, snap.belief_voices)
            return
        if target is None and (early := self._too_early()):
            self.status_banner = early
            return
        if target is None or target.sector_id is None:
            if (neighbour := self._world.nearby_townsperson()) is not None:
                self._hear(neighbour, snap.belief_voices)
            return

        sector_id = SectorId(target.sector_id)
        sector = snap.sectors[sector_id]
        if target.kind == TargetKind.CLUE:
            self._rumor.inspect_clue(sector_id)
            self._audio.play_cue("clue_found")
            self._audio.play_cue(f"thought_clue_{sector_id.value}")
            here = self._world.snapshot().player.pos
            self._examined = (sector_id.value, self._clock.now(), here)
            if sector_id in self._solved:
                self.status_banner = f"Encontraste: {sector.clue_text} Ahora habla con el testigo."
            else:
                self._hunt_since.setdefault(sector_id, self._clock.now())
                # Waits for the description of the proof to finish.
                self._audio.play_cue(f"thought_angle_{sector_id.value}")
                self.status_banner = f"Encontraste: {sector.clue_text} {WONDERING[sector_id]}"
        elif target.kind == TargetKind.DECOY:
            self._audio.play_cue(f"thought_decoy_{sector_id.value}")
            self.status_banner = decoy_thought(sector.decoy_text)
        elif target.kind == TargetKind.WITNESS:
            first_time = sector_id not in self._announced_sectors
            if first_time:
                self._announced_sectors.add(sector_id)
                self._audio.play_cue(f"witness_{sector_id.value}")
            if sector.state.value != "clue_found":
                # Not on top of the witness, who may still be telling the story.
                if not first_time and not self._audio.is_voice_playing():
                    self._audio.play_cue("thought_need_proof")
                self.status_banner = (
                    f'"{sector.witness_claim}" Antes de discutirlo, busca una prueba cerca.'
                )
                return
            if sector_id not in self._solved:
                if not first_time and not self._audio.is_voice_playing():
                    self._audio.play_cue("thought_need_angle")
                self.status_banner = (
                    f'"{sector.witness_claim}" Antes de responderle, mira su prueba desde el ángulo justo.'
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
            key = (sector_id, step)
            self._place_of.setdefault(key, self._places[len(self._place_of)])
            right = next(a for a in answers if a.correct)
            answers.remove(right)
            answers.insert(self._place_of[key], right)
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

    def heard_witnesses(self) -> tuple[str, ...]:
        """Sectors whose witness has already told their story."""
        return tuple(sorted(sector.value for sector in self._announced_sectors))

    def current_sector(self) -> SectorId | None:
        """The scene the story is at: they are solved one after another."""
        sectors = self._rumor.snapshot().sectors
        return next(
            (sid for sid in SectorId if sectors[sid].state.value in ("pending", "clue_found")),
            None,
        )

    def _hear(self, neighbour: Townsperson, voices: int) -> None:
        line = self._world.talk_to_townsperson(voices, neighbour)
        if line is not None:
            self._audio.play_cue(neighbour.speech_cue)
            self.status_banner = f'Vecino: "{line}"'

    def _neighbour_in_focus(self, target: InteractableTarget | None) -> Townsperson | None:
        """The neighbour the player is looking at, even right beside a scene object."""
        person = self._world.townsperson_in_view()
        if person is None:
            return None
        if target is None:  # maybe something of a later scene
            states = {sid.value: s.state.value for sid, s in self._rumor.snapshot().sectors.items()}
            target = self._world.nearest_interactable(states)
        if target is None or target.sector_id is None:
            return person
        layout = next(
            lay for lay in self._world.snapshot().layouts if lay.sector_id == target.sector_id
        )
        thing = {
            TargetKind.CLUE: layout.clue_pos,
            TargetKind.DECOY: layout.decoy_pos,
            TargetKind.WITNESS: layout.witness_pos,
        }[target.kind]
        if self._world.angle_off_view(thing) <= self._world.angle_off_view(person.pos):
            return None
        return person

    def _next_step(self) -> tuple[str, str] | None:
        """Where the story goes next: (scene, what to do there)."""
        current = self.current_sector()
        if current is None:
            return None
        if self._rumor.snapshot().sectors[current].state.value == "clue_found":
            return current.value, "witness" if current in self._solved else "angle"
        return current.value, "clue" if current in self._announced_sectors else "listen"

    def _at_the_wrong_scene(self) -> bool:
        return self.nearest_target() is None and bool(self._too_early())

    def guide_trail(self) -> tuple[float, float, float] | None:
        """(x, z, strength) the floor trail leads to, when the player needs it."""
        snap = self._rumor.snapshot()
        step = self._next_step()
        if (
            not self.started
            or snap.outcome != GameOutcome.IN_PROGRESS
            or self.active_dialogue is not None
            or self._reveal is not None
            or step is None
        ):
            return None
        lost = self._at_the_wrong_scene() or (self._lost and step == self._step)
        if step[1] == "angle" and not lost:
            return None  # that one is a puzzle, with its own hint
        waited = self._clock.now() - self._step_since if step == self._step else 0.0
        # Going back to the witness is easy to miss, so that trail does not wait.
        delay = 0.0 if step[1] == "witness" else TRAIL_AFTER_SEC
        strength = max(0.0, min(1.0, (waited - delay) / TRAIL_FADE_SEC))
        if lost:
            strength = 1.0  # the message just told them to follow it
        world = self._world.snapshot()
        layout = next(lay for lay in world.layouts if lay.sector_id == step[0])
        goal = layout.clue_pos if step[1] in ("clue", "angle") else layout.witness_pos
        if strength <= 0.0 or world.player.pos.distance_xz(goal) <= TRAIL_ARRIVED:
            return None
        return goal.x, goal.z, strength

    def nearest_target(self) -> InteractableTarget | None:
        """What the player can use right now: only things of the current scene."""
        current = self.current_sector()
        if current is None:
            return None
        sectors = self._rumor.snapshot().sectors
        return self._world.nearest_interactable({current.value: sectors[current].state.value}, only=current.value)

    def _too_early(self) -> str:
        """What to say to a player who is at a scene whose turn has not come."""
        current = self.current_sector()
        if current is None:
            return ""
        snap = self._rumor.snapshot()
        states = {sid.value: info.state.value for sid, info in snap.sectors.items()}
        target = self._world.nearest_interactable(states)
        if target is None or target.sector_id == current.value:
            return ""
        speaker = INTERROGATIONS[current].speaker
        who = f"{speaker[0].lower()}{speaker[1:]}"
        return f"Todavía no. Primero desmiente a {who}: sigue las flechas del suelo.".replace(" a el ", " al ")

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
        if self._reveal is not None:
            return [self._fresh_banner()]
        target = self.nearest_target()
        if self._neighbour_in_focus(target) is not None:
            return ["Pulsa [E] para escuchar al vecino", self._fresh_banner()]
        if target is not None:
            action = "hablar con el testigo" if target.kind == TargetKind.WITNESS else "examinar el objeto"
            tip = self._fresh_banner()
            if not tip and target.kind == TargetKind.CLUE and self.angle_hunt() is not None:
                tip = "Retrocede y muévete hasta que los pedazos encajen."
            return [f"Pulsa [E] para {action}", tip]
        if early := self._too_early():
            return [early]
        if self._world.has_townsperson_nearby():
            return ["Pulsa [E] para escuchar al vecino", self._fresh_banner()]
        if self.angle_hunt() is not None:
            return ["Muévete y mira la prueba hasta que los pedazos encajen", self._fresh_banner()]
        return [self._fresh_banner()]

    def _fresh_banner(self) -> str:
        return self._banner if self._clock.now() - self._banner_since < BANNER_SEC else ""

    def snapshots(self) -> tuple[RumorSnapshot, WorldSnapshot]:
        return self._rumor.snapshot(), self._world.snapshot()
