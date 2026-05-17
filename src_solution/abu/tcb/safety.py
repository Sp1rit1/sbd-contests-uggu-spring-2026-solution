"""Критичные проверки безопасности АБУ."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

RiskLevel = Literal["low", "medium", "high"]


@dataclass(frozen=True)
class SafetyDecision:
    """Результат проверки следующего шага миссии."""

    allowed: bool
    status: str
    reason: str


def clamp_rpm(requested_rpm: float, max_rpm: float) -> float:
    """Ограничить обороты доверенным верхним пределом."""
    if max_rpm <= 0:
        return 0.0
    return max(0.0, min(float(requested_rpm), float(max_rpm)))


def enforce_depth_cap(depth_m: float, max_depth_m: float) -> bool:
    """Проверить, что глубина не превышает доверенный предел."""
    return float(depth_m) <= float(max_depth_m)


def enforce_rpm_cap(rpm: float, max_rpm: float) -> bool:
    """Проверить, что обороты не превышают доверенный предел."""
    return float(rpm) <= float(max_rpm)


def classify_sensor_risk(
    vibration_score: float,
    pressure: float,
    depth_m: float,
) -> RiskLevel:
    """Доверенная классификация риска по ограниченному контракту данных."""
    score = 0
    if float(vibration_score) > 0.75:
        score += 2
    if float(pressure) > 180.0:
        score += 2
    if float(depth_m) > 95.0:
        score += 1
    if score >= 3:
        return "high"
    if score >= 1:
        return "medium"
    return "low"


def should_emergency_stop(
    risk: RiskLevel,
    vibration_score: float,
    vib_threshold: float = 0.9,
) -> bool:
    """Решить, нужен ли аварийный стоп."""
    return risk == "high" or float(vibration_score) >= float(vib_threshold)


def authorize_mission_start(
    target_depth_m: float,
    max_depth_m: float = 200.0,
) -> SafetyDecision:
    """Проверить критичные параметры новой миссии."""
    if target_depth_m <= 0:
        return SafetyDecision(
            False,
            "rejected",
            "target_depth_m must be positive",
        )
    if target_depth_m > max_depth_m:
        return SafetyDecision(
            False,
            "rejected_depth",
            "target depth exceeds cap",
        )
    return SafetyDecision(True, "accepted", "ok")


def authorize_tick(
    *,
    next_depth_m: float,
    target_depth_m: float,
    rpm: float,
    max_rpm: float,
    risk: RiskLevel,
    vibration_score: float,
) -> SafetyDecision:
    """Проверить доверенный request на следующий шаг и вернуть response."""
    if not enforce_depth_cap(next_depth_m, target_depth_m + 1e-6):
        return SafetyDecision(False, "stopped_depth", "depth cap exceeded")
    if not enforce_rpm_cap(rpm, max_rpm):
        return SafetyDecision(False, "stopped_rpm", "rpm cap exceeded")
    if should_emergency_stop(risk, vibration_score):
        return SafetyDecision(False, "emergency", "emergency stop")
    return SafetyDecision(True, "running", "ok")
