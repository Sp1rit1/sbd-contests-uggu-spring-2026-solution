"""Unit-тесты доверенных проверок безопасности."""

from __future__ import annotations

from src_solution.abu.tcb.safety import (
    authorize_mission_start,
    authorize_tick,
    clamp_rpm,
    classify_sensor_risk,
    enforce_depth_cap,
    enforce_rpm_cap,
    should_emergency_stop,
)


def test_caps_and_clamp() -> None:
    """ДВБ ограничивает глубину и обороты."""
    assert enforce_depth_cap(10.0, 20.0) is True
    assert enforce_depth_cap(21.0, 20.0) is False
    assert enforce_rpm_cap(100.0, 200.0) is True
    assert enforce_rpm_cap(250.0, 200.0) is False
    assert clamp_rpm(500.0, 180.0) == 180.0


def test_risk_and_emergency_decision() -> None:
    """Высокий риск и вибрация приводят к остановке."""
    risk = classify_sensor_risk(0.9, 200.0, 100.0)
    assert risk == "high"
    assert should_emergency_stop(risk, 0.1) is True
    assert should_emergency_stop("low", 0.95) is True


def test_authorize_mission_start_and_tick() -> None:
    """Доверенный response запрещает опасный request."""
    assert authorize_mission_start(10.0).allowed is True
    assert authorize_mission_start(250.0).allowed is False
    ok = authorize_tick(
        next_depth_m=1.0,
        target_depth_m=2.0,
        rpm=120.0,
        max_rpm=200.0,
        risk="low",
        vibration_score=0.1,
    )
    denied = authorize_tick(
        next_depth_m=1.0,
        target_depth_m=2.0,
        rpm=220.0,
        max_rpm=200.0,
        risk="low",
        vibration_score=0.1,
    )
    assert ok.allowed is True
    assert denied.allowed is False
    assert denied.status == "stopped_rpm"
