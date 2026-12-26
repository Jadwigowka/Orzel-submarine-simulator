"""Deterministyczna geometria wizualnych uszkodzeń wnętrza okrętu.

Moduł nie importuje Arcade, dzięki czemu obliczenia objętości zalania i śladów
przebicia można testować w zwykłym środowisku Pythona, bez kontekstu OpenGL.
"""
import math


def _percent(value, default):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(number):
        return default
    return max(0.0, min(100.0, number))


def damage_overlay_boxes(x0, x1, floor_y, integrity, flooding):
    """Zwraca (rodzaj, granice AABB, kolor RGB) dla jednego przedziału.

    Woda jest pełną bryłą o wysokości wynikającej z procentu zalania. Powierzchnia
    ma osobną warstwę i krótkie refleksy. Uszkodzone poszycie ma widoczne przebicie
    oraz rozchodzące się pęknięcia po obu burtach.
    """
    try:
        x0, x1, floor_y = float(x0), float(x1), float(floor_y)
    except (TypeError, ValueError, OverflowError):
        return ()
    if not all(math.isfinite(value) for value in (x0, x1, floor_y)) or x1 - x0 <= 0.24:
        return ()

    integrity = _percent(integrity, 100.0)
    water = _percent(flooding, 0.0) / 100.0
    overlays = []

    if water > 0.01:
        water_top = floor_y + 0.02 + water * 0.92
        overlays.append((
            "water_volume",
            (x0 + 0.12, floor_y + 0.015, -1.68,
             x1 - 0.12, water_top, 1.68),
            (0.035, 0.15 + water * 0.05, 0.21 + water * 0.04),
        ))
        overlays.append((
            "water_surface",
            (x0 + 0.14, water_top - 0.010, -1.64,
             x1 - 0.14, water_top + 0.006, 1.64),
            (0.10, 0.30 + water * 0.08, 0.38 + water * 0.08),
        ))
        ripple_length = min(0.55, max(0.16, (x1 - x0) * 0.14))
        for index, z in enumerate((-0.92, 0.18, 0.96)):
            ripple_x = x0 + 0.28 + index * (x1 - x0) * 0.27
            if ripple_x + ripple_length <= x1 - 0.14:
                overlays.append((
                    "water_ripple",
                    (ripple_x, water_top + 0.006, z - 0.025,
                     ripple_x + ripple_length, water_top + 0.013, z + 0.025),
                    (0.28, 0.48, 0.52),
                ))

    if integrity < 70.0:
        severity = (70.0 - integrity) / 70.0
        center_x = (x0 + x1) / 2.0
        center_y = floor_y + 0.90
        radius_x = 0.07 + severity * 0.15
        radius_y = 0.08 + severity * 0.12
        for side in (-1, 1):
            z0, z1 = (-1.73, -1.665) if side < 0 else (1.665, 1.73)
            overlays.append((
                "breach",
                (center_x - radius_x, center_y - radius_y, z0,
                 center_x + radius_x, center_y + radius_y, z1),
                (0.025, 0.032, 0.035),
            ))
            fracture_color = (0.20, 0.065, 0.045)
            overlays.extend((
                ("fracture", (center_x - radius_x - 0.18, center_y + radius_y * 0.30, z0,
                              center_x - radius_x * 0.15, center_y + radius_y * 0.30 + 0.025, z1),
                 fracture_color),
                ("fracture", (center_x + radius_x * 0.15, center_y - radius_y * 0.55, z0,
                              center_x + radius_x + 0.18, center_y - radius_y * 0.55 + 0.025, z1),
                 fracture_color),
                ("fracture", (center_x - 0.018, center_y + radius_y * 0.35, z0,
                              center_x + 0.018, center_y + radius_y * 0.35 + 0.14, z1),
                 fracture_color),
            ))

    return tuple(overlays)
