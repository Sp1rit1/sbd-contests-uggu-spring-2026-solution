"""Некритичное сглаживание без включения numpy в рантайм ДВБ."""

from __future__ import annotations


def smooth_vibration_window(samples: list[float], window: int = 5) -> float:
    """Сгладить ряд вибраций скользящим средним."""
    if not samples:
        return 0.0
    tail = samples[-max(1, int(window)):]
    return float(sum(tail) / len(tail))
