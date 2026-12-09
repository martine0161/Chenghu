"""Contract parity tests between LocalJsonArchiveAdapter and HttpApiArchiveAdapter."""

from pathlib import Path

import httpx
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
