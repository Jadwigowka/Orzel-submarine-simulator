"""Niezależna od grafiki symulacja ruchu członków załogi."""
import math


def advance_crew_walkers(walkers, delta_time, left=-9.0, right=9.0, blocked_x=None):
    """Przesuwa marynarzy po głównym korytarzu i odbija ich od końców przedziałów.

    blocked_x to pozycja gracza: marynarz zatrzymuje się przed nim i zawraca.
    """
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("Czas ruchu załogi musi być skończony i nieujemny.")
    for walker in walkers:
        x = float(walker.get("x", left))
        direction = 1 if walker.get("direction", 1) >= 0 else -1
        speed = max(0.0, float(walker.get("speed", 0.5)))
        if blocked_x is not None and 0.0 < (blocked_x - x) * direction < 0.8:
            direction = -direction
        x += direction * speed * delta_time
        if x >= right:
            x, direction = right, -1
        elif x <= left:
            x, direction = left, 1
        walker["x"] = x
        walker["direction"] = direction
        walker["walk_phase"] = (
            float(walker.get("walk_phase", 0.0)) + delta_time * speed * 7.0
        ) % (2 * math.pi)
