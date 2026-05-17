"""Минимальные политики междоменных операций АБУ."""

from __future__ import annotations

DEFAULT_POLICIES: list[dict[str, str]] = [
    {"from": "api", "to": "tcb_guard", "operation": "start_mission"},
    {"from": "api", "to": "tcb_guard", "operation": "tick"},
    {"from": "other_ai", "to": "tcb_guard", "operation": "bounded_suggestion"},
    {"from": "tcb_guard", "to": "audit_log", "operation": "record_event"},
]
