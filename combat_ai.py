"""Zachowanie jednostek przeciwnika, port i cele misji demonstracyjnej (bez Arcade)."""
from __future__ import annotations

import math
from typing import Final

from game_core import GameData, apply_damage
from world_simulation import PORT_SAFE_ZONE_NM, log_event
from world_map import course_clear_of_land, within_port_safe_zone
from damage_model import compartment_for_contact

PORT_RADIUS_NM: Final = 0.5
GUN_RANGE_NM: Final = 1.5
DEPTH_CHARGE_RANGE_NM: Final = 0.15
ALERT_SECONDS: Final = 300.0
TORPEDO_PRICE: Final = 100
REPAIR_PRICE: Final = 10
DIFFICULTY: Final = {"Easy": 0.6, "Normal": 1.0, "Hard": 1.5}


def port_distance(data: GameData) -> float:
    """Port macierzysty leży w początku układu współrzędnych."""
    return math.hypot(data.position_x_nm, data.position_y_nm)


def detection_range(data: GameData) -> float:
    """Z jakiej odległości [Mm] eskorta może teraz wykryć okręt gracza."""
    if within_port_safe_zone(data, PORT_SAFE_ZONE_NM):
        return 0.0
    if data.depth <= 1.0:
        result = 5.0
    else:
        result = 0.15 + 0.2 * data.speed_level
        if data.depth > 60.0:
            result *= 0.7
    if data.self_detectable_timer > 0:
        result = max(result, 10.0)
    return result * (0.8 + 0.2 * DIFFICULTY.get(data.difficulty, 1.0))


def is_hunted(data: GameData) -> bool:
    return any(item["kind"] == "ESCORT" and not item.get("sunk") and item.get("alert_seconds", 0) > 0
               for item in data.sonar_contacts)


def _course_to(dx: float, dy: float) -> float:
    return math.degrees(math.atan2(-dy, dx)) % 360.0


def _steer(contact: dict, desired: float, delta_time: float, rate: float = 4.0) -> None:
    error = (desired - contact["course"] + 180.0) % 360.0 - 180.0
    limit = rate * delta_time
    contact["course"] = (contact["course"] + max(-limit, min(limit, error))) % 360.0


def _attack(data: GameData, contact: dict, distance: float) -> None:
    factor = DIFFICULTY.get(data.difficulty, 1.0)
    if data.depth <= 1.0 and distance <= GUN_RANGE_NM:
        hull, kind = 5.0 * (1.0 - 0.5 * distance / GUN_RANGE_NM), "SHELL"
        contact["cooldown_seconds"] = 8.0
        message = "OSTRZAŁ ARTYLERYJSKI"
    elif data.depth > 1.0 and distance <= DEPTH_CHARGE_RANGE_NM:
        hull, kind = 14.0 * (1.0 - 0.6 * distance / DEPTH_CHARGE_RANGE_NM), "DEPTH_CHARGE"
        # Wybuchy bomb na pewien czas zagłuszają hydrofony eskorty.
        contact["cooldown_seconds"] = 45.0
        message = "BOMBY GŁĘBINOWE"
    else:
        return
    apply_damage(data, hull=hull * factor, flooding=hull * factor * 0.6,
                 compartment=compartment_for_contact(data, contact))
    data.last_system_warning = f"{message} — {contact['id']}"
    data.combat_events.append({"kind": kind, "x_nm": data.position_x_nm, "y_nm": data.position_y_nm})


def _avoid_land(data: GameData, contact: dict, delta_time: float) -> bool:
    """Skręca jednostkę od brzegu; ma pierwszeństwo przed patrolem i pościgiem."""
    if data.world_latitude is None:
        return False
    contact["land_check"] = contact.get("land_check", 0.0) - delta_time
    if contact["land_check"] <= 0.0:
        contact["land_check"] = 5.0
        contact["clear_course"] = course_clear_of_land(data, contact)
    hold = contact["land_hold"] = max(0.0, contact.get("land_hold", 0.0) - delta_time)
    if contact.get("clear_course") is None:
        return hold > 0.0  # po zwrocie chwilę trzyma kurs, by nie wracać od razu ku brzegowi
    contact["land_hold"] = 60.0
    if contact["clear_course"] < 0:
        contact["speed"] = 0.0  # zamknięta zatoka: jednostka kotwiczy
        return True
    _steer(contact, contact["clear_course"], delta_time)
    return True


def advance_enemies(data: GameData, delta_time: float) -> None:
    """Eskorty tropią i atakują okręt, a statki handlowe uciekają."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("Czas symulacji przeciwnika musi być nieujemny i skończony")
    reach = detection_range(data)
    # Środek akwenu; przesuwa się tylko, gdy zmienia się port odniesienia.
    area_x = float(data.campaign_state.get("area_x_nm", 0.0))
    area_y = float(data.campaign_state.get("area_y_nm", 0.0))
    for contact in data.sonar_contacts:
        if contact.get("sunk"):
            contact["sunk_seconds"] = min(600.0, contact.get("sunk_seconds", 0.0) + delta_time)
            continue
        contact.setdefault("patrol_speed", contact["speed"])
        cooldown = contact["cooldown_seconds"] = max(0.0, contact.get("cooldown_seconds", 0.0) - delta_time)
        alert = max(0.0, contact.get("alert_seconds", 0.0) - delta_time)
        dx = data.position_x_nm - contact["x_nm"]
        dy = data.position_y_nm - contact["y_nm"]
        distance = math.hypot(dx, dy)
        escort = contact["kind"] == "ESCORT"
        deafened = data.depth > 1.0 and cooldown > 0
        # Statek handlowy widzi tylko wynurzony okręt, i to z mniejszej odległości.
        seen = distance <= reach and not deafened if escort else (
            data.depth <= 1.0 and reach > 0 and distance <= 2.0)
        if seen:
            alert = ALERT_SECONDS
            contact["last_x_nm"], contact["last_y_nm"] = data.position_x_nm, data.position_y_nm
        contact["alert_seconds"] = alert

        if alert <= 0:
            contact["speed"] = contact["patrol_speed"]
            # Na skraju akwenu jednostka zawraca ku jego środkowi.
            if _avoid_land(data, contact, delta_time):
                continue
            off_x, off_y = contact["x_nm"] - area_x, contact["y_nm"] - area_y
            if abs(off_x) > 45.0 or abs(off_y) > 21.0:
                _steer(contact, _course_to(-off_x, -off_y), delta_time)
            continue
        to_x = contact.get("last_x_nm", contact["x_nm"]) - contact["x_nm"]
        to_y = contact.get("last_y_nm", contact["y_nm"]) - contact["y_nm"]
        if not escort:
            contact["speed"] = max(10.0, contact["patrol_speed"])
            if not _avoid_land(data, contact, delta_time):
                _steer(contact, _course_to(-to_x, -to_y), delta_time, 2.0)
            continue
        if seen or math.hypot(to_x, to_y) > 0.2:
            contact["speed"] = 18.0
            if not _avoid_land(data, contact, delta_time):
                _steer(contact, _course_to(to_x, to_y), delta_time)
        else:
            contact["speed"] = 12.0
            contact["course"] = (contact["course"] + 1.5 * delta_time) % 360.0
        if seen and cooldown <= 0:
            _attack(data, contact, distance)


def log_combat_event(data: GameData, event: dict) -> None:
    """Wpis w dzienniku: kto, czym i z jakim skutkiem."""
    name, sunk = event.get("target_id", "cel"), event.get("sunk")
    weapon = {"TORPEDO_HIT": "Torpeda", "GUN_HIT": "Działo pokładowe", "MINE_HIT": "Mina"}.get(event.get("kind"))
    if weapon:
        log_event(data, f"{weapon}: {name} {'zatopiony' if sunk else 'trafiony'}.", "WALKA")
    elif event.get("kind") == "SHELL":
        log_event(data, f"Ostrzał artyleryjski eskorty. Kadłub: {data.hull_integrity:.0f}%.", "USZKODZENIA")
    elif event.get("kind") == "DEPTH_CHARGE":
        log_event(data, f"Bomby głębinowe w pobliżu okrętu. Kadłub: {data.hull_integrity:.0f}%.", "USZKODZENIA")


def merchants_left(data: GameData) -> int:
    return sum(1 for item in data.sonar_contacts if item["kind"] == "MERCHANT" and not item.get("sunk"))


def contacts_discovered(data: GameData) -> int:
    """Kontakty wykryte kiedykolwiek w tej misji; do portu wraca się już bez kontaktu."""
    return sum(1 for item in data.sonar_contacts if item.get("discovered") or item.get("detected"))


def patrol_elapsed_seconds(data: GameData) -> float:
    """Czas patrolu liczony od wypłynięcia, na podstawie kampanijnego czasu na morzu."""
    state = getattr(data, "campaign_state", {})
    try:
        sea_seconds = float(state.get("sea_seconds", 0.0))
        start_seconds = float(state.get("patrol_start_sea_seconds", sea_seconds))
    except (TypeError, ValueError, OverflowError):
        return 0.0
    if not math.isfinite(sea_seconds) or not math.isfinite(start_seconds):
        return 0.0
    return max(0.0, sea_seconds - start_seconds)


def mission_status(data: GameData) -> str:
    """Zwraca ACTIVE, WON albo LOST dla aktualnego kontraktu kampanii."""
    if data.hull_integrity <= 0 or data.flooding_percent >= 100:
        return "LOST"
    state = getattr(data, "campaign_state", {})
    if not state.get("mission_selected", True):
        return "ACTIVE"
    mission_id = state.get("mission_id", "convoy")
    at_port = (
        data.depth <= 1.0
        and port_distance(data) <= PORT_RADIUS_NM
        and data.speed_level == 0
        and data.interior_systems.get("engines") == "ZATRZYMANE"
    )
    if mission_id == "patrol":
        if state.get("has_left_port") and patrol_elapsed_seconds(data) >= 180.0 * 60.0 and at_port:
            return "WON"
        return "ACTIVE"
    if mission_id == "recon":
        discovered = contacts_discovered(data)
        if state.get("has_left_port") and discovered >= 2 and at_port:
            return "WON"
        return "ACTIVE"
    if data.sonar_contacts and merchants_left(data) == 0 and at_port:
        return "WON"
    return "ACTIVE"


def objective_text(data: GameData) -> str:
    state = getattr(data, "campaign_state", {})
    if not state.get("mission_selected", True):
        return "CEL: wybierz rozkaz w bazie morskiej (B)"
    mission_id = state.get("mission_id", "convoy")
    distance = port_distance(data)
    if mission_id == "patrol":
        remaining = max(0, math.ceil((180.0 * 60.0 - patrol_elapsed_seconds(data)) / 60.0))
        if remaining > 0:
            return f"CEL: patroluj akwen ({remaining} min) — wróć do portu"
        return f"CEL: wróć do portu ({distance:.1f} Mm)"
    if mission_id == "recon":
        discovered = contacts_discovered(data)
        if discovered < 2:
            return f"CEL: rozpoznaj kontakty ({discovered}/2)"
        return f"CEL: wróć do portu ({distance:.1f} Mm)"
    left = merchants_left(data)
    if left:
        return f"CEL: zatop statki handlowe (pozostało: {left})"
    return f"CEL: wróć do portu ({distance:.1f} Mm)"


def service_in_port(data: GameData) -> bool:
    """Naprawa, paliwo i torpedy; płatne są naprawa kadłuba i torpedy."""
    if port_distance(data) > PORT_RADIUS_NM or data.depth > 1.0 or data.speed_level > 0:
        data.last_system_warning = "PORT: podejdź na 0,5 Mm, wynurz się i zatrzymaj (0)"
        return False
    repair = min(math.ceil(100.0 - data.hull_integrity), data.money // REPAIR_PRICE)
    data.money -= repair * REPAIR_PRICE
    data.hull_integrity = min(100.0, data.hull_integrity + repair)
    torpedoes = min(data.max_torpedo_in_magazine - data.torpedos_in_magazine, data.money // TORPEDO_PRICE)
    data.money -= torpedoes * TORPEDO_PRICE
    data.torpedos_in_magazine += torpedoes
    data.fuel_percent = data.battery_percent = data.oxygen_percent = 100.0
    data.flooding_percent = 0.0
    data.last_system_warning = f"PORT: naprawa +{repair}%, torpedy +{torpedoes}, zbiorniki pełne"
    return True
