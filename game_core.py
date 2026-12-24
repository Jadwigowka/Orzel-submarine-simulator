"""Niezależna od Arcade warstwa danych i symulacji Orła.

Ten moduł nie tworzy okna ani zasobów graficznych. Dzięki temu jego logikę
można testować zwykłym unittest, również na maszynach bez OpenGL.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Final


@dataclass(frozen=True)
class ShipSpec:
    key: str
    name: str
    boat_type: str
    displacement: tuple[int, int]
    crew_capacity: int
    prisoner_capacity: int
    passenger_capacity: int
    officer_capacity: int
    front_launchers: int
    rear_launchers: int
    torpedo_capacity: int
    speed_knots: tuple[float, float, float, float]

    @property
    def total_launchers(self) -> int:
        return self.front_launchers + self.rear_launchers


SHIPS: Final[dict[str, ShipSpec]] = {
    "orzel": ShipSpec("orzel", "ORP Orzeł", "Orzeł", (1100, 1473), 60, 10, 5, 6, 4, 4, 20, (20, 12, 10, 9)),
    "sep": ShipSpec("sep", "ORP Sęp", "Orzeł", (1100, 1473), 60, 10, 5, 6, 4, 4, 20, (20, 12, 10, 9)),
    "wilk": ShipSpec("wilk", "ORP Wilk", "Wilk", (980, 1250), 46, 5, 3, 5, 4, 2, 10, (14.5, 10, 9, 9)),
    "rys": ShipSpec("rys", "ORP Ryś", "Wilk", (980, 1250), 46, 5, 3, 5, 4, 2, 10, (14.5, 10, 9, 9)),
    "sokol": ShipSpec("sokol", "ORP Sokół", "U", (540, 735), 33, 10, 3, 5, 4, 0, 8, (11, 10, 9, 9)),
    "dzik": ShipSpec("dzik", "ORP Dzik", "U", (540, 735), 33, 10, 3, 5, 4, 0, 8, (11, 10, 9, 9)),
    "jastrzab": ShipSpec("jastrzab", "ORP Jastrząb", "S-1", (800, 1062), 38, 10, 3, 6, 4, 0, 8, (14.5, 12, 11, 11)),
}

DEFAULT_INTERIOR_SYSTEMS: Final[dict[str, str]] = {
    "navigation": "GOTOWA",
    "periscope": "SCHOWANY",
    "engines": "ZATRZYMANE",
    "radio": "WYŁĄCZONE",
    "torpedoes": "ZABEZPIECZONE",
}


class GameData:
    """Stan kampanii; nie zawiera obiektów Arcade ani zasobów renderera."""

    def __init__(self) -> None:
        self.money = 4000
        self.captain: str | None = None
        self.starting_port: str | None = None
        self.difficulty = "Normal"
        self.crew: dict = {}
        self.boat: str | None = None
        self.depth = 0.0
        self.location_x = None
        self.location_y = None
        self.water_displacement: list[int] = []
        self.crew_capacity = 0
        self.prisoner_capacity = 0
        self.passenger_capacity = 0
        self.officer_capacity = 0
        self.torpedo_launchers = 0
        self.front_torpedo_launchers = 0
        self.back_torpedo_launchers = 0
        self.type: str | None = None
        self.torpedos_in_magazine = 0
        self.max_torpedo_in_magazine = 0
        self.speed: list[float] = []
        self.starting_date = None
        self.date = None
        self.game_minutes = 0.0
        self.position_x_nm = 0.0
        self.position_y_nm = 0.0
        self.heading_degrees = 0.0
        self.speed_level = 0
        self.waypoint_x_nm: float | None = None
        self.waypoint_y_nm: float | None = None
        self.autopilot = False
        self.interior_systems = DEFAULT_INTERIOR_SYSTEMS.copy()

    def set_boat(self, key: str) -> None:
        try:
            spec = SHIPS[key]
        except KeyError as exc:
            raise ValueError(f"Nieznany typ okrętu: {key!r}") from exc

        self.boat = spec.name
        self.type = spec.boat_type
        self.water_displacement = list(spec.displacement)
        self.crew_capacity = spec.crew_capacity
        self.prisoner_capacity = spec.prisoner_capacity
        self.passenger_capacity = spec.passenger_capacity
        self.officer_capacity = spec.officer_capacity
        self.front_torpedo_launchers = spec.front_launchers
        self.back_torpedo_launchers = spec.rear_launchers
        self.torpedo_launchers = spec.total_launchers
        self.torpedos_in_magazine = spec.torpedo_capacity
        self.max_torpedo_in_magazine = spec.torpedo_capacity
        self.speed = list(spec.speed_knots)

        # Nie zostawiamy historycznego dowódcy przypisanego do innej jednostki.
        if self.captain:
            from historical_data import HISTORICAL_COMMANDERS
            known = {name for names in HISTORICAL_COMMANDERS.values() for name in names}
            if self.captain in known and self.captain not in HISTORICAL_COMMANDERS.get(spec.name, []):
                self.captain = None


def advance_navigation(
    data: GameData,
    delta_time: float,
    throttle_input: int = 0,
    turn_input: int = 0,
) -> None:
    """Aktualizuje kurs i pozycję; czas w sekundach, prędkość w węzłach."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("delta_time musi być skończoną, nieujemną liczbą")
    if throttle_input not in (-1, 0, 1) or turn_input not in (-1, 0, 1):
        raise ValueError("Sterowanie musi należeć do zbioru {-1, 0, 1}")
    if not data.speed or data.interior_systems.get("engines") != "PRACUJĄ":
        data.speed_level = 0
        return

    data.speed_level = max(0, min(4, int(data.speed_level)))
    max_speed = float(data.speed[0])
    current_speed = max_speed * data.speed_level / 4
    if current_speed <= 0:
        return

    speed_ratio = current_speed / max(1.0, max_speed)
    data.heading_degrees = (
        data.heading_degrees + turn_input * 24.0 * max(0.25, speed_ratio) * delta_time
    ) % 360.0

    if throttle_input:
        distance_nm = current_speed * delta_time / 3600.0 * throttle_input
        heading = math.radians(data.heading_degrees)
        data.position_x_nm += math.cos(heading) * distance_nm
        data.position_y_nm -= math.sin(heading) * distance_nm



def set_engine_state(data: GameData, running: bool) -> None:
    data.interior_systems["engines"] = "PRACUJĄ" if running else "ZATRZYMANE"
    data.speed_level = 1 if running else 0
