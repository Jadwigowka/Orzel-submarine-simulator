"""Sterowanie widokiem optycznym peryskopu."""
from dataclasses import dataclass
import math

PERISCOPE_MAX_DEPTH_M = 12.0
# Dalej kadłub celu chowa się za horyzontem.
OPTICAL_RANGE_NM = 7.0
# Wysokość masztu nad wodą [m] zgodna z modelami w ship_models.
MAST_HEIGHT_M = {"MERCHANT": 26.0, "ESCORT": 24.0}
# Działka odczytu stadiometru przy największym powiększeniu [stopnie].
STADIMETER_STEP_DEGREES = 0.01
# Jaką część pola widzenia musi zajmować cel, aby rozpoznać jego typ.
IDENTIFY_FRACTION = 0.02
MIN_FOV_DEGREES = 6.0
MAX_FOV_DEGREES = 28.0


def periscope_direction(heading_degrees: float, yaw_degrees: float, pitch_degrees: float):
    """Zwraca znormalizowany kierunek optyki w układzie sceny 3D."""
    heading = math.radians(float(heading_degrees))
    yaw = math.radians(float(yaw_degrees))
    pitch = math.radians(max(-20.0, min(35.0, float(pitch_degrees))))
    # Kurs świata i oś Z sceny rosną w tę samą stronę (na południe), tak jak ruch okrętu.
    angle = heading + yaw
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


def compass_bearing(heading_degrees: float, yaw_degrees: float = 0.0) -> float:
    """Namiar rzeczywisty (0 = północ) osi peryskopu."""
    return (float(heading_degrees) + 90.0 + float(yaw_degrees)) % 360.0


def contact_bearing(data, contact) -> tuple[float, float]:
    """Namiar rzeczywisty i odległość [Mm] kontaktu."""
    dx = float(contact["x_nm"]) - data.position_x_nm
    dy = float(contact["y_nm"]) - data.position_y_nm
    return math.degrees(math.atan2(dx, dy)) % 360.0, math.hypot(dx, dy)


def contact_in_crosshair(data, view):
    """Kontakt najbliżej celownika, widoczny przy obecnej pogodzie."""
    world = getattr(data, "campaign_state", {}).get("world", {})
    reach = min(OPTICAL_RANGE_NM, float(world.get("visibility_nm", OPTICAL_RANGE_NM)))
    axis = compass_bearing(data.heading_degrees, view.yaw_degrees)
    best = None
    for contact in data.sonar_contacts:
        if contact.get("sunk"):
            continue
        bearing, distance = contact_bearing(data, contact)
        error = abs((bearing - axis + 180.0) % 360.0 - 180.0)
        # Bliski cel ma dużą szerokość kątową, więc wystarczy trafić w kadłub.
        half_width = math.degrees(math.atan2(0.03, max(distance, 0.01)))
        if distance <= reach and error <= max(view.fov_degrees * 0.05, half_width):
            if best is None or error < best[0]:
                best = (error, contact)
    return best[1] if best else None


def measure_range(data, view):
    """Dalmierz: odległość z kąta, pod jakim widać maszt o znanej wysokości.

    Zwraca (kontakt, odległość w Mm, czy rozpoznano typ) albo None. Podziałka
    ma skończoną dokładność, więc błąd rośnie z odległością i małym zoomem.
    """
    contact = contact_in_crosshair(data, view)
    if contact is None:
        return None
    bearing, distance = contact_bearing(data, contact)
    height_nm = MAST_HEIGHT_M.get(contact.get("kind"), 25.0) / 1852.0
    angle = math.degrees(math.atan2(height_nm, max(distance, 1e-4)))
    step = STADIMETER_STEP_DEGREES * view.fov_degrees / MIN_FOV_DEGREES
    reading = max(step, round(angle / step) * step)
    measured = height_nm / math.tan(math.radians(reading))
    identified = bool(contact.get("identified")) or angle / view.fov_degrees >= IDENTIFY_FRACTION
    contact["detected"] = True
    contact["confidence"] = 100.0
    contact["identified"] = identified
    contact["range_nm"] = measured
    contact["bearing"] = bearing
    return contact, measured, identified


def contact_type_known(contact) -> bool:
    """Typ znamy po obserwacji wzrokowej albo po dłuższym nasłuchu śrub."""
    return bool(contact.get("identified")) or float(contact.get("confidence", 0.0)) >= 60.0
