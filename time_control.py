"""Simulation-time acceleration shared by the UI and unit tests."""
from __future__ import annotations

TIME_SCALES = (1, 5, 20, 60, 120, 240, 360, 720, 1440)
MAX_SIMULATION_SECONDS_PER_FRAME = 64.0


def next_time_scale(current: int) -> int:
    """Return the next supported multiplier, wrapping back to real time."""
    try:
        index = TIME_SCALES.index(int(current))
    except ValueError:
        return TIME_SCALES[0]
    return TIME_SCALES[(index + 1) % len(TIME_SCALES)]


def simulation_budget(backlog_seconds: float) -> float:
    """Limit catch-up work per rendered frame without discarding elapsed game time."""
    if backlog_seconds <= 0:
        return 0.0
    return min(float(backlog_seconds), MAX_SIMULATION_SECONDS_PER_FRAME)
