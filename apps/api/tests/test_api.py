"""API integration tests using FastAPI TestClient."""

from pathlib import Path

from fastapi.testclient import TestClient

from apps.api.main import create_app


def test_api_health_and_match_lifecycle(tmp_path: Path) -> None:
    app = create_app(db_path=tmp_path / "test_chenghu.db")
    client = TestClient(app)

    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/api/stats").json()["total_matches"] == 0

    r1 = client.post(
        "/api/matches",
        json={
            "player_alias": "Martin",
            "outcome": "victory_full",
            "belief_voices": 1,
            "debunked_count": 3,
            "elapsed_sec": 195.2,
        },
    )
    assert r1.status_code == 201
    assert r1.json()["id"] == 1

    r2 = client.post(
        "/api/matches",
        json={
            "player_alias": "Invitado",
            "outcome": "defeat_caught",
            "belief_voices": 3,
            "debunked_count": 0,
            "elapsed_sec": 88.0,
        },
    )
    assert r2.status_code == 201

    stats = client.get("/api/stats").json()
    assert stats["total_matches"] == 2
    assert stats["victory_full_count"] == 1
    assert stats["tiger_born_count"] == 1
    assert stats["fastest_full_victory_sec"] == 195.2

    recent = client.get("/api/matches").json()
    assert len(recent) == 2
    assert recent[0]["player_alias"] == "Invitado"
