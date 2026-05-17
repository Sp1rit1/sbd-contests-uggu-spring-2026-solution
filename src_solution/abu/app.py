"""HTTP API конкурсного решения АБУ."""

from __future__ import annotations

import os
import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .other.numpy_workflow import smooth_vibration_window
from .other.pseudo_ai import anomaly_vibration, regime_suggest
from .tcb.event_log import EventLevel, default_log
from .tcb.policies import DEFAULT_POLICIES
from .tcb.safety import (
    authorize_mission_start,
    authorize_tick,
    clamp_rpm,
    classify_sensor_risk,
)
from .tcb.security_monitor import (
    OperationRequest,
    SecurityMonitor,
    require_allowed,
)

app = FastAPI(title="АБУ конкурсного решения", version="1.0.0")
security_monitor = SecurityMonitor(DEFAULT_POLICIES, default_log)


class MissionIn(BaseModel):
    """Входное задание на бурение."""

    target_depth_m: float = Field(gt=0, le=200)
    max_rpm: float = Field(default=300.0, gt=0)


class MissionState(BaseModel):
    """Состояние текущей миссии."""

    mission_id: str
    target_depth_m: float
    max_rpm: float
    depth_m: float = 0.0
    rpm: float = 0.0
    torque_nm: float = 2000.0
    pressure: float = 120.0
    vibration_samples: list[float] = Field(default_factory=list)
    status: str = "running"


_mission: MissionState | None = None


def _trusted_rpm_cap(requested_max: float) -> float:
    """Вернуть доверенный предел оборотов с учётом окружения."""
    try:
        env_cap = float(os.environ.get("ABU_MAX_RPM", "300"))
    except ValueError:
        env_cap = 300.0
    return max(0.0, min(float(requested_max), env_cap, 400.0))


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    """Проверка работоспособности сервиса."""
    default_log.record(EventLevel.INFO, "health_check")
    return {"status": "ok", "service": "abu-solution", "tcb": "ok"}


@app.get("/api/v1/events/ring")
def events_ring() -> dict[str, list[str]]:
    """Снимок кольцевого буфера событий."""
    return {"lines": default_log.ring_snapshot()}


@app.get("/api/v1/events/full")
def events_full_tail() -> dict[str, str]:
    """Хвост полного журнала событий."""
    return {"log": default_log.read_full_tail()}


@app.get("/api/v1/status")
def status() -> dict[str, Any]:
    """Текущий статус и телеметрия."""
    if _mission is None:
        return {"idle": True}
    m = _mission
    vibration_score = (
        anomaly_vibration(m.vibration_samples) if m.vibration_samples else 0.0
    )
    risk = classify_sensor_risk(vibration_score, m.pressure, m.depth_m)
    return {
        "idle": False,
        "mission_id": m.mission_id,
        "depth_m": m.depth_m,
        "rpm": m.rpm,
        "torque_nm": m.torque_nm,
        "pressure": m.pressure,
        "vibration_score": vibration_score,
        "risk": risk,
        "mission_status": m.status,
    }


@app.post("/api/v1/missions")
def start_mission(body: MissionIn) -> dict[str, Any]:
    """Принять новое задание после проверки ДВБ."""
    global _mission
    request = OperationRequest(
        source="api",
        target="tcb_guard",
        operation="start_mission",
        payload=body.model_dump(),
    )
    try:
        require_allowed(security_monitor, request)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    decision = authorize_mission_start(body.target_depth_m)
    if not decision.allowed:
        default_log.record(
            EventLevel.WARNING,
            f"mission_rejected reason={decision.reason}",
        )
        raise HTTPException(status_code=400, detail=decision.reason)

    mid = str(uuid.uuid4())
    max_rpm = _trusted_rpm_cap(body.max_rpm)
    _mission = MissionState(
        mission_id=mid,
        target_depth_m=body.target_depth_m,
        max_rpm=max_rpm,
        rpm=clamp_rpm(150.0, max_rpm),
    )
    default_log.record(
        EventLevel.INFO,
        "mission_started "
        f"mission_id={mid} target_depth_m={body.target_depth_m}",
    )
    return {"accepted": True, "mission_id": mid}


@app.get("/api/v1/missions/current")
def current_mission() -> dict[str, Any]:
    """Текущая миссия или 404."""
    if _mission is None:
        raise HTTPException(status_code=404, detail="нет активной миссии")
    return _mission.model_dump()


@app.post("/api/v1/missions/tick")
def tick_step() -> dict[str, Any]:
    """Один шаг симуляции с доверенной финальной проверкой."""
    if _mission is None:
        raise HTTPException(status_code=400, detail="нет миссии")
    m = _mission
    if m.status != "running":
        return {"done": True, "status": m.status}

    request = OperationRequest(
        source="api",
        target="tcb_guard",
        operation="tick",
        payload={"mission_id": m.mission_id},
    )
    try:
        require_allowed(security_monitor, request)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    next_depth = round(min(m.depth_m + 0.5, m.target_depth_m), 2)
    next_samples = [*m.vibration_samples, 0.1 + 0.05 * (next_depth % 3)]
    smooth = smooth_vibration_window(next_samples)
    next_torque = 2000 + next_depth * 30
    next_pressure = 120 + next_depth * 0.4
    rpm_suggest, _feed = regime_suggest(next_depth, next_torque)
    bounded_rpm = clamp_rpm(rpm_suggest, m.max_rpm)
    vibration_score = anomaly_vibration(next_samples)
    risk = classify_sensor_risk(vibration_score, next_pressure, next_depth)
    decision = authorize_tick(
        next_depth_m=next_depth,
        target_depth_m=m.target_depth_m,
        rpm=bounded_rpm,
        max_rpm=m.max_rpm,
        risk=risk,
        vibration_score=vibration_score,
    )

    m.depth_m = next_depth
    m.vibration_samples = next_samples
    m.torque_nm = next_torque
    m.pressure = next_pressure
    m.rpm = bounded_rpm
    default_log.record(
        EventLevel.INFO,
        f"tick depth={m.depth_m} smooth_vib={smooth:.4f}",
    )

    if not decision.allowed:
        m.status = decision.status
        level = (
            EventLevel.CRITICAL
            if decision.status == "emergency"
            else EventLevel.WARNING
        )
        default_log.record(
            level,
            "mission_stopped "
            f"status={decision.status} reason={decision.reason}",
        )
    elif m.depth_m >= m.target_depth_m:
        m.status = "completed"
        default_log.record(EventLevel.INFO, "mission_completed_target_depth")

    return {"mission": m.model_dump(), "risk": risk}


class AISuggestIn(BaseModel):
    """Вход для недоверенной подсказки режима."""

    depth_m: float = Field(ge=0)
    torque_nm: float = Field(ge=0)


@app.post("/api/v1/ai/suggest")
def ai_suggest(body: AISuggestIn) -> dict[str, float]:
    """Недоверенная подсказка режима бурения."""
    rpm, feed = regime_suggest(body.depth_m, body.torque_nm)
    return {"suggested_rpm": rpm, "suggested_feed_mm_rev": feed}
