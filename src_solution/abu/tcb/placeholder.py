"""Минимальный health-check ДВБ для интеграционных тестов."""

from __future__ import annotations


def tcb_health() -> str:
    """Возвращает состояние доверенной части."""
    return "ok"
