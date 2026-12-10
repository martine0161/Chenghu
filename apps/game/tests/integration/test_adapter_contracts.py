"""Contract parity tests between LocalJsonArchiveAdapter and HttpApiArchiveAdapter."""

from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from modules.archive.public import HttpApiArchiveAdapter, LocalJsonArchiveAdapter

from apps.api.main import create_app
from packages.contracts import EndingType, MatchResultCreate


def test_dual_adapters_have_identical_contract_and_offline_fallback(tmp_path: Path) -> None:
    local = LocalJsonArchiveAdapter(file_path=tmp_path / "local.json")
    api_app = create_app(db_path=tmp_path / "api.db")
    http_adapter = HttpApiArchiveAdapter(
        base_url="http://testserver",
        fallback=LocalJsonArchiveAdapter(file_path=tmp_path / "fallback.json"),
        client=TestClient(api_app),
    )

    sample = MatchResultCreate(
        player_alias="StudentA",
        outcome=EndingType.VICTORY_FULL,
        belief_voices=1,
        debunked_count=3,
        elapsed_sec=205.0,
    )

    for adapter in (local, http_adapter):
        saved = adapter.record(sample)
        assert saved.outcome == EndingType.VICTORY_FULL
        stats = adapter.stats()
        assert stats.total_matches == 1
        assert stats.victory_full_count == 1
        assert stats.fastest_full_victory_sec == 205.0

    broken_client = httpx.Client(
        transport=httpx.MockTransport(
            lambda _req: (_ for _ in ()).throw(httpx.ConnectError("offline"))
        ),
        base_url="http://offline",
    )
    offline_adapter = HttpApiArchiveAdapter(
        base_url="http://offline",
        fallback=LocalJsonArchiveAdapter(file_path=tmp_path / "offline_fb.json"),
        client=broken_client,
    )
    fb_saved = offline_adapter.record(sample)
    assert fb_saved.id == 1
    assert offline_adapter.stats().total_matches == 1


SAMPLE = MatchResultCreate(
    outcome=EndingType.VICTORY_FULL, belief_voices=1, debunked_count=3, elapsed_sec=200.0
)


@pytest.mark.parametrize("content", ["", "{not json", '{"id": 1}', "[{}]"])
def test_local_archive_survives_corrupt_file(tmp_path: Path, content: str) -> None:
    path = tmp_path / "local.json"
    path.write_text(content, encoding="utf-8")
    adapter = LocalJsonArchiveAdapter(file_path=path)

    assert adapter.stats().total_matches == 0
    assert adapter.record(SAMPLE).id == 1
    assert adapter.stats().total_matches == 1
    assert (tmp_path / "local.json.bak").read_text(encoding="utf-8") == content


def test_local_archive_survives_unwritable_path(tmp_path: Path) -> None:
    adapter = LocalJsonArchiveAdapter(file_path=tmp_path)  # a directory, not a file

    assert adapter.record(SAMPLE).id == 1


@pytest.mark.parametrize("body", ["<html>captive portal</html>", '{"unexpected": true}'])
def test_http_archive_falls_back_on_invalid_reply(tmp_path: Path, body: str) -> None:
    client = httpx.Client(
        transport=httpx.MockTransport(lambda _req: httpx.Response(200, text=body)),
        base_url="http://portal",
    )
    fallback = LocalJsonArchiveAdapter(file_path=tmp_path / "fb.json")
    adapter = HttpApiArchiveAdapter("http://portal", fallback=fallback, client=client)

    assert adapter.record(SAMPLE).id == 1
    assert fallback.stats().total_matches == 1


def test_local_archive_keeps_history_it_cannot_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "local.json"
    adapter = LocalJsonArchiveAdapter(file_path=path)
    adapter.record(SAMPLE)
    saved = path.read_text(encoding="utf-8")

    def locked(*_args: object, **_kwargs: object) -> str:
        raise PermissionError("file is locked")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_text", locked)
        adapter.record(SAMPLE)

    assert path.read_text(encoding="utf-8") == saved
