"""Uproszczony, czasowy model dwóch zbiorników balastowych.

Procenty i szybkość napełniania są parametrami symulacji, nie potwierdzonymi
pojemnościami ani charakterystyką historyczną ORP "Orzeł".
"""
from __future__ import annotations

import math

TANK_MIN = 0.0
TANK_MAX = 100.0
MAX_TRIM_DEGREES = 8.0
METERS_PER_PERCENT = 2.0
BALLAST_RATE_PERCENT_PER_SECOND = 0.5
QUICK_DIVE_RATE_MULTIPLIER = 4.0
EMERGENCY_BLOW_RATE_PERCENT_PER_SECOND = 4.0
AIR_PERCENT_PER_TANK_PERCENT = 0.25


def _clamp(value: float, low: float = TANK_MIN, high: float = TANK_MAX) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Wartość zbiornika musi być skończona")
    return max(low, min(high, number))


def reset_tanks(data) -> None:
    """Ustawia oba zbiorniki jako puste; używane przy rozpoczęciu nowego patrolu."""
    data.ballast_forward = 0.0
    data.ballast_aft = 0.0
    data.ballast_forward_target = 0.0
    data.ballast_aft_target = 0.0
    data.ballast_fast_dive = False
    data.ballast_emergency_blow = False
    data.compressed_air_percent = 100.0


def normalize_tanks(data) -> None:
    for attribute in (
        "ballast_forward", "ballast_aft",
        "ballast_forward_target", "ballast_aft_target",
    ):
        setattr(data, attribute, _clamp(getattr(data, attribute)))


def adjust_tank(data, tank: str, delta_percent: float) -> float:
    """Bezpośrednia zmiana aktualnego napełnienia — przydatna w testach i migracji."""
    if tank not in {"forward", "aft"}:
        raise ValueError(f"Nieznany zbiornik balastowy: {tank}")
    delta = float(delta_percent)
    if not math.isfinite(delta):
        raise ValueError("Zmiana poziomu zbiornika musi być skończona")
    attribute = "ballast_forward" if tank == "forward" else "ballast_aft"
    value = _clamp(getattr(data, attribute) + delta)
    setattr(data, attribute, value)
    return value


def adjust_tank_target(data, tank: str, delta_percent: float) -> float:
    """Zmienia nastawę zbiornika; rzeczywisty poziom zmienia się w czasie."""
    if tank not in {"forward", "aft"}:
        raise ValueError(f"Nieznany zbiornik balastowy: {tank}")
    delta = float(delta_percent)
    if not math.isfinite(delta):
        raise ValueError("Zmiana nastawy zbiornika musi być skończona")
    attribute = "ballast_forward_target" if tank == "forward" else "ballast_aft_target"
    value = _clamp(getattr(data, attribute) + delta)
    setattr(data, attribute, value)
    return value


def advance_tanks(data, delta_time: float) -> None:
    """Przesuwa zbiorniki do nastaw; szybkie operacje zużywają osobny zasób."""
    delta = float(delta_time)
    if not math.isfinite(delta) or delta < 0:
        raise ValueError("Czas balastowania musi być skończony i nieujemny")
    if delta == 0:
        return

    if bool(getattr(data, "ballast_emergency_blow", False)):
        # Przedmuch zużywa sprężone powietrze proporcjonalnie do usuniętej wody.
        max_change = EMERGENCY_BLOW_RATE_PERCENT_PER_SECOND * delta
        air = _clamp(getattr(data, "compressed_air_percent", 0.0))
        requested = sum(min(max_change, _clamp(getattr(data, f"ballast_{side}")))
                        for side in ("forward", "aft"))
        air_needed = requested * AIR_PERCENT_PER_TANK_PERCENT
        scale = min(1.0, air / air_needed) if air_needed > 0 else 1.0
        drained = 0.0
        for side in ("forward", "aft"):
            actual_name = f"ballast_{side}"
            actual = _clamp(getattr(data, actual_name))
            amount = min(max_change, actual) * scale
            setattr(data, actual_name, _clamp(actual - amount))
            drained += amount
            setattr(data, f"ballast_{side}_target", 0.0)
        data.compressed_air_percent = _clamp(
            air - drained * AIR_PERCENT_PER_TANK_PERCENT
        )
        if data.ballast_forward <= 1e-9 and data.ballast_aft <= 1e-9:
            data.ballast_emergency_blow = False
        elif data.compressed_air_percent <= 1e-9:
            # Bez powietrza nie wolno dalej opróżniać zbiorników w tle zwykłym tempem.
            data.ballast_forward_target = data.ballast_forward
            data.ballast_aft_target = data.ballast_aft
            data.ballast_emergency_blow = False
        return

    multiplier = QUICK_DIVE_RATE_MULTIPLIER if bool(
        getattr(data, "ballast_fast_dive", False)
    ) else 1.0
    max_change = BALLAST_RATE_PERCENT_PER_SECOND * multiplier * delta
    for side in ("forward", "aft"):
        actual_name = f"ballast_{side}"
        target_name = f"ballast_{side}_target"
        actual = _clamp(getattr(data, actual_name))
        target = _clamp(getattr(data, target_name))
        difference = target - actual
        change = max(-max_change, min(max_change, difference))
        setattr(data, actual_name, _clamp(actual + change))
    if (bool(getattr(data, "ballast_fast_dive", False))
            and data.ballast_forward >= data.ballast_forward_target - 1e-9
            and data.ballast_aft >= data.ballast_aft_target - 1e-9):
        data.ballast_fast_dive = False


def mean_ballast(data) -> float:
    return (_clamp(data.ballast_forward) + _clamp(data.ballast_aft)) / 2.0


def mean_target_ballast(data) -> float:
    return (_clamp(data.ballast_forward_target) + _clamp(data.ballast_aft_target)) / 2.0


def _trim_from_levels(forward: float, aft: float) -> float:
    difference = _clamp(aft) - _clamp(forward)
    return max(-MAX_TRIM_DEGREES, min(MAX_TRIM_DEGREES,
                                      difference * MAX_TRIM_DEGREES / 100.0))


def trim_degrees(data) -> float:
    """Aktualny kąt umowny; dodatni oznacza cięższą rufę."""
    return _trim_from_levels(data.ballast_forward, data.ballast_aft)


def target_trim_degrees(data) -> float:
    return _trim_from_levels(data.ballast_forward_target, data.ballast_aft_target)


def target_depth(data) -> float:
    return mean_ballast(data) * METERS_PER_PERCENT


def end_depths(data) -> tuple[float, float]:
    """Głębokość dziobu i rufy w uproszczonym modelu sztywnego kadłuba."""
    trim_offset = trim_degrees(data) * 0.5
    center = max(0.0, float(data.depth))
    bow = max(0.0, center - trim_offset)
    stern = max(0.0, center + trim_offset)
    return bow, stern
