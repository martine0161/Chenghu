"""The player types a name and the result reaches the online board with it."""

import threading

import pygame
from modules.archive.public import BackgroundArchive
from name_entry import ANONYMOUS, MAX_NAME, NameEntry, TitleAction, api_url
from session import GameSession
from shared.clock import FakeClock

from packages.contracts import EndingType, MatchResultCreate


def _key(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key)


def _text(text):
    return pygame.event.Event(pygame.TEXTINPUT, text=text)


def test_typing_builds_the_name_and_enter_starts():
    entry = NameEntry()
    for char in "Ana Q r":
        assert entry.handle(_text(char)) is None
    entry.handle(_key(pygame.K_BACKSPACE))
    assert entry.name == "Ana Q "
    assert entry.handle(_key(pygame.K_RETURN)) == TitleAction.START
    assert entry.alias == "Ana Q"


def test_space_still_starts_when_nothing_was_typed():
    entry = NameEntry()
    entry.handle(_text(" "))
    assert entry.name == ""
    assert entry.handle(_key(pygame.K_SPACE)) == TitleAction.START
    assert entry.alias == ANONYMOUS


def test_space_is_part_of_a_name_being_typed():
    entry = NameEntry()
    entry.handle(_text("Ana"))
    assert entry.handle(_key(pygame.K_SPACE)) is None


def test_name_is_capped_and_escape_quits():
    entry = NameEntry()
    entry.handle(_text("x" * 80))
    assert len(entry.name) == MAX_NAME
    assert entry.handle(_key(pygame.K_ESCAPE)) == TitleAction.QUIT


class _Spy:
    def __init__(self):
        self.saved = []

    def record(self, payload):
        self.saved.append(payload)


def test_the_result_is_recorded_under_the_typed_name():
    clock, spy = FakeClock(), _Spy()
    session = GameSession(clock=clock, skip_awakening=True, archive=spy)
    session.player_alias = "  Lucía  "
    clock.advance(301)
    session.step()
    assert [p.player_alias for p in spy.saved] == ["Lucía"]


def test_a_blank_name_is_recorded_as_anonymous():
    clock, spy = FakeClock(), _Spy()
    session = GameSession(clock=clock, skip_awakening=True, archive=spy)
    clock.advance(301)
    session.step()
    assert spy.saved[0].player_alias == ANONYMOUS


def test_uploading_does_not_freeze_the_game():
    release, done = threading.Event(), threading.Event()

    class Slow(_Spy):
        def record(self, payload):
            release.wait(5)
            super().record(payload)
            done.set()

    slow = Slow()
    payload = MatchResultCreate(
        outcome=EndingType.VICTORY_FULL, belief_voices=1, debunked_count=3, elapsed_sec=100.0
    )
    BackgroundArchive(slow).record(payload)
    assert slow.saved == []  # returned before the slow upload finished
    release.set()
    assert done.wait(5)
    assert slow.saved == [payload]


def test_only_the_downloaded_game_uploads_by_default():
    assert api_url({}, frozen=True) == "https://chenghu.m6dreamer.com"
    assert api_url({}, frozen=False) is None
    assert api_url({"CHENGHU_API_URL": "http://localhost:8787"}, frozen=False) == (
        "http://localhost:8787"
    )
    assert api_url({"CHENGHU_API_URL": ""}, frozen=True) is None
