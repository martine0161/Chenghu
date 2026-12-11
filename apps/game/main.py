"""Composition Root and interactive PyGame + ModernGL Story Mode loop."""

from __future__ import annotations

import os
import random
import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import pygame
from controls import KeyAction, answer_for_key, route_key, should_pause_on_focus_loss
from modules.archive.public import (
    BackgroundArchive,
    HttpApiArchiveAdapter,
    LocalJsonArchiveAdapter,
)
from modules.audio.public import PygameAudioAdapter
from modules.rendering.public import (
    DialogueView,
    HudView,
    HuntView,
    ModernGLStoryRenderer,
    TownspersonView,
    ViewpointView,
)
from modules.rumor.public import SectorId
from name_entry import NameEntry, TitleAction, api_url
from session import GameSession
from shared.clock import PausableClock, SystemClock


def _hud_view(session: GameSession) -> HudView:
    rumor, world = session.snapshots()
    dialogue = session.active_dialogue
    flash = session.flash()
    card = session.clue_card()
    hunt = session.angle_hunt()
    return HudView(
        dialogue=None
        if dialogue is None
        else DialogueView(
            speaker=dialogue.speaker,
            step=dialogue.step,
            step_label=dialogue.step_label,
            witness_line=dialogue.witness_line,
            options=tuple(answer.text for answer in dialogue.answers),
            reaction=dialogue.reaction,
            clue=dialogue.clue,
            hint=dialogue.hint,
            time_left=session.time_to_answer(),
        ),
        flash_kind=flash[0] if flash else None,
        flash_strength=flash[1] if flash else 0.0,
        ending_lines=tuple(session.ending_summary()),
        ending_story=session.ending_narration(),
        escaped=session.escaped,
        player_name=session.player_alias,
        trail=session.guide_trail(),
        marker=session.witness_marker(),
        heard=session.heard_witnesses(),
        solved=session.solved_scenes(),
        viewpoints=tuple(
            ViewpointView(
                layout.sector_id,
                (layout.view_pos.x, layout.view_pos.z),
                (layout.view_target.x, layout.view_target.y, layout.view_target.z),
                (layout.clue_pos.x, layout.clue_pos.z),
            )
            for layout in world.layouts
        ),
        hunt=None
        if hunt is None
        else HuntView(hunt.sector_id, hunt.match, hunt.hold, hunt.hint),
        reveal=session.reveal(),
        stamina=world.player.stamina,
        exhausted=world.player.exhausted,
        pouncing=world.tiger.pounce_warning_sec > 0,
        gate_opens_in=world.tiger.gate_opens_in_sec,
        chase_time_left=rumor.climax_remaining_sec,
        escape_wins=rumor.debunked_count > 0,
        clue_card=card,
        clue_card_text=rumor.sectors[SectorId(card)].clue_text if card else "",
    )


def render_frame(renderer: ModernGLStoryRenderer, session: GameSession, *, paused: bool) -> None:
    """Draw the current state of the session."""
    rumor_snap, world_snap = session.snapshots()
    active_dlg = (
        session.active_dialogue.sector_id.value
        if session.active_dialogue is not None
        else None
    )

    renderer.render(
        started=session.started,
        fear_vision=world_snap.player.fear_vision,
        player_pos=(
            world_snap.player.pos.x,
            world_snap.player.pos.y,
            world_snap.player.pos.z,
        ),
        yaw_deg=world_snap.player.yaw_deg,
        pitch_deg=world_snap.player.pitch_deg,
        roll_deg=world_snap.player.roll_deg,
        belief_voices=rumor_snap.belief_voices,
        remaining_sec=rumor_snap.remaining_sec,
        climax_remaining_sec=rumor_snap.climax_remaining_sec,
        debunked_count=rumor_snap.debunked_count,
        total_sectors=rumor_snap.total_sectors,
        outcome=rumor_snap.outcome.value,
        sector_states={
            sid.value: info.state.value for sid, info in rumor_snap.sectors.items()
        },
        layouts=[
            (
                l.sector_id,
                (l.lantern_pos.x, l.lantern_pos.y, l.lantern_pos.z),
                (l.clue_pos.x, l.clue_pos.y, l.clue_pos.z),
                (l.decoy_pos.x, l.decoy_pos.y, l.decoy_pos.z),
                (l.witness_pos.x, l.witness_pos.y, l.witness_pos.z),
            )
            for l in world_snap.layouts
        ],
        walls=[(w.cx, w.cz, w.sx, w.sz, w.height) for w in world_snap.walls],
        friend_pos=(
            world_snap.friend_pos.x,
            world_snap.friend_pos.y,
            world_snap.friend_pos.z,
        ),
        gate_pos=(world_snap.gate_pos.x, world_snap.gate_pos.y, world_snap.gate_pos.z),
        tiger_stage=world_snap.tiger.stage,
        tiger_pos=(world_snap.tiger.pos.x, world_snap.tiger.pos.y, world_snap.tiger.pos.z),
        prompt_lines=session.prompt_lines(),
        paused=paused,
        hud=_hud_view(session),
        active_dialogue_sector=active_dlg,
        has_nearby_target=session.nearest_target() is not None,
        townsfolk=[
            TownspersonView(
                x=p.pos.x,
                z=p.pos.z,
                heading=p.heading,
                walk=p.walk,
                phase=p.phase,
                gesture=p.gesture,
                variant=p.variant,
                speech=p.speech,
            )
            for p in world_snap.townsfolk
        ],
    )


def run_game() -> None:
    renderer = ModernGLStoryRenderer()
    audio = PygameAudioAdapter()
    local_archive = LocalJsonArchiveAdapter()
    url = api_url(os.environ, frozen=getattr(sys, "frozen", False))
    archive = (
        BackgroundArchive(HttpApiArchiveAdapter(url, fallback=local_archive))
        if url
        else local_archive
    )
    name_entry = NameEntry()
    clock = PausableClock(SystemClock())
    rng = random.Random()
    session = GameSession(clock=clock, started=False, audio=audio, archive=archive, rng=rng)
    fps_clock = pygame.time.Clock()
    running = True

    try:
        while running:
            dyaw = 0.0
            dpitch = 0.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                    renderer.toggle_fullscreen()
                elif not session.started and event.type in (pygame.KEYDOWN, pygame.TEXTINPUT):
                    title_action = name_entry.handle(event)
                    session.player_alias = name_entry.name
                    if title_action == TitleAction.QUIT:
                        running = False
                    elif title_action == TitleAction.START:
                        session.player_alias = name_entry.alias
                        session.start()
                elif (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                    and not clock.paused
                    and session.dismiss_clue_card()
                ):
                    continue
                elif event.type == pygame.KEYDOWN:
                    action = route_key(
                        event.key,
                        started=session.started,
                        playing=session.started and not session.is_over,
                        paused=clock.paused,
                    )
                    if action == KeyAction.QUIT:
                        running = False
                    elif action == KeyAction.PAUSE:
                        clock.pause()
                        audio.set_paused(True)
                    elif action == KeyAction.RESUME:
                        clock.resume()
                        audio.set_paused(False)
                    elif action == KeyAction.RESTART:
                        clock.resume()
                        audio.set_paused(False)
                        session = GameSession(
                            clock=clock, started=False, audio=audio, archive=archive, rng=rng
                        )
                        session.player_alias = name_entry.alias
                        session.start()
                    elif renderer.toggle_effect(pygame.key.name(event.key).upper()) or clock.paused:
                        continue
                    elif event.key == pygame.K_f:
                        session.toggle_fear_vision()
                    elif event.key == pygame.K_F3:
                        renderer.toggle_debug()
                    elif event.key == pygame.K_e:
                        session.interact()
                    elif (option := answer_for_key(event.key)) is not None:
                        session.choose_dialogue_option(option)
                elif should_pause_on_focus_loss(
                    event.type,
                    playing=session.started and not session.is_over,
                    paused=clock.paused,
                ):
                    clock.pause()
                    audio.set_paused(True)
                elif clock.paused:
                    continue
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                    session.toggle_fear_vision()
                elif event.type == pygame.MOUSEMOTION and session.started:
                    mx, my = event.rel
                    dyaw -= mx * 0.15
                    dpitch -= my * 0.15

            keys = pygame.key.get_pressed()
            forward = float(keys[pygame.K_w]) - float(keys[pygame.K_s])
            strafe = float(keys[pygame.K_d]) - float(keys[pygame.K_a])
            sprint = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])

            if not clock.paused:
                session.step(
                    forward=forward, strafe=strafe, dyaw=dyaw, dpitch=dpitch, sprint=sprint
                )
            render_frame(renderer, session, paused=clock.paused)
            fps_clock.tick(60)
    finally:
        renderer.close()


if __name__ == "__main__":
    run_game()
