"""Prosty model dwóch zbiorników trymowych.

Wartości są parametrami symulacji, nie potwierdzonymi pojemnościami ORP Orzeł.
Napełnienie jest procentowe; średnia steruje zanurzeniem, różnica — trymem.
"""
from __future__ import annotations

import math

TANK_MIN = 0.0
TANK_MAX = 100.0
MAX_TRIM_DEGREES = 8.0
METERS_PER_PERCENT = 2.0


def _clamp(value: float, low: float = TANK_MIN, high: float = TANK_MAX) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Wartość zbiornika musi być skończona")
    return max(low, min(high, number))


def normalize_tanks(data) -> None:
    data.ballast_forward = _clamp(data.ballast_forward)
    data.ballast_aft = _clamp(data.ballast_aft)


def adjust_tank(data, tank: str, delta_percent: float) -> float:
    if tank not in {"forward", "aft"}:
        raise ValueError(f"Nieznany zbiornik balastowy: {tank}")
    delta = float(delta_percent)
    if not math.isfinite(delta):
        raise ValueError("Zmiana poziomu zbiornika musi być skończona")
    attribute = "ballast_forward" if tank == "forward" else "ballast_aft"
    value = _clamp(getattr(data, attribute) + delta)
    setattr(data, attribute, value)
    return value


def mean_ballast(data) -> float:
    return (_clamp(data.ballast_forward) + _clamp(data.ballast_aft)) / 2.0


def trim_degrees(data) -> float:
    difference = _clamp(data.ballast_aft) - _clamp(data.ballast_forward)
    return max(-MAX_TRIM_DEGREES, min(MAX_TRIM_DEGREES,
                                      difference * MAX_TRIM_DEGREES / 100.0))


def target_depth(data) -> float:
    return mean_ballast(data) * METERS_PER_PERCENT


def end_depths(data) -> tuple[float, float]:
    """Głębokość dziobu i rufy w uproszczonym modelu sztywnego kadłuba."""
    trim_offset = trim_degrees(data) * 0.5
    center = max(0.0, float(data.depth))
    bow = max(0.0, center - trim_offset)
    stern = max(0.0, center + trim_offset)
    return bow, stern
