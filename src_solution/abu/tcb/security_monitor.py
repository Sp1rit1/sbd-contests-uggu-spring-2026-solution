"""Монитор безопасности с default deny для междоменных request/response."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .event_log import EventLevel, EventLog, default_log


@dataclass(frozen=True)
class OperationRequest:
    """Запрос между доменами безопасности."""

    source: str
    target: str
    operation: str
    payload: dict[str, Any]


@dataclass(frozen=True)
class OperationResponse:
    """Ответ монитора безопасности на запрос."""

    allowed: bool
    reason: str = "ok"


class SecurityMonitor:
    """Проверяет маршруты и базовую форму payload перед доверенной логикой."""

    def __init__(
        self,
        allows: list[dict[str, str]],
        event_log: EventLog | None = None,
    ) -> None:
        self._allows = {
            (item["from"], item["to"], item["operation"])
            for item in allows
            if {"from", "to", "operation"}.issubset(item)
        }
        self._event_log = event_log or default_log

    def authorize(self, request: OperationRequest) -> OperationResponse:
        """Разрешить или запретить request по явной политике."""
        key = (request.source, request.target, request.operation)
        if key not in self._allows:
            msg = (
                "policy_denied "
                f"from={request.source} to={request.target} "
                f"op={request.operation}"
            )
            self._event_log.record(EventLevel.WARNING, msg)
            return OperationResponse(False, "policy denied")
        if not isinstance(request.payload, dict):
            self._event_log.record(
                EventLevel.WARNING,
                "policy_denied bad_payload",
            )
            return OperationResponse(False, "payload must be object")
        self._event_log.record(
            EventLevel.INFO,
            "policy_allowed "
            f"from={request.source} to={request.target} "
            f"op={request.operation}",
        )
        return OperationResponse(True)


def require_allowed(
    monitor: SecurityMonitor,
    request: OperationRequest,
) -> None:
    """Выбросить PermissionError, если request запрещён монитором."""
    response = monitor.authorize(request)
    if not response.allowed:
        raise PermissionError(response.reason)
