"""Sterowanie widokiem optycznym peryskopu."""
from dataclasses import dataclass
import math

PERISCOPE_MAX_DEPTH_M = 12.0
MIN_FOV_DEGREES = 6.0
MAX_FOV_DEGREES = 28.0


def periscope_direction(heading_degrees: float, yaw_degrees: float, pitch_degrees: float):
    """Zwraca znormalizowany kierunek optyki w układzie sceny 3D."""
    heading = math.radians(float(heading_degrees))
    yaw = math.radians(float(yaw_degrees))
    pitch = math.radians(max(-20.0, min(35.0, float(pitch_degrees))))
    angle = -heading + yaw
    horizontal = math.cos(pitch)
    return (math.cos(angle) * horizontal, math.sin(pitch),
            math.sin(angle) * horizontal)


def can_use_periscope(data) -> bool:
    """Peryskop wymaga podniesionej kolumny i małego zanurzenia."""
    systems = getattr(data, "interior_systems", {}) or {}
    try:
        depth = float(getattr(data, "depth", 0.0))
    except (TypeError, ValueError):
        return False
    return (systems.get("periscope") == "PODNIESIONY"
            and math.isfinite(depth)
            and 0.0 <= depth <= PERISCOPE_MAX_DEPTH_M)


@dataclass
class PeriscopeView:
    """Kierunek obserwacji i powiększenie optycznego widoku peryskopu."""
    yaw_degrees: float = 0.0
    pitch_degrees: float = 0.0
    fov_degrees: float = 18.0

    def rotate(self, dx: float, dy: float) -> None:
        self.yaw_degrees = (self.yaw_degrees + float(dx) * 0.12 + 180.0) % 360.0 - 180.0
        self.pitch_degrees = max(-20.0, min(35.0, self.pitch_degrees + float(dy) * 0.10))

    def zoom(self, scroll_y: float) -> None:
        self.fov_degrees = max(MIN_FOV_DEGREES,
                               min(MAX_FOV_DEGREES, self.fov_degrees - float(scroll_y) * 1.5))

    def reset(self) -> None:
        self.yaw_degrees = 0.0
        self.pitch_degrees = 0.0
        self.fov_degrees = 18.0
