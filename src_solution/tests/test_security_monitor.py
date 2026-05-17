"""Тесты монитора безопасности и журнала."""

from __future__ import annotations

from src_solution.abu.tcb.event_log import EventLevel, EventLog
from src_solution.abu.tcb.policies import DEFAULT_POLICIES
from src_solution.abu.tcb.security_monitor import (
    OperationRequest,
    SecurityMonitor,
)


def test_monitor_allows_declared_policy(tmp_path) -> None:
    """Разрешённый request получает allowed response и пишется в event_log."""
    event_log = EventLog(tmp_path)
    monitor = SecurityMonitor(DEFAULT_POLICIES, event_log)
    response = monitor.authorize(
        OperationRequest(
            "api",
            "tcb_guard",
            "start_mission",
            {"target_depth_m": 3.0},
        )
    )
    assert response.allowed is True
    assert "policy_allowed" in event_log.read_full_tail()


def test_monitor_blocks_unknown_route(tmp_path) -> None:
    """Default deny блокирует неописанный маршрут."""
    event_log = EventLog(tmp_path)
    monitor = SecurityMonitor(DEFAULT_POLICIES, event_log)
    response = monitor.authorize(
        OperationRequest("other_ai", "audit_log", "write", {})
    )
    assert response.allowed is False
    assert "policy_denied" in event_log.read_full_tail()


def test_event_log_ring_and_full_tail(tmp_path) -> None:
    """Журнал хранит кольцо и полный хвост событий."""
    log = EventLog(tmp_path, ring_size=3)
    for idx in range(5):
        log.record(EventLevel.INFO, f"evt-{idx}")
    assert len(log.ring_snapshot()) == 3
    assert "evt-4" in log.read_full_tail()
