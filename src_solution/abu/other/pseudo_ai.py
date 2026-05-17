"""Недоверенные эвристики, результаты которых ограничивает ДВБ."""

from __future__ import annotations


def anomaly_vibration(samples: list[float]) -> float:
    """Оценить аномальность вибрации без права принимать критичное решение."""
    if not samples:
        return 1.0
    if len(samples) == 1:
        return 0.0
    window = samples[-5:]
    mean = sum(window) / len(window)
    last = window[-1]
    spread = max(abs(x - mean) for x in window) or 1e-9
    raw = abs(last - mean) / spread
    return max(0.0, min(1.0, raw))


def regime_suggest(depth_m: float, torque_nm: float) -> tuple[float, float]:
    """Предложить режим бурения; ДВБ обязана ограничить результат."""
    rpm = 120.0 + min(float(depth_m) * 2.0, 80.0)
    if torque_nm > 5000:
        rpm *= 0.85
    feed = 0.2 + min(float(depth_m) * 0.01, 0.15)
    return round(rpm, 1), round(feed, 3)
