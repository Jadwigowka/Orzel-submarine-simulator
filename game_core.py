"""Niezależna od Arcade warstwa danych i symulacji Orła.

Ten moduł nie tworzy okna ani zasobów graficznych. Dzięki temu jego logikę
można testować zwykłym unittest, również na maszynach bez OpenGL.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Final

from historical_data import commander_matches_boat
from world_map import advance_rhumb_position, is_sea, local_to_world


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
        self.current_port: str | None = None
        self.world_latitude: float | None = None
        self.world_longitude: float | None = None
        self.world_waypoint_port: str | None = None
        self.gun_ammo = 30
        self.gun_cooldown = 0.0
        self.gun_bearing_degrees = 0.0
        self.gun_elevation_degrees = 15.0
        self.gun_flash = 0.0
        self.difficulty = "Normal"
        self.crew: dict = {}
        self.campaign_state: dict = {}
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
        self.reverse_gear = False
        self.waypoint_x_nm: float | None = None
        self.waypoint_y_nm: float | None = None
        self.autopilot = False
        self.interior_systems = DEFAULT_INTERIOR_SYSTEMS.copy()
        self.fuel_percent = 100.0
        self.battery_percent = 100.0
        self.oxygen_percent = 100.0
        self.hull_integrity = 100.0
        self.flooding_percent = 0.0
        self.crew_morale = 100.0
        # Uproszczone poziomy zbiorników dziobowego i rufowego; układ historyczny nieustalony.
        self.ballast_forward = 0.0
        self.ballast_aft = 0.0
        self.ballast_forward_target = 0.0
        self.ballast_aft_target = 0.0
        self.ballast_fast_dive = False
        self.ballast_emergency_blow = False
        self.compressed_air_percent = 100.0
        self.electric_motor = False
        self.last_system_warning = ""
        self.sonar_mode = "OFF"
        self.sonar_contacts: list[dict] = []
        self.active_ping_timer = 0.0
        self.self_detectable_timer = 0.0
        self.sonar_scan_timer = 0.0
        self.selected_target_id = None
        self.active_torpedoes = []
        self.last_torpedo_message = ""
        # Zdarzenia dla warstwy graficznej; nie są zapisywane.
        self.combat_events: list[dict] = []

    @property
    def ballast_level(self) -> float:
        """Średnia nastawa obu zbiorników — zgodność ze starym API."""
        return (self.ballast_forward_target + self.ballast_aft_target) / 2.0

    @ballast_level.setter
    def ballast_level(self, value: float) -> None:
        """Starsze rozkazy ustawiają nastawę obu zbiorników równomiernie."""
        level = float(value)
        if not math.isfinite(level):
            raise ValueError("Poziom balastu musi być liczbą skończoną")
        level = max(0.0, min(100.0, level))
        self.ballast_forward_target = level
        self.ballast_aft_target = level

    @property
    def trim_degrees(self) -> float:
        """Umowny kąt trymu; dodatni oznacza cięższą rufę."""
        from ballast_model import trim_degrees
        return trim_degrees(self)

    @property
    def target_trim_degrees(self) -> float:
        from ballast_model import target_trim_degrees
        return target_trim_degrees(self)

    @property
    def bow_depth_m(self) -> float:
        from ballast_model import end_depths
        return end_depths(self)[0]

    @property
    def stern_depth_m(self) -> float:
        from ballast_model import end_depths
        return end_depths(self)[1]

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
        if self.captain and not commander_matches_boat(self.captain, spec.name):
            self.captain = None


def compass_degrees(heading_degrees: float) -> float:
    """Zamienia kąt świata (0 = wschód) na kurs kompasowy (0 = północ)."""
    return (heading_degrees + 90.0) % 360.0


# Przy pełnej prędkości daje promień cyrkulacji rzędu długości okrętu.
MAX_TURN_RATE_DEGREES: Final = 6.0


def _crew_skill(data: GameData, specialty: str) -> float:
    """Średnia umiejętność obsady specjalistycznej; neutralna bez specjalisty."""
    members = getattr(data, "crew", {})
    if not isinstance(members, dict):
        return 50.0
    values = [
        float(member.get("skill", 50))
        * (0.5 + 0.5 * max(0.0, min(100.0, float(member.get("health", 100))) / 100.0))
        * (1.0 - 0.004 * max(0.0, min(100.0, float(member.get("fatigue", 0)))))
        for member in members.values()
        if isinstance(member, dict)
        and (member.get("specialty") == specialty
             or specialty in str(member.get("role", "")).lower())
    ]
    return sum(values) / len(values) if values else 50.0


def current_max_speed(data: GameData) -> float:
    """Prędkość zależy od stanu napędu i kompetencji mechaników."""
    if not data.speed:
        return 0.0
    base = float(data.speed[-1] if data.depth > 1.0 else data.speed[0])
    state = getattr(data, "campaign_state", {})
    maintenance = state.get("maintenance", {}) if isinstance(state, dict) else {}
    system = "Silniki elektryczne" if data.electric_motor or data.depth > 1.0 else "Silniki diesla"
    condition = max(0.0, min(100.0, float(maintenance.get(system, 100))))
    mechanic_skill = _crew_skill(data, "mechanika")
    condition_factor = 0.65 + 0.35 * condition / 100.0
    crew_factor = max(0.90, min(1.05, 1.0 + (mechanic_skill - 50.0) / 1000.0))
    battery_condition = max(0.0, min(100.0, float(maintenance.get("Akumulatory", 100))))
    battery_factor = 0.75 + 0.25 * battery_condition / 100.0 if data.electric_motor or data.depth > 1.0 else 1.0
    # Uszkodzenia lokalne ograniczają moc odpowiedniego zespołu napędowego.
    from damage_model import ensure_damage_state
    compartments = ensure_damage_state(data)
    engine_compartment = "stern_electric" if data.electric_motor or data.depth > 1.0 else "diesel_room"
    engine_integrity = compartments[engine_compartment]["integrity"]
    engine_damage_factor = 0.50 + 0.50 * engine_integrity / 100.0
    if data.electric_motor or data.depth > 1.0:
        battery_integrity = min(
            compartments["petty_battery"]["integrity"],
            compartments["officer_battery"]["integrity"],
        )
        battery_factor *= 0.75 + 0.25 * battery_integrity / 100.0
    world = state.get("world", {}) if isinstance(state, dict) else {}
    weather = world.get("weather", "clear")
    weather_factor = {"clear": 1.0, "cloudy": 1.0, "rain": 0.94, "fog": 0.97, "storm": 0.78}.get(weather, 1.0)
    temperature = float(world.get("engine_temperature", 25.0))
    heat_factor = max(0.65, 1.0 - max(0.0, temperature - 90.0) * 0.007)
    return base * condition_factor * crew_factor * battery_factor * engine_damage_factor * weather_factor * heat_factor


# Ląd i pirs portu [Mm]: x_min, x_max, y_min, y_max, z zapasem na kadłub.
PORT_OBSTACLES: Final = ((-0.55, -0.060, -0.62, 0.62), (-0.10, 0.082, -0.042, -0.010))


def _in_port_obstacle(x: float, y: float) -> bool:
    return any(x0 < x < x1 and y0 < y < y1 for x0, x1, y0, y1 in PORT_OBSTACLES)


def autopilot_goal(data: GameData, goal: tuple[float, float] | None = None) -> tuple[float, float]:
    """Najbliższy punkt trasy; gdy na drodze leży port, omija go od północy lub południa."""
    x, y = data.position_x_nm, data.position_y_nm
    goal_x, goal_y = goal if goal is not None else (data.waypoint_x_nm, data.waypoint_y_nm)
    x0, y0, y1 = -0.60, -0.68, 0.68

    def path(to_x, to_y):
        samples = max(2, int(math.hypot(to_x - x, to_y - y) / 0.02))
        return [(x + (to_x - x) * i / samples, y + (to_y - y) * i / samples) for i in range(samples + 1)]

    if any(x0 < px < -0.02 and y0 < py < y1 for px, py in path(goal_x, goal_y)):
        side = 0.80 if y + goal_y >= 0 else -0.80
        if x < x0 and abs(y) < 0.75:
            return -0.75, side
        # Wzdłuż boku portu, na stronę, po której leży cel.
        goal_x, goal_y = (0.20 if goal_x > -0.3 or abs(y) < 0.72 else -0.75), side
    # Pirs omijamy od strony morza, chyba że cel leży tuż przy nim.
    if x < 0.25 and math.hypot(goal_x, goal_y) > 0.25 and (y + 0.026) * (goal_y + 0.026) < 0 \
            and any(-0.12 < px < 0.12 and abs(py + 0.026) < 0.04 for px, py in path(goal_x, goal_y)):
        return 0.35, -0.026
    return goal_x, goal_y


def advance_navigation(
    data: GameData,
    delta_time: float,
    throttle_input: int = 0,
    turn_input: float = 0.0,
) -> None:
    """Aktualizuje kurs i pozycję; czas w sekundach, prędkość w węzłach."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("delta_time musi być skończoną, nieujemną liczbą")
    if (throttle_input not in (-1, 0, 1)
            or not isinstance(turn_input, (int, float))
            or not math.isfinite(turn_input) or not -1.0 <= turn_input <= 1.0):
        raise ValueError("Sterowanie przepustnicą musi należeć do {-1, 0, 1}, a sterem do [-1, 1]")
    if data.hull_integrity <= 0 or data.flooding_percent >= 100:
        data.speed_level = 0
        data.autopilot = False
        data.interior_systems["engines"] = "ZATRZYMANE"
        return
    if not data.speed or data.interior_systems.get("engines") != "PRACUJĄ":
        data.speed_level = 0
        return

    data.speed_level = max(0, min(4, int(data.speed_level)))
    max_speed = current_max_speed(data)
    reverse_ratio = 0.35 if getattr(data, "reverse_gear", False) else 1.0
    current_speed = max_speed * data.speed_level / 4 * reverse_ratio
    if current_speed <= 0:
        return

    speed_ratio = current_speed / max(1.0, max_speed)
    navigator_skill = _crew_skill(data, "nawigacja")
    steering_bonus = max(0.90, min(1.05, 1.0 + (navigator_skill - 50.0) / 1000.0))
    data.heading_degrees = (
        data.heading_degrees + turn_input * MAX_TURN_RATE_DEGREES
        * steering_bonus * max(0.25, speed_ratio) * delta_time
    ) % 360.0

    if throttle_input:
        direction = -1.0 if getattr(data, "reverse_gear", False) else 1.0
        distance_nm = current_speed * delta_time / 3600.0 * throttle_input * direction
        heading = math.radians(data.heading_degrees)
        new_x = data.position_x_nm + math.cos(heading) * distance_nm
        new_y = data.position_y_nm - math.sin(heading) * distance_nm
        if (_in_port_obstacle(new_x, new_y)
                and not _in_port_obstacle(data.position_x_nm, data.position_y_nm)):
            data.speed_level = 0
            data.autopilot = False
            data.last_system_warning = "NABRZEŻE — OKRĘT ZATRZYMANY"
            return
        course = (data.heading_degrees + 90.0) % 360.0
        if distance_nm < 0:
            course = (course + 180.0) % 360.0
        start_latitude = data.world_latitude if data.world_latitude is not None else 54.5189
        start_longitude = data.world_longitude if data.world_longitude is not None else 18.5305
        travel_nm = abs(distance_nm)
        samples = max(1, math.ceil(travel_nm / 0.05))
        for index in range(1, samples + 1):
            travelled_nm = travel_nm * index / samples
            candidate = advance_rhumb_position(
                start_latitude, start_longitude, course, travelled_nm
            )
            if not is_sea(*candidate):
                # Przy dużym kroku czasu zatrzymaj okręt przed pierwszą próbką lądu,
                # zamiast sprawdzać wyłącznie punkt końcowy i przeskakiwać brzeg.
                safe_fraction = (index - 1) / samples
                safe_distance = travel_nm * safe_fraction
                signed_distance = distance_nm * safe_fraction
                data.position_x_nm += math.cos(heading) * signed_distance
                data.position_y_nm -= math.sin(heading) * signed_distance
                data.world_latitude, data.world_longitude = advance_rhumb_position(
                    start_latitude, start_longitude, course, safe_distance
                )
                data.speed_level = 0
                data.autopilot = False
                data.last_system_warning = "LINIA BRZEGOWA — OKRĘT ZATRZYMANY PRZED LĄDEM"
                return
        data.position_x_nm = new_x
        data.position_y_nm = new_y
        data.world_latitude, data.world_longitude = candidate



def set_engine_state(data: GameData, running: bool) -> None:
    data.interior_systems["engines"] = "PRACUJĄ" if running else "ZATRZYMANE"
    data.speed_level = 1 if running and not getattr(data, "reverse_gear", False) else 0


def _clamp_percent(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def set_propulsion_mode(data: GameData, electric: bool) -> None:
    """Przełącza tryb napędu; napęd elektryczny wymaga dostępnej baterii."""
    if electric and data.battery_percent <= 0:
        data.last_system_warning = "BATERIE ROZŁADOWANE"
        return
    data.electric_motor = bool(electric)
    data.last_system_warning = "NAPĘD ELEKTRYCZNY" if electric else "NAPĘD DIESLA"


def apply_damage(data: GameData, hull: float = 0.0, flooding: float = 0.0,
                 compartment: str | None = None) -> None:
    """Nakłada uszkodzenia agregatu oraz wskazanego przedziału kadłuba."""
    try:
        hull = float(hull)
        flooding = float(flooding)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Uszkodzenia muszą być skończonymi, nieujemnymi wartościami") from exc
    if not math.isfinite(hull) or not math.isfinite(flooding) or hull < 0 or flooding < 0:
        raise ValueError("Uszkodzenia muszą być skończonymi, nieujemnymi wartościami")
    from damage_model import COMPARTMENT_KEYS, apply_compartment_hit, ensure_damage_state
    if compartment is not None and compartment not in COMPARTMENT_KEYS:
        raise ValueError(f"Nieznany przedział okrętu: {compartment!r}")
    damage_state = ensure_damage_state(data)
    data.hull_integrity = _clamp_percent(data.hull_integrity - hull)
    data.flooding_percent = _clamp_percent(data.flooding_percent + flooding)
    apply_compartment_hit(data, hull, flooding, compartment, damage_state)
    if compartment == "control_room" and (hull > 0 or flooding > 0):
        campaign = getattr(data, "campaign_state", {})
        maintenance = campaign.setdefault("maintenance", {}) if isinstance(campaign, dict) else {}
        if isinstance(maintenance, dict):
            try:
                hydraulic = float(maintenance.get("Hydraulika", 100.0))
            except (TypeError, ValueError):
                hydraulic = 0.0
            hydraulic_damage = hull * 0.5 + flooding * 0.25
            maintenance["Hydraulika"] = max(0.0, min(100.0, hydraulic) - hydraulic_damage)
            if maintenance["Hydraulika"] <= 0.0:
                data.last_system_warning = "AWARIA HYDRAULIKI — ZWYKŁE STEROWANIE BALASTEM NIEDOSTĘPNE"
    if data.flooding_percent >= 100:
        data.last_system_warning = "KRYTYCZNE ZALANIE"
    elif data.hull_integrity <= 25:
        data.last_system_warning = "KRYTYCZNY STAN KADŁUBA"


def advance_systems(data: GameData, delta_time: float) -> None:
    """Symuluje zużycie paliwa, baterii i tlenu oraz działanie pomp."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("delta_time musi być skończoną, nieujemną liczbą")
    if delta_time == 0:
        return
    if data.hull_integrity <= 0 or data.flooding_percent >= 100:
        data.speed_level = 0
        data.autopilot = False
        data.interior_systems["engines"] = "ZATRZYMANE"
        return
    engines_running = data.interior_systems.get("engines") == "PRACUJĄ"
    submerged = data.depth > 1.0
    if engines_running and data.speed_level > 0:
        load = data.speed_level / 4.0
        if data.electric_motor or submerged:
            data.battery_percent = _clamp_percent(data.battery_percent - delta_time * (0.0015 + load * 0.004))
            if data.battery_percent <= 0:
                data.speed_level = 0
                data.last_system_warning = "BATERIE ROZŁADOWANE — NAPĘD ZATRZYMANY"
        else:
            # Zasięg ok. 7000 Mm przy 10 węzłach, jak na prawdziwym Orle;
            # dawne zużycie wystarczało na 200 Mm i wykluczało rejs do innego portu.
            data.fuel_percent = _clamp_percent(data.fuel_percent - delta_time * (0.000006 + load * load * 0.000136))
            data.battery_percent = _clamp_percent(data.battery_percent + delta_time * 0.002)
            if data.fuel_percent <= 0:
                data.speed_level = 0
                data.last_system_warning = "BRAK PALIWA — SILNIKI ZATRZYMANE"
    elif engines_running and not submerged and not data.electric_motor and data.fuel_percent > 0:
        # Diesel na postoju ładuje akumulatory.
        data.fuel_percent = _clamp_percent(data.fuel_percent - delta_time * 0.000006)
        data.battery_percent = _clamp_percent(data.battery_percent + delta_time * 0.002)
    crew_factor = max(1, len(data.crew))
    if submerged:
        data.oxygen_percent = _clamp_percent(data.oxygen_percent - delta_time * (0.00015 + min(crew_factor, 60) * 0.000003))
    else:
        data.oxygen_percent = _clamp_percent(data.oxygen_percent + delta_time * 0.05)
    if data.oxygen_percent <= 0:
        data.crew_morale = _clamp_percent(data.crew_morale - delta_time * 0.01)
        data.last_system_warning = "KRYTYCZNY POZIOM TLENU"
    from damage_model import COMPARTMENT_KEYS, advance_compartment_flooding
    from crew_alarm_system import advance_crew_alarm_response
    from pump_system import advance_pump_tasks, get_pump_condition
    advance_crew_alarm_response(data)
    pump_rate = (0.05 if data.battery_percent > 0 else 0.01) * get_pump_condition(data) / 100.0
    crew_pump_rates = advance_pump_tasks(data, delta_time)
    if data.flooding_percent > 0:
        from damage_model import ensure_damage_state
        compartment_damage = ensure_damage_state(data)
        pump_target = max(
            COMPARTMENT_KEYS,
            key=lambda key: compartment_damage[key]["flooding"],
        )
        pump_rates = {
            key: crew_pump_rates.get(key, 0.0) + (pump_rate if key == pump_target else 0.0)
            for key in COMPARTMENT_KEYS
        }
    else:
        pump_rates = 0.0
    advance_compartment_flooding(data, delta_time, pump_rates)
    from ballast_model import advance_tanks, normalize_tanks, target_depth as calculate_target_depth
    normalize_tanks(data)
    campaign = getattr(data, "campaign_state", None)
    if isinstance(campaign, dict):
        maintenance = campaign.setdefault("maintenance", {})
        if not isinstance(maintenance, dict):
            maintenance = {}
            campaign["maintenance"] = maintenance
        maintenance.setdefault("Hydraulika", 100.0)
    else:
        maintenance = None
    try:
        hydraulic_integrity = float(maintenance.get("Hydraulika", 100.0)) if maintenance else 100.0
    except (TypeError, ValueError):
        hydraulic_integrity = 0.0
    diesel_hydraulic_power = (
        not submerged and engines_running and not data.electric_motor and data.fuel_percent > 0.0
    )
    hydraulic_power_available = data.battery_percent > 0.0 or diesel_hydraulic_power
    if (hydraulic_integrity <= 0.0 or not hydraulic_power_available) and not data.ballast_emergency_blow:
        data.ballast_forward_target = data.ballast_forward
        data.ballast_aft_target = data.ballast_aft
        data.ballast_fast_dive = False
        data.last_system_warning = (
            "AWARIA HYDRAULIKI — ZWYKŁE STEROWANIE BALASTEM NIEDOSTĘPNE"
            if hydraulic_integrity <= 0.0 else
            "BRAK ZASILANIA HYDRAULIKI — BALASTOWANIE ZATRZYMANE"
        )
    before_ballast = (data.ballast_forward, data.ballast_aft)
    emergency_blow_active = data.ballast_emergency_blow
    advance_tanks(data, delta_time)
    if emergency_blow_active and not data.ballast_emergency_blow:
        if data.ballast_forward + data.ballast_aft <= 1e-9:
            data.last_system_warning = "PRZEDMUCH ZAKOŃCZONY — ZBIORNIKI OPRÓŻNIONE"
        elif data.compressed_air_percent <= 1e-9:
            data.last_system_warning = "PRZEDMUCH PRZERWANY — BRAK SPRĘŻONEGO POWIETRZA"
    ballast_moved = (
        abs(data.ballast_forward - before_ballast[0])
        + abs(data.ballast_aft - before_ballast[1])
    )
    if ballast_moved > 1e-9 and not emergency_blow_active and maintenance is not None:
        # Zużycie zależy od faktycznie przepompowanej wody, nie od czasu klatki.
        # 0,02 pp integralności na 1 pp ruchu każdego zbiornika daje 4 pp
        # zużycia przy pełnym napełnieniu obu zbiorników.
        maintenance["Hydraulika"] = max(
            0.0, hydraulic_integrity - ballast_moved * 0.02
        )
    if (not submerged and data.current_port and engines_running
            and not data.ballast_fast_dive and not data.ballast_emergency_blow):
        data.compressed_air_percent = _clamp_percent(
            data.compressed_air_percent + delta_time * 0.02
        )
    # Średni rzeczywisty poziom balastu steruje zanurzeniem; różnica daje trym.
    target_depth = min(
        MAX_DEPTH_M,
        calculate_target_depth(data) + max(0.0, data.flooding_percent - 50.0) * 2.0,
    )
    if data.ballast_emergency_blow:
        depth_rate = 3.0
    elif data.ballast_fast_dive:
        depth_rate = 2.4
    else:
        depth_rate = 1.2
    step = delta_time * depth_rate
    data.depth = max(0.0, min(MAX_DEPTH_M, data.depth + max(-step, min(step, target_depth - data.depth))))
    if data.depth <= 1.0 and data.ballast_emergency_blow:
        data.ballast_emergency_blow = False
        data.ballast_forward_target = data.ballast_forward
        data.ballast_aft_target = data.ballast_aft
        data.last_system_warning = "OKRĘT NA POWIERZCHNI — PRZEDMUCH ZAKOŃCZONY"
    if data.depth > SAFE_DEPTH_M:
        apply_damage(data, hull=(data.depth - SAFE_DEPTH_M) * 0.01 * delta_time)
        data.last_system_warning = "PRZEKROCZONO BEZPIECZNĄ GŁĘBOKOŚĆ"


MAX_DEPTH_M: Final = 200.0
SAFE_DEPTH_M: Final = 100.0
LOOKOUT_RANGE_NM: Final = 4.0
PERISCOPE_DEPTH_M: Final = 12.0


SONAR_CONTACT_SCENARIO: Final[tuple[dict, ...]] = (
    {"id": "C-01", "name": "Kontakt 01", "kind": "MERCHANT", "x_nm": 5.0, "y_nm": 4.0,
     "course": 225.0, "speed": 7.0, "noise": 1.0, "confidence": 0.0, "detected": False, "hull_percent": 100.0, "sunk": False},
    {"id": "C-02", "name": "Kontakt 02", "kind": "ESCORT", "x_nm": -8.0, "y_nm": 3.0,
     "course": 90.0, "speed": 12.0, "noise": 3.0, "confidence": 0.0, "detected": False},
    {"id": "C-03", "name": "Kontakt 03", "kind": "MERCHANT", "x_nm": 6.0, "y_nm": -10.0,
     "course": 315.0, "speed": 5.5, "noise": 0.8, "confidence": 0.0, "detected": False},
    {"id": "C-04", "name": "Kontakt 04", "kind": "ESCORT", "x_nm": -18.0, "y_nm": -8.0,
     "course": 180.0, "speed": 10.0, "noise": 2.5, "confidence": 0.0, "detected": False},
)


def initialize_sonar_contacts(data: GameData) -> None:
    """Tworzy początkowy ruch jednostek dla prototypowej misji."""
    if not data.sonar_contacts:
        data.sonar_contacts = [{"hull_percent": 100.0, "sunk": False, **contact} for contact in SONAR_CONTACT_SCENARIO]


def teleport_near_nearest_enemy(data: GameData, distance_m: float = 75.0) -> tuple[bool, str]:
    """Teleportuje okręt w pobliże najbliższej eskorty; dystanse świata są w milach morskich."""
    if not math.isfinite(distance_m) or distance_m <= 0 or distance_m > 100:
        raise ValueError("Odległość teleportacji musi być większa od 0 i nie większa niż 100 m.")
    enemies = [
        contact for contact in data.sonar_contacts
        if contact.get("kind") == "ESCORT" and not contact.get("sunk", False)
    ]
    if not enemies:
        return False, "Brak aktywnych wrogich okrętów na mapie."
    target = min(
        enemies,
        key=lambda contact: math.hypot(
            float(contact["x_nm"]) - data.position_x_nm,
            float(contact["y_nm"]) - data.position_y_nm,
        ),
    )
    dx = data.position_x_nm - float(target["x_nm"])
    dy = data.position_y_nm - float(target["y_nm"])
    current_distance = math.hypot(dx, dy)
    if current_distance < 1e-9:
        angle = math.radians(float(target.get("course", 0.0)) + 180.0)
        dx, dy = math.cos(angle), math.sin(angle)
    else:
        dx, dy = dx / current_distance, dy / current_distance
    offset_nm = distance_m / 1852.0
    new_x = float(target["x_nm"]) + dx * offset_nm
    new_y = float(target["y_nm"]) + dy * offset_nm
    if data.world_latitude is not None and data.world_longitude is not None:
        data.world_latitude, data.world_longitude = local_to_world(data, new_x, new_y)
    data.position_x_nm, data.position_y_nm = new_x, new_y
    data.current_port = None
    data.depth = 0.0
    from ballast_model import reset_tanks
    reset_tanks(data)
    data.speed_level = 0
    data.autopilot = False
    data.waypoint_x_nm = None
    data.waypoint_y_nm = None
    data.campaign_state["navigation_route"] = []
    data.campaign_state["navigation_route_index"] = 0
    target["detected"] = True
    target["confidence"] = 100.0
    data.selected_target_id = target.get("id")
    return True, f"Teleportacja: {target.get('name', target.get('id', 'wróg'))}, {distance_m:.0f} m od celu."


def advance_sonar(data: GameData, delta_time: float) -> None:
    """Przesuwa jednostki i aktualizuje wykrywanie pasywne/aktywne."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("delta_time sonaru musi być skończonym, nieujemnym czasem")
    initialize_sonar_contacts(data)
    active_ping_duration = min(delta_time, max(0.0, data.active_ping_timer))
    data.active_ping_timer = max(0.0, data.active_ping_timer - delta_time)
    data.self_detectable_timer = max(0.0, data.self_detectable_timer - delta_time)
    data.sonar_scan_timer += delta_time

    for contact in data.sonar_contacts:
        if contact.get("sunk", False):
            continue
        heading = math.radians(float(contact["course"]))
        distance_nm = float(contact["speed"]) * delta_time / 3600.0
        contact["x_nm"] = float(contact["x_nm"]) + math.cos(heading) * distance_nm
        contact["y_nm"] = float(contact["y_nm"]) - math.sin(heading) * distance_nm

    if data.sonar_scan_timer < 1.0:
        return
    scan_step = data.sonar_scan_timer
    data.sonar_scan_timer = 0.0
    world_state = getattr(data, "campaign_state", {}).get("world", {})
    own_noise = (data.speed_level * 1.1) + float(world_state.get("noise_level", 0.0)) + (
        1.8 if not data.electric_motor and data.depth <= 1.0
        and data.interior_systems.get("engines") == "PRACUJĄ" else 0.0
    )
    sonar_skill = _crew_skill(data, "sonar")
    maintenance = getattr(data, "campaign_state", {}).get("maintenance", {})
    hydrophone_condition = max(0.0, min(100.0, float(maintenance.get("Hydrofony", 100))))
    periscope_condition = max(0.0, min(100.0, float(maintenance.get("Peryskop", 100))))
    for contact in data.sonar_contacts:
        if contact.get("sunk", False):
            contact["confidence"] = 0.0
            contact["detected"] = False
            continue
        distance = math.hypot(float(contact["x_nm"]) - data.position_x_nm,
                              float(contact["y_nm"]) - data.position_y_nm)
        passive_range = max(1.5, 7.0 + float(contact["noise"]) * 2.5 - own_noise * 1.4)
        passive_range *= 0.9 + sonar_skill / 500.0
        passive_range *= 0.5 + 0.5 * hydrophone_condition / 100.0
        active_detected = active_ping_duration > 0 and distance <= 18.0
        passive_detected = data.sonar_mode == "PASSIVE" and distance <= passive_range
        # Obserwatorzy na mostku albo peryskop.
        visibility = float(world_state.get("visibility_nm", LOOKOUT_RANGE_NM))
        lookout = data.depth <= 1.0 or (
            data.depth <= PERISCOPE_DEPTH_M and data.interior_systems.get("periscope") == "PODNIESIONY")
        sighted = (lookout and distance <= min(LOOKOUT_RANGE_NM, visibility)
                   * (0.5 + 0.5 * periscope_condition / 100.0))
        if active_detected or passive_detected or sighted:
            detection_time = scan_step if passive_detected or sighted else min(scan_step, active_ping_duration)
            contact["confidence"] = min(
                100.0, float(contact["confidence"]) + detection_time * (15.0 + sonar_skill * 0.06)
            )
        else:
            contact["confidence"] = max(0.0, float(contact["confidence"]) - scan_step * 2.5)
        contact["detected"] = contact["confidence"] >= 25.0
        if contact["detected"]:
            # Rozpoznanie zostaje zapamiętane także po utracie kontaktu.
            contact["discovered"] = True


def set_sonar_mode(data: GameData, mode: str) -> None:
    if mode not in {"OFF", "PASSIVE"}:
        raise ValueError("Nieznany tryb sonaru")
    data.sonar_mode = mode


def trigger_active_sonar(data: GameData) -> bool:
    """Nadaje krótki impuls aktywnego sonaru; ujawnia pozycję okrętu."""
    if data.active_ping_timer > 0:
        data.last_system_warning = "SONAR AKTYWNY — IMPULS W TOKU"
        return False
    data.active_ping_timer = 8.0
    data.self_detectable_timer = 12.0
    data.last_system_warning = "WYSŁANO IMPULS SONAROWY — MOŻLIWE WYKRYCIE OKRĘTU"
    return True


def select_sonar_target(data: GameData, direction: int = 1):
    """Przełącza wybrany cel po wykrytych kontaktach."""
    if direction not in (-1, 1):
        raise ValueError("Kierunek wyboru celu musi wynosić -1 albo 1")
    contacts = [item for item in data.sonar_contacts
                if item.get("detected") and not item.get("sunk", False)]
    if not contacts:
        data.selected_target_id = None
        data.last_torpedo_message = "BRAK WYKRYTYCH CELÓW"
        return None
    ids = [item["id"] for item in contacts]
    if data.selected_target_id not in ids:
        index = 0 if direction > 0 else len(ids) - 1
    else:
        index = (ids.index(data.selected_target_id) + direction) % len(ids)
    data.selected_target_id = ids[index]
    target = contacts[index]
    data.last_torpedo_message = "CEL WYBRANY: " + target["id"]
    return target


TORPEDO_SPEED_KNOTS: Final = 40.0
TORPEDO_RUN_SECONDS: Final = 1200.0
TORPEDO_RANGE_NM: Final = TORPEDO_SPEED_KNOTS * TORPEDO_RUN_SECONDS / 3600.0
TORPEDO_HIT_NM: Final = 10.0 / 1852.0  # promień bezpośredniego trafienia: 10 m
MAX_ACTIVE_TORPEDOES: Final = 20
HULL_HALF_LENGTH_NM: Final = {"MERCHANT": 55.0 / 1852.0, "ESCORT": 45.0 / 1852.0}
SINK_REWARD: Final = {"MERCHANT": 1500, "ESCORT": 1000}


def intercept_solution(data: GameData, target: dict) -> tuple[float, float] | None:
    """Kurs torpedy i czas biegu [s] do celu płynącego stałym kursem."""
    dx = float(target["x_nm"]) - data.position_x_nm
    dy = float(target["y_nm"]) - data.position_y_nm
    course = math.radians(float(target["course"]))
    vx = math.cos(course) * float(target["speed"])
    vy = -math.sin(course) * float(target["speed"])
    # |d + v*t| = V*t; torpeda jest zawsze szybsza od celu, więc istnieje jeden dodatni pierwiastek.
    a = TORPEDO_SPEED_KNOTS ** 2 - vx * vx - vy * vy
    if a <= 0:
        return None
    b = dx * vx + dy * vy
    hours = (b + math.sqrt(b * b + a * (dx * dx + dy * dy))) / a
    bearing = math.degrees(math.atan2(-(dy + vy * hours), dx + vx * hours)) % 360.0
    return bearing, hours * 3600.0


def fire_torpedo(data: GameData, launcher_preference: str | None = None) -> bool:
    """Wystrzeliwuje torpedę po sprawdzeniu wykrycia, zasięgu i sektorów wyrzutni."""
    target = next((item for item in data.sonar_contacts
                   if item.get("id") == data.selected_target_id
                   and item.get("detected") and not item.get("sunk", False)), None)
    if target is None:
        data.last_torpedo_message = "WYBIERZ WYKRYTY CEL (T)"
        return False
    if data.torpedos_in_magazine <= 0:
        data.last_torpedo_message = "BRAK TORPED W MAGAZYNIE"
        return False
    dx = float(target["x_nm"]) - data.position_x_nm
    dy = float(target["y_nm"]) - data.position_y_nm
    distance = math.hypot(dx, dy)
    solution = intercept_solution(data, target)
    if solution is None or solution[1] > TORPEDO_RUN_SECONDS:
        data.last_torpedo_message = "CEL POZA ZASIĘGIEM: %.1f Mm" % distance
        return False
    if len(data.active_torpedoes) >= MAX_ACTIVE_TORPEDOES:
        data.last_torpedo_message = "ZBYT WIELE TORPED W BIEGU"
        return False
    maintenance = getattr(data, "campaign_state", {}).get("maintenance", {})
    if float(maintenance.get("Wyrzutnie torped", 100)) < 10:
        data.last_torpedo_message = "WYRZUTNIE USZKODZONE — WYMAGANA NAPRAWA"
        return False
    bearing = solution[0]
    relative = (bearing - data.heading_degrees + 180.0) % 360.0 - 180.0
    if launcher_preference == "DZIÓB":
        if data.front_torpedo_launchers <= 0 or abs(relative) > 70.0:
            data.last_torpedo_message = "CEL POZA SEKTOREM WYRZUTNI DZIOBOWYCH"
            return False
        launcher = "DZIÓB"
    elif launcher_preference == "RUFA":
        if data.back_torpedo_launchers <= 0 or abs(relative) < 110.0:
            data.last_torpedo_message = "CEL POZA SEKTOREM WYRZUTNI RUFOWYCH"
            return False
        launcher = "RUFA"
    elif abs(relative) <= 70.0 and data.front_torpedo_launchers > 0:
        launcher = "DZIÓB"
    elif abs(relative) >= 110.0 and data.back_torpedo_launchers > 0:
        launcher = "RUFA"
    else:
        data.last_torpedo_message = "CEL POZA SEKTROREM WYRZUTNI"
        return False
    # Żyroskop ustawia kurs na punkt spotkania; zmiana kursu przez cel oznacza pudło.
    launch_course = bearing
    data.active_torpedoes.append({
        "x_nm": data.position_x_nm,
        "y_nm": data.position_y_nm,
        "course": launch_course,
        "target_id": target["id"],
        "speed": TORPEDO_SPEED_KNOTS,
        "remaining_seconds": TORPEDO_RUN_SECONDS,
        "launcher": launcher,
    })
    data.torpedos_in_magazine -= 1
    data.last_torpedo_message = "TORPEDA WYSTRZELONA Z WYRZUTNI " + launcher
    return True



def fire_torpedo_straight(data: GameData, launcher_preference: str | None = None) -> bool:
    """Wystrzeliwuje torpedę bez blokady celu, po stałym kursie dziobu albo rufy."""
    if data.torpedos_in_magazine <= 0:
        data.last_torpedo_message = "BRAK TORPED W MAGAZYNIE"
        return False
    if len(data.active_torpedoes) >= MAX_ACTIVE_TORPEDOES:
        data.last_torpedo_message = "ZBYT WIELE TORPED W BIEGU"
        return False

    maintenance = getattr(data, "campaign_state", {}).get("maintenance", {})
    if float(maintenance.get("Wyrzutnie torped", 100)) < 10:
        data.last_torpedo_message = "WYRZUTNIE USZKODZONE — WYMAGANA NAPRAWA"
        return False

    if launcher_preference == "RUFA":
        if data.back_torpedo_launchers <= 0:
            data.last_torpedo_message = "TEN OKRĘT NIE MA RUFOWYCH WYRZUTNI"
            return False
        launcher = "RUFA"
        launch_course = float(data.heading_degrees) + 180.0
    elif launcher_preference == "DZIÓB":
        if data.front_torpedo_launchers <= 0:
            data.last_torpedo_message = "TEN OKRĘT NIE MA DZIOBOWYCH WYRZUTNI"
            return False
        launcher = "DZIÓB"
        launch_course = float(data.heading_degrees)
    elif data.front_torpedo_launchers > 0:
        launcher = "DZIÓB"
        launch_course = float(data.heading_degrees)
    elif data.back_torpedo_launchers > 0:
        launcher = "RUFA"
        launch_course = float(data.heading_degrees) + 180.0
    else:
        data.last_torpedo_message = "OKRĘT NIE MA DOSTĘPNYCH WYRZUTNI"
        return False

    launch_course %= 360.0
    data.active_torpedoes.append({
        "x_nm": data.position_x_nm,
        "y_nm": data.position_y_nm,
        "course": launch_course,
        "target_id": None,
        "speed": TORPEDO_SPEED_KNOTS,
        "remaining_seconds": TORPEDO_RUN_SECONDS,
        "launcher": launcher,
        "guidance": "STRAIGHT",
    })
    data.torpedos_in_magazine -= 1
    data.last_torpedo_message = (
        f"TORPEDA ODPALONA NA WPROST Z WYRZUTNI {launcher} — KURS {launch_course:03.0f}°"
    )
    return True


def sink_contact(data: GameData, contact: dict) -> None:
    """Wspólny, idempotentny skutek zatopienia torpedą, działem i miną."""
    if contact.get("sunk", False):
        return
    contact.update(hull_percent=0.0, sunk=True, speed=0.0, detected=False)
    data.money += SINK_REWARD.get(contact.get("kind"), 0)
    if data.selected_target_id == contact["id"]:
        data.selected_target_id = None


def _segment_distance(a, b, c, d) -> float:
    """Najmniejsza odległość odcinków ab i cd."""
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    def point(p, q, r):
        dx, dy = r[0] - q[0], r[1] - q[1]
        length = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((p[0] - q[0]) * dx + (p[1] - q[1]) * dy) / length)) if length else 0.0
        return math.hypot(p[0] - q[0] - t * dx, p[1] - q[1] - t * dy)

    if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
        return 0.0
    return min(point(a, c, d), point(b, c, d), point(c, a, b), point(d, a, b))


def _torpedo_victim(data: GameData, start, end, reach_nm: float) -> dict | None:
    """Pierwsza jednostka na torze torpedy, niezależnie od wybranego celu."""
    hits = []
    for contact in data.sonar_contacts:
        if contact.get("sunk", False):
            continue
        x, y = float(contact["x_nm"]), float(contact["y_nm"])
        half = HULL_HALF_LENGTH_NM.get(contact.get("kind"), 0.0)
        angle = math.radians(float(contact["course"]))
        dx, dy = math.cos(angle) * half, -math.sin(angle) * half
        if _segment_distance(start, end, (x - dx, y - dy), (x + dx, y + dy)) <= reach_nm:
            hits.append((math.dist(start, (x, y)), contact["id"], contact))
    return min(hits)[2] if hits else None


def advance_torpedoes(data: GameData, delta_time: float) -> None:
    """Prowadzi torpedy po stałym kursie i sprawdza trafienie."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("Czas symulacji torped musi być nieujemny i skończony")
    if not data.active_torpedoes:
        return
    maintenance = getattr(data, "campaign_state", {}).get("maintenance", {})
    launcher_condition = max(0.0, min(100.0, float(maintenance.get("Wyrzutnie torped", 100))))
    accuracy = max(0.7, min(1.15, 0.9 + _crew_skill(data, "uzbrojenie") / 500.0))
    accuracy *= 0.5 + 0.5 * launcher_condition / 100.0
    survivors = []
    for torpedo in data.active_torpedoes:
        start_x = float(torpedo["x_nm"])
        start_y = float(torpedo["y_nm"])
        course = math.radians(float(torpedo["course"]))
        remaining_before_step = max(0.0, float(torpedo["remaining_seconds"]))
        travel_time = min(delta_time, remaining_before_step)
        travel = float(torpedo["speed"]) * travel_time / 3600.0
        end_x = start_x + math.cos(course) * travel
        end_y = start_y - math.sin(course) * travel
        torpedo["x_nm"] = end_x
        torpedo["y_nm"] = end_y
        torpedo["remaining_seconds"] = max(0.0, remaining_before_step - delta_time)
        target = _torpedo_victim(data, (start_x, start_y), (end_x, end_y), TORPEDO_HIT_NM * accuracy)
        if target is not None:
            sink_contact(data, target)
            data.combat_events.append({"kind": "TORPEDO_HIT", "x_nm": float(target["x_nm"]), "y_nm": float(target["y_nm"]),
                                       "target_id": target["id"], "sunk": True})
            data.last_torpedo_message = "TRAFIENIE — " + target["id"] + " ZATOPIONY"
            continue
        if torpedo["remaining_seconds"] > 0:
            survivors.append(torpedo)
        else:
            data.last_torpedo_message = "TORPEDA MINĘŁA CEL / KONIEC BIEGU"
    data.active_torpedoes = survivors


def fire_deck_gun(data: GameData) -> bool:
    """Oddaje strzał z działa pokładowego do wykrytego celu nawodnego."""
    if data.depth > 1.0:
        data.last_torpedo_message = "DZIAŁO NIEDOSTĘPNE POD WODĄ."
        return False
    if data.gun_cooldown > 0:
        data.last_torpedo_message = f"DZIAŁO ŁADUJE: {data.gun_cooldown:.1f} s."
        return False
    if data.gun_ammo <= 0:
        data.last_torpedo_message = "BRAK AMUNICJI DO DZIAŁA."
        return False
    try:
        gun_bearing = float(data.gun_bearing_degrees)
        gun_elevation = float(data.gun_elevation_degrees)
        own_x = float(data.position_x_nm)
        own_y = float(data.position_y_nm)
        own_heading = float(data.heading_degrees)
    except (TypeError, ValueError, OverflowError):
        data.last_torpedo_message = "NIEPRAWIDŁOWE USTAWIENIE DZIAŁA LUB POZYCJI OKRĘTU."
        return False
    if not all(math.isfinite(value) for value in (gun_bearing, gun_elevation, own_x, own_y, own_heading)) or not 0.0 <= gun_elevation <= 45.0:
        data.last_torpedo_message = "NIEPRAWIDŁOWE USTAWIENIE DZIAŁA LUB POZYCJI OKRĘTU."
        return False
    target = next((item for item in data.sonar_contacts
                   if item.get("id") == data.selected_target_id
                   and item.get("detected") and not item.get("sunk")
                   and item.get("kind") in {"MERCHANT", "ESCORT"}), None)
    if target is None:
        data.last_torpedo_message = "DZIAŁO: wybierz wykryty cel nawodny (T)."
        return False
    try:
        target_x = float(target["x_nm"])
        target_y = float(target["y_nm"])
    except (KeyError, TypeError, ValueError, OverflowError):
        data.last_torpedo_message = "DZIAŁO: NIEPRAWIDŁOWE DANE POZYCJI CELU."
        return False
    if not math.isfinite(target_x) or not math.isfinite(target_y):
        data.last_torpedo_message = "DZIAŁO: NIEPRAWIDŁOWE DANE POZYCJI CELU."
        return False
    distance = math.hypot(target_x - own_x, target_y - own_y)
    if distance > 1.5:
        data.last_torpedo_message = f"CEL POZA ZASIĘGIEM DZIAŁA: {distance:.1f} Mm."
        return False
    target_bearing = math.degrees(math.atan2(
        -(target_y - own_y),
        target_x - own_x,
    )) % 360.0
    relative_bearing = (target_bearing - own_heading + 180.0) % 360.0 - 180.0
    if abs(relative_bearing) > 160.0:
        data.last_torpedo_message = "CEL POZA SEKTROREM OBROTU DZIAŁA."
        return False
    aim_error = (relative_bearing - float(data.gun_bearing_degrees) + 180.0) % 360.0 - 180.0
    if abs(aim_error) > 8.0:
        data.last_torpedo_message = f"NAPROWADŹ DZIAŁO: BŁĄD {aim_error:+.1f}°."
        return False
    max_range = 0.8 + 0.7 * gun_elevation / 45.0
    if distance > max_range:
        data.last_torpedo_message = f"CEL POZA ZASIĘGIEM PRZY TYM PODNIESIENIU LUFY: {distance:.1f} Mm."
        return False
    try:
        target_hull = float(target.get("hull_percent", 100.0))
    except (TypeError, ValueError, OverflowError):
        data.last_torpedo_message = "DZIAŁO: NIEPRAWIDŁOWY STAN KADŁUBA CELU."
        return False
    if not math.isfinite(target_hull) or not 0.0 <= target_hull <= 100.0:
        data.last_torpedo_message = "DZIAŁO: NIEPRAWIDŁOWY STAN KADŁUBA CELU."
        return False
    data.gun_ammo -= 1
    data.gun_cooldown = 8.0
    target["hull_percent"] = max(0.0, target_hull - 30.0)
    if target["hull_percent"] <= 0:
        sink_contact(data, target)
        data.last_torpedo_message = f"DZIAŁO: {target['id']} zniszczony."
    else:
        data.last_torpedo_message = f"DZIAŁO: trafienie {target['id']}, kadłub {target['hull_percent']:.0f}%."
    data.combat_events.append({
        "kind": "GUN_HIT",
        "x_nm": float(target["x_nm"]),
        "y_nm": float(target["y_nm"]),
        "target_id": target["id"],
        "sunk": bool(target.get("sunk")),
    })
    return True
