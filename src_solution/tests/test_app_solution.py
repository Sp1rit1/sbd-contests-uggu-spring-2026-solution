"""Интеграционные тесты HTTP API решения."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src_solution.abu.app import app


def test_solution_health_and_mission_flow() -> None:
    """Миссия проходит через API и доверенные ограничения."""
    client = TestClient(app)
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    start = client.post(
        "/api/v1/missions",
        json={"target_depth_m": 1.0, "max_rpm": 180.0},
    )
    assert start.status_code == 200
    mission_id = start.json()["mission_id"]
    for _ in range(4):
        tick = client.post("/api/v1/missions/tick")
        assert tick.status_code == 200
    status = client.get("/api/v1/status").json()
    assert status["mission_id"] == mission_id
    assert status["rpm"] <= 180.0
