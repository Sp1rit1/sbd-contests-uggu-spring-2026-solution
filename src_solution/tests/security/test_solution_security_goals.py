"""Security-тесты решения по SG АБУ."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src_solution.abu.app import app, status as status_endpoint
from src_solution.abu.tcb.event_log import EventLog
from src_solution.abu.tcb.policies import DEFAULT_POLICIES
from src_solution.abu.tcb.security_monitor import (
    OperationRequest,
    SecurityMonitor,
)


def _reset_mission() -> None:
    status_endpoint.__globals__["_mission"] = None


@pytest.mark.security
def test_sg_authorized_critical_commands_default_deny(tmp_path) -> None:
    """Неизвестные critical commands запрещены."""
    monitor = SecurityMonitor(DEFAULT_POLICIES, EventLog(tmp_path))
    response = monitor.authorize(
        OperationRequest(
            "other_ai",
            "tcb_guard",
            "override_rpm",
            {"rpm": 1000},
        )
    )
    assert response.allowed is False


@pytest.mark.security
def test_sg_controlled_operations_caps_rpm() -> None:
    """Подсказка не может превысить доверенный max_rpm."""
    _reset_mission()
    client = TestClient(app)
    client.post(
        "/api/v1/missions",
        json={"target_depth_m": 2.0, "max_rpm": 90.0},
    )
    tick = client.post("/api/v1/missions/tick")
    assert tick.status_code == 200
    assert tick.json()["mission"]["rpm"] <= 90.0


@pytest.mark.security
def test_sg_security_events_store() -> None:
    """SG_ADS_Security_events_store: события доступны через API журнала."""
    client = TestClient(app)
    client.get("/api/v1/health")
    events = client.get("/api/v1/events/ring")
    assert events.status_code == 200
    assert any("health_check" in line for line in events.json()["lines"])


@pytest.mark.security
def test_sg_rejects_tick_and_current_without_mission() -> None:
    """Критичные операции без активной миссии отклоняются."""
    _reset_mission()
    client = TestClient(app)
    assert client.get("/api/v1/status").json()["idle"] is True
    assert client.get("/api/v1/missions/current").status_code == 404
    assert client.post("/api/v1/missions/tick").status_code == 400


@pytest.mark.security
def test_sg_completed_mission_stays_stopped() -> None:
    """Завершённая миссия не продолжает выполнять tick как running."""
    _reset_mission()
    client = TestClient(app)
    start = client.post(
        "/api/v1/missions",
        json={"target_depth_m": 0.5, "max_rpm": 120.0},
    )
    assert start.status_code == 200
    first = client.post("/api/v1/missions/tick")
    assert first.json()["mission"]["status"] == "completed"
    second = client.post("/api/v1/missions/tick")
    assert second.json() == {"done": True, "status": "completed"}


@pytest.mark.security
def test_sg_invalid_env_cap_falls_back_to_trusted_default(monkeypatch) -> None:
    """Некорректный env-предел не ломает доверенный rpm cap."""
    _reset_mission()
    monkeypatch.setenv("ABU_MAX_RPM", "bad-value")
    client = TestClient(app)
    response = client.post(
        "/api/v1/missions",
        json={"target_depth_m": 1.0, "max_rpm": 500.0},
    )
    assert response.status_code == 200
    current = client.get("/api/v1/missions/current").json()
    assert current["max_rpm"] == 300.0


@pytest.mark.security
def test_sg_ai_suggestion_remains_untrusted_and_read_only() -> None:
    """OTHER-подсказка доступна отдельно от состояния миссии."""
    _reset_mission()
    client = TestClient(app)
    suggestion = client.post(
        "/api/v1/ai/suggest",
        json={"depth_m": 10.0, "torque_nm": 2500.0},
    )
    assert suggestion.status_code == 200
    assert suggestion.json()["suggested_rpm"] > 0
    assert client.get("/api/v1/status").json()["idle"] is True
    assert client.get("/api/v1/events/full").status_code == 200
