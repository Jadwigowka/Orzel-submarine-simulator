"""Walidowany, wersjonowany zapis kampanii w formacie JSON."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

from game_core import GameData, SHIPS, DEFAULT_INTERIOR_SYSTEMS
from historical_data import commander_matches_boat

SAVE_VERSION = 1
# Zapis leży obok gry, niezależnie od katalogu, z którego ją uruchomiono.
DEFAULT_SAVE_PATH = Path(__file__).resolve().parent / "saves" / "autosave.json"
MAX_CAPTAIN_LENGTH = 80
MAX_ROUTE_POINTS = 200
ALLOWED_DIFFICULTIES = {"Easy", "Normal", "Hard"}


class SaveError(ValueError):
    """Nieprawidłowy lub nieobsługiwany plik zapisu."""


def _finite_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SaveError(f"Nieprawidłowe pole: {field}")
    try:
        result = float(value)
    except OverflowError as exc:
        raise SaveError(f"Nieprawidłowa wartość liczbowa: {field}") from exc
    if not math.isfinite(result):
        raise SaveError(f"Nieprawidłowa wartość liczbowa: {field}")
    return result


def _without_non_finite(value: Any) -> Any:
    """Usuwa NaN i nieskończoności, które json.loads akceptuje w starych plikach."""
    if isinstance(value, dict):
        return {str(key): _without_non_finite(item) for key, item in value.items()
                if not (isinstance(item, float) and not math.isfinite(item))}
    if isinstance(value, list):
        return [_without_non_finite(item) for item in value
                if not (isinstance(item, float) and not math.isfinite(item))]
    return value


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _clean_campaign_state(raw: dict) -> dict:
    """Odrzuca uszkodzone fragmenty kampanii; brakujące pola uzupełniają moduły gry."""
    state = _without_non_finite(raw)
    for key in ("world", "calendar", "supplies", "maintenance", "ship_inventory"):
        if key in state and not isinstance(state[key], dict):
            del state[key]

    if "tdc_mode" in state and state["tdc_mode"] not in {"AUTO", "MANUAL"}:
        del state["tdc_mode"]
    manual_tdc = state.get("tdc_manual")
    if manual_tdc is not None:
        required_manual = ("target_id", "bearing_degrees", "range_nm", "course_degrees", "speed_knots")
        valid_manual = (
            isinstance(manual_tdc, dict)
            and isinstance(manual_tdc.get("target_id"), str)
            and bool(manual_tdc.get("target_id"))
            and all(_is_number(manual_tdc.get(field)) for field in required_manual[1:])
            and _is_number(manual_tdc.get("age_seconds", 0.0))
            and _is_number(manual_tdc.get("own_x_nm", 0.0))
            and _is_number(manual_tdc.get("own_y_nm", 0.0))
        )
        if valid_manual:
            valid_manual = (
                0.0 <= manual_tdc["bearing_degrees"] < 360.0
                and manual_tdc["range_nm"] > 0.0
                and 0.0 <= manual_tdc["course_degrees"] < 360.0
                and 0.0 <= manual_tdc["speed_knots"] <= 50.0
                and manual_tdc.get("age_seconds", 0.0) >= 0.0
            )
        if not valid_manual:
            state.pop("tdc_manual", None)

    world = state.get("world")
    if world is not None:
        texts = {"weather", "day_phase", "active_watch"}
        for key in list(world):
            if key == "journal":
                valid = isinstance(world[key], list)
            elif key in texts:
                valid = isinstance(world[key], str)
            else:
                valid = _is_number(world[key])
            if not valid:
                del world[key]
        world["journal"] = [entry for entry in world.get("journal", [])
                            if isinstance(entry, dict) and _is_number(entry.get("minute", 0))]

    route = state.get("navigation_route", [])
    route = [point for point in route if isinstance(point, dict)
             and _is_number(point.get("latitude")) and _is_number(point.get("longitude"))
             and -90 <= point["latitude"] <= 90 and -180 <= point["longitude"] <= 180
             ] if isinstance(route, list) else []
    state["navigation_route"] = route[:MAX_ROUTE_POINTS]
    index = state.get("navigation_route_index", 0)
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < max(1, len(route)):
        index = 0
    state["navigation_route_index"] = index

    mines = state.get("minefields", [])
    state["minefields"] = [mine for mine in mines if isinstance(mine, dict)
                           and _is_number(mine.get("x_nm")) and _is_number(mine.get("y_nm"))
                           and _is_number(mine.get("age_seconds", 0))
                           ] if isinstance(mines, list) else []
    for key in ("area_x_nm", "area_y_nm"):
        if key in state and not _is_number(state[key]):
            del state[key]
    for key in ("mine_inventory", "mines_laid"):
        if key in state:
            if _is_number(state[key]):
                state[key] = max(0, int(state[key]))
            else:
                del state[key]
    reports = state.get("intel_reports", [])
    state["intel_reports"] = [item for item in reports if isinstance(item, dict)
                              and _is_number(item.get("x_nm")) and _is_number(item.get("y_nm"))
                              and _is_number(item.get("minute")) and isinstance(item.get("text"), str)
                              ] if isinstance(reports, list) else []
    history = state.get("mission_history", [])
    state["mission_history"] = [item for item in history if isinstance(item, dict)
                                ] if isinstance(history, list) else []

    # Ręczne TDC jest opcjonalnym fragmentem kampanii. Usuwamy uszkodzone
    # dane ze starszych/edytowanych zapisów zamiast dopuścić do crasha przy strzale.
    manual = state.get("tdc_manual")
    if manual is not None:
        required = ("target_id", "bearing_degrees", "range_nm", "course_degrees", "speed_knots")
        valid = isinstance(manual, dict) and isinstance(manual.get("target_id"), str) and bool(manual["target_id"])
        if valid:
            valid = all(_is_number(manual.get(key)) for key in required[1:])
        if valid:
            bearing = float(manual["bearing_degrees"])
            distance = float(manual["range_nm"])
            course = float(manual["course_degrees"])
            speed = float(manual["speed_knots"])
            age = manual.get("age_seconds", 0.0)
            valid = (
                all(math.isfinite(value) for value in (bearing, distance, course, speed))
                and 0.0 <= bearing < 360.0 and distance > 0.0
                and 0.0 <= course < 360.0 and 0.0 <= speed <= 50.0
                and _is_number(age) and math.isfinite(float(age)) and float(age) >= 0.0
            )
        if valid:
            for key in ("own_x_nm", "own_y_nm"):
                if key in manual and (not _is_number(manual[key]) or not math.isfinite(float(manual[key]))):
                    valid = False
                    break
        if not valid:
            state.pop("tdc_manual", None)

    if state.get("tdc_mode") not in (None, "AUTO", "MANUAL"):
        state["tdc_mode"] = "AUTO"
    return state


def to_dict(data: GameData) -> dict[str, Any]:
    ship_key = next((key for key, spec in SHIPS.items() if spec.name == data.boat), None)
    if ship_key is None:
        raise SaveError("Nie można zapisać kampanii bez wybranego okrętu.")
    return {
        "version": SAVE_VERSION,
        "ship": ship_key,
        "captain": data.captain,
        "starting_port": data.starting_port,
        "current_port": data.current_port or data.starting_port or "Gdynia",
        "world_latitude": data.world_latitude,
        "world_longitude": data.world_longitude,
        "world_waypoint_port": data.world_waypoint_port,
        "gun_ammo": int(data.gun_ammo),
        "gun_cooldown": float(data.gun_cooldown),
        "difficulty": data.difficulty,
        "money": int(data.money),
        "crew": data.crew,
        "campaign_state": getattr(data, "campaign_state", {}),
        "depth": float(data.depth),
        "torpedoes": int(data.torpedos_in_magazine),
        "position_x_nm": float(data.position_x_nm),
        "position_y_nm": float(data.position_y_nm),
        "heading_degrees": float(data.heading_degrees),
        "game_minutes": float(data.game_minutes),
        "speed_level": int(data.speed_level),
        "reverse_gear": bool(getattr(data, "reverse_gear", False)),
        "waypoint_x_nm": data.waypoint_x_nm,
        "waypoint_y_nm": data.waypoint_y_nm,
        "autopilot": bool(data.autopilot),
        "interior_systems": data.interior_systems,
        "fuel_percent": float(data.fuel_percent),
        "battery_percent": float(data.battery_percent),
        "oxygen_percent": float(data.oxygen_percent),
        "hull_integrity": float(data.hull_integrity),
        "flooding_percent": float(data.flooding_percent),
        "crew_morale": float(data.crew_morale),
        "ballast_level": float(data.ballast_level),
        "ballast_forward": float(data.ballast_forward),
        "ballast_aft": float(data.ballast_aft),
        "ballast_forward_target": float(data.ballast_forward_target),
        "ballast_aft_target": float(data.ballast_aft_target),
        "ballast_fast_dive": bool(data.ballast_fast_dive),
        "ballast_emergency_blow": bool(data.ballast_emergency_blow),
        "compressed_air_percent": float(data.compressed_air_percent),
        "electric_motor": bool(data.electric_motor),
        "sonar_mode": data.sonar_mode,
        "sonar_contacts": data.sonar_contacts,
        "selected_target_id": data.selected_target_id,
        "active_torpedoes": data.active_torpedoes,
    }


def from_dict(payload: Any) -> GameData:
    if not isinstance(payload, dict):
        raise SaveError("Plik zapisu musi zawierać obiekt JSON.")
    version = payload.get("version")
    if isinstance(version, bool) or version != SAVE_VERSION:
        raise SaveError("Nieobsługiwana wersja zapisu.")
    ship_key = payload.get("ship")
    if not isinstance(ship_key, str) or ship_key not in SHIPS:
        raise SaveError("Zapis wskazuje nieznany okręt.")

    data = GameData()
    data.set_boat(ship_key)
    captain = payload.get("captain")
    port = payload.get("starting_port")
    difficulty = payload.get("difficulty", "Normal")
    if captain is not None and (not isinstance(captain, str) or len(captain) > MAX_CAPTAIN_LENGTH):
        raise SaveError("Nieprawidłowe nazwisko kapitana.")
    if captain is not None and not commander_matches_boat(captain, SHIPS[ship_key].name):
        raise SaveError("Historyczny dowódca nie pasuje do wybranego okrętu.")
    if port is not None and (not isinstance(port, str) or len(port) > 80):
        raise SaveError("Nieprawidłowy port startowy.")
    if not isinstance(difficulty, str) or difficulty not in ALLOWED_DIFFICULTIES:
        raise SaveError("Nieprawidłowy poziom trudności.")

    crew = payload.get("crew", {})
    if not isinstance(crew, dict):
        raise SaveError("Nieprawidłowe dane załogi.")
    systems = payload.get("interior_systems", DEFAULT_INTERIOR_SYSTEMS)
    if not isinstance(systems, dict):
        raise SaveError("Nieprawidłowe stany systemów okrętu.")
    allowed_systems = {
        "navigation": {"GOTOWA", "WYŁĄCZONA"},
        "periscope": {"PODNIESIONY", "SCHOWANY"},
        "engines": {"PRACUJĄ", "ZATRZYMANE"},
        "radio": {"WŁĄCZONE", "WYŁĄCZONE"},
        "torpedoes": {"UZBROJONE", "ZABEZPIECZONE"},
    }
    clean_systems = DEFAULT_INTERIOR_SYSTEMS.copy()
    for key, value in systems.items():
        if key not in allowed_systems or not isinstance(value, str) or value not in allowed_systems[key]:
            raise SaveError(f"Nieprawidłowy stan systemu: {key}")
        clean_systems[key] = value

    money = payload.get("money", 4000)
    torpedoes = payload.get("torpedoes", data.max_torpedo_in_magazine)
    speed_level = payload.get("speed_level", 0)
    if isinstance(money, bool) or not isinstance(money, int) or money < 0:
        raise SaveError("Nieprawidłowy stan konta.")
    if isinstance(torpedoes, bool) or not isinstance(torpedoes, int):
        raise SaveError("Nieprawidłowa liczba torped.")
    if not 0 <= torpedoes <= data.max_torpedo_in_magazine:
        raise SaveError("Liczba torped wykracza poza pojemność magazynu.")
    if isinstance(speed_level, bool) or not isinstance(speed_level, int) or not 0 <= speed_level <= 4:
        raise SaveError("Nieprawidłowa nastawa silników.")

    data.captain = captain
    data.starting_port = port
    data.difficulty = difficulty
    data.money = money
    data.crew = _without_non_finite(crew)
    campaign_state = payload.get("campaign_state", {})
    if not isinstance(campaign_state, dict):
        raise SaveError("Nieprawidłowy stan kampanii.")
    # Pusty stan oznacza zapis sprzed systemu kampanii i musi pozostać pusty:
    # po tym GameView rozpoznaje starszą kampanię.
    data.campaign_state = _clean_campaign_state(campaign_state) if campaign_state else {}
    data.depth = max(0.0, _finite_number(payload.get("depth", 0), "depth"))
    data.torpedos_in_magazine = torpedoes
    from world_map import PORTS
    current_port = payload.get("current_port", port or "Gdynia")
    if not isinstance(current_port, str) or current_port not in PORTS:
        raise SaveError("Nieznany bieżący port.")
    data.current_port = current_port
    latitude = payload.get("world_latitude")
    longitude = payload.get("world_longitude")
    if latitude is None or longitude is None:
        data.world_latitude, data.world_longitude = PORTS[current_port][:2]
    else:
        data.world_latitude = _finite_number(latitude, "world_latitude")
        data.world_longitude = _finite_number(longitude, "world_longitude")
        if not -90 <= data.world_latitude <= 90 or not -180 <= data.world_longitude <= 180:
            raise SaveError("Współrzędne geograficzne poza zakresem.")
    waypoint_port = payload.get("world_waypoint_port")
    if waypoint_port is not None and (not isinstance(waypoint_port, str) or waypoint_port not in PORTS):
        raise SaveError("Nieznany port docelowy.")
    data.world_waypoint_port = waypoint_port
    gun_ammo = payload.get("gun_ammo", 30)
    if isinstance(gun_ammo, bool) or not isinstance(gun_ammo, int) or not 0 <= gun_ammo <= 500:
        raise SaveError("Nieprawidłowy zapas amunicji działa.")
    data.gun_ammo = gun_ammo
    data.gun_cooldown = max(0.0, _finite_number(payload.get("gun_cooldown", 0), "gun_cooldown"))
    data.position_x_nm = _finite_number(payload.get("position_x_nm", 0), "position_x_nm")
    data.position_y_nm = _finite_number(payload.get("position_y_nm", 0), "position_y_nm")
    data.heading_degrees = _finite_number(payload.get("heading_degrees", 0), "heading_degrees") % 360.0
    data.game_minutes = max(0.0, _finite_number(payload.get("game_minutes", 0), "game_minutes"))
    data.speed_level = speed_level
    reverse_gear = payload.get("reverse_gear", False)
    if not isinstance(reverse_gear, bool):
        raise SaveError("Nieprawidłowy bieg napędu.")
    data.reverse_gear = reverse_gear
    waypoint_x = payload.get("waypoint_x_nm")
    waypoint_y = payload.get("waypoint_y_nm")
    if (waypoint_x is None) != (waypoint_y is None):
        raise SaveError("Punkt trasy musi zawierać obie współrzędne.")
    if waypoint_x is not None:
        data.waypoint_x_nm = _finite_number(waypoint_x, "waypoint_x_nm")
        data.waypoint_y_nm = _finite_number(waypoint_y, "waypoint_y_nm")
    autopilot = payload.get("autopilot", False)
    if not isinstance(autopilot, bool):
        raise SaveError("Nieprawidłowy stan autopilota.")
    data.autopilot = autopilot and (
        data.waypoint_x_nm is not None or data.world_waypoint_port is not None
        or bool(data.campaign_state.get("navigation_route"))
    )
    data.interior_systems = clean_systems
    for field in ("fuel_percent", "battery_percent", "oxygen_percent",
                  "hull_integrity", "flooding_percent", "crew_morale"):
        default = 0 if field == "flooding_percent" else 100
        value = _finite_number(payload.get(field, default), field)
        if not 0 <= value <= 100:
            raise SaveError(f"Pole {field} musi mieścić się w zakresie 0–100.")
        setattr(data, field, value)
    actual_fields = ("ballast_forward", "ballast_aft")
    target_fields = ("ballast_forward_target", "ballast_aft_target")
    has_actual = [field in payload for field in actual_fields]
    has_targets = [field in payload for field in target_fields]
    if any(has_actual) and not all(has_actual):
        raise SaveError("Zapis aktualnych poziomów zbiorników jest niekompletny.")
    if any(has_targets) and not all(has_targets):
        raise SaveError("Zapis nastaw zbiorników jest niekompletny.")
    if any(has_targets) and not all(has_actual):
        raise SaveError("Zapis zawiera nastawy zbiorników bez aktualnych poziomów.")
    if all(has_actual):
        for field in actual_fields:
            value = _finite_number(payload[field], field)
            if not 0 <= value <= 100:
                raise SaveError(f"Pole {field} musi mieścić się w zakresie 0–100.")
            setattr(data, field, value)
        if all(has_targets):
            for field in target_fields:
                value = _finite_number(payload[field], field)
                if not 0 <= value <= 100:
                    raise SaveError(f"Pole {field} musi mieścić się w zakresie 0–100.")
                setattr(data, field, value)
        else:
            # Zgodność z pośrednim formatem: dwa rzeczywiste poziomy bez nastaw.
            data.ballast_forward_target = data.ballast_forward
            data.ballast_aft_target = data.ballast_aft
    else:
        # Migracja starego formatu: poziom docelowy staje się poziomem początkowym.
        legacy_level = _finite_number(payload.get("ballast_level", 0.0), "ballast_level")
        if not 0 <= legacy_level <= 100:
            raise SaveError("Pole ballast_level musi mieścić się w zakresie 0–100.")
        data.ballast_forward = legacy_level
        data.ballast_aft = legacy_level
        data.ballast_level = legacy_level
    for field in ("ballast_fast_dive", "ballast_emergency_blow"):
        value = payload.get(field, False)
        if not isinstance(value, bool):
            raise SaveError(f"Pole {field} musi być wartością logiczną.")
        setattr(data, field, value)
    air = _finite_number(payload.get("compressed_air_percent", 100.0), "compressed_air_percent")
    if not 0 <= air <= 100:
        raise SaveError("Pole compressed_air_percent musi mieścić się w zakresie 0–100.")
    data.compressed_air_percent = air
    if data.ballast_fast_dive and data.ballast_emergency_blow:
        raise SaveError("Nie można jednocześnie wykonywać szybkiego zanurzenia i awaryjnego przedmuchu.")
    electric_motor = payload.get("electric_motor", False)
    if not isinstance(electric_motor, bool):
        raise SaveError("Nieprawidłowy tryb napędu.")
    data.electric_motor = electric_motor
    sonar_mode = payload.get("sonar_mode", "OFF")
    if not isinstance(sonar_mode, str) or sonar_mode not in {"OFF", "PASSIVE"}:
        raise SaveError("Nieprawidłowy tryb sonaru.")
    data.sonar_mode = sonar_mode
    contacts = payload.get("sonar_contacts", [])
    if not isinstance(contacts, list) or len(contacts) > 50:
        raise SaveError("Nieprawidłowa lista kontaktów sonarowych.")
    clean_contacts = []
    for index, contact in enumerate(contacts):
        if not isinstance(contact, dict):
            raise SaveError(f"Nieprawidłowy kontakt sonarowy: {index}.")
        contact_id = contact.get("id")
        name = contact.get("name")
        kind = contact.get("kind")
        if not isinstance(contact_id, str) or len(contact_id) > 20:
            raise SaveError("Nieprawidłowy identyfikator kontaktu.")
        if not isinstance(name, str) or len(name) > 80:
            raise SaveError("Nieprawidłowa nazwa kontaktu.")
        if not isinstance(kind, str) or kind not in {"MERCHANT", "ESCORT"}:
            raise SaveError("Nieprawidłowy typ kontaktu.")
        clean = {"id": contact_id, "name": name, "kind": kind}
        for field in ("x_nm", "y_nm", "course", "speed", "noise", "confidence"):
            value = _finite_number(contact.get(field), f"sonar_contacts.{field}")
            if field == "speed" and not 0 <= value <= 40:
                raise SaveError("Nieprawidłowa prędkość kontaktu.")
            if field == "noise" and not 0 <= value <= 10:
                raise SaveError("Nieprawidłowy poziom hałasu kontaktu.")
            if field == "confidence" and not 0 <= value <= 100:
                raise SaveError("Nieprawidłowa pewność kontaktu.")
            clean[field] = value % 360.0 if field == "course" else value
        detected = contact.get("detected", False)
        if not isinstance(detected, bool):
            raise SaveError("Nieprawidłowy stan wykrycia kontaktu.")
        clean["detected"] = detected
        hull_percent = _finite_number(contact.get("hull_percent", 100), "sonar_contacts.hull_percent")
        if not 0 <= hull_percent <= 100:
            raise SaveError("Nieprawidłowy stan kadłuba kontaktu.")
        sunk = contact.get("sunk", False)
        if not isinstance(sunk, bool):
            raise SaveError("Nieprawidłowy stan zatopienia kontaktu.")
        clean["identified"] = contact.get("identified") is True
        clean["discovered"] = contact.get("discovered") is True or detected
        report_numeric = (
            "report_bearing_degrees", "report_range_nm", "report_course_degrees",
            "report_speed_knots", "report_age_seconds", "report_confidence",
            "report_own_x_nm", "report_own_y_nm",
            "report_previous_x_nm", "report_previous_y_nm",
        )
        for field in report_numeric:
            if field not in contact:
                continue
            value = _finite_number(contact[field], "sonar_contacts." + field)
            if field in {"report_bearing_degrees", "report_course_degrees"}:
                value %= 360.0
            elif field in {"report_range_nm", "report_age_seconds"} and value < 0:
                raise SaveError(f"Nieprawidłowe pole raportu: {field}")
            elif field == "report_confidence" and not 0 <= value <= 100:
                raise SaveError("Nieprawidłowa pewność raportu kontaktu.")
            elif field == "report_speed_knots" and not 0 <= value <= 50:
                raise SaveError("Nieprawidłowa prędkość raportu kontaktu.")
            clean[field] = value
        if "report_velocity_known" in contact:
            if not isinstance(contact["report_velocity_known"], bool):
                raise SaveError("Nieprawidłowy stan estymacji prędkości kontaktu.")
            clean["report_velocity_known"] = contact["report_velocity_known"]
        for field in ("range_nm", "bearing"):
            if field in contact:
                clean[field] = max(0.0, _finite_number(contact[field], f"sonar_contacts.{field}"))
        for field in ("alert_seconds", "cooldown_seconds", "sunk_seconds", "patrol_speed",
                      "last_x_nm", "last_y_nm"):
            if field in contact:
                value = _finite_number(contact[field], f"sonar_contacts.{field}")
                if not field.startswith("last_") and not 0 <= value <= 600:
                    raise SaveError(f"Nieprawidłowe pole kontaktu: {field}")
                clean[field] = value
        clean["hull_percent"] = hull_percent
        clean["sunk"] = sunk
        clean_contacts.append(clean)
    data.sonar_contacts = clean_contacts
    selected_target_id = payload.get("selected_target_id")
    if selected_target_id is not None and (
        not isinstance(selected_target_id, str)
        or selected_target_id not in {item["id"] for item in clean_contacts}
    ):
        raise SaveError("Nieprawidłowy wybrany cel.")
    data.selected_target_id = selected_target_id
    torpedoes_in_water = payload.get("active_torpedoes", [])
    if not isinstance(torpedoes_in_water, list) or len(torpedoes_in_water) > 20:
        raise SaveError("Nieprawidłowa lista wystrzelonych torped.")
    clean_torpedoes = []
    for torpedo in torpedoes_in_water:
        if not isinstance(torpedo, dict):
            raise SaveError("Nieprawidłowe dane wystrzelonej torpedy.")
        target_id = torpedo.get("target_id")
        launcher = torpedo.get("launcher")
        if not isinstance(target_id, str) or target_id not in {item["id"] for item in clean_contacts}:
            raise SaveError("Torpeda wskazuje nieznany cel.")
        if not isinstance(launcher, str) or launcher not in {"DZIÓB", "RUFA"}:
            raise SaveError("Nieprawidłowa wyrzutnia torpedy.")
        clean_torpedo = {"target_id": target_id, "launcher": launcher}
        for field in ("x_nm", "y_nm", "course", "speed", "remaining_seconds"):
            value = _finite_number(torpedo.get(field), "active_torpedoes." + field)
            if field == "speed" and not 0 < value <= 80:
                raise SaveError("Nieprawidłowa prędkość torpedy.")
            if field == "remaining_seconds" and not 0 < value <= 1200:
                raise SaveError("Nieprawidłowy czas biegu torpedy.")
            clean_torpedo[field] = value % 360.0 if field == "course" else value
        clean_torpedoes.append(clean_torpedo)
    data.active_torpedoes = clean_torpedoes
    if data.interior_systems["engines"] != "PRACUJĄ":
        data.speed_level = 0
        data.autopilot = False
    return data


def save_game(data: GameData, path: str | Path = DEFAULT_SAVE_PATH) -> Path:
    destination = Path(path)
    state = to_dict(data)
    # Nie nadpisujemy dobrego zapisu stanem, którego nie da się później wczytać.
    from_dict(state)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(state, ensure_ascii=False, indent=2)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    try:
        temporary.write_text(payload, encoding="utf-8")
        os.replace(temporary, destination)
    except OSError:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return destination


def load_game(path: str | Path = DEFAULT_SAVE_PATH) -> GameData:
    source = Path(path)
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SaveError("Nie znaleziono pliku zapisu.") from exc
    except (OSError, ValueError) as exc:
        raise SaveError(f"Nie można odczytać zapisu: {exc}") from exc
    return from_dict(payload)
