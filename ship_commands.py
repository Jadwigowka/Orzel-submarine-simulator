"""Rozkazy wydawane okrętowi, niezależne od okna, klawiszy i widoku.

Klawiatura, stanowiska we wnętrzu i (w przyszłości) gracze sieciowi wydają te
same rozkazy przez execute(). Każdy zwraca (powodzenie, komunikat). Dzięki temu
stanowisko nie może robić czegoś innego niż skrót klawiszowy.
"""
from __future__ import annotations

from campaign_management import field_repair, treat_crew
from game_core import (GameData, fire_deck_gun, fire_torpedo, fire_torpedo_straight, intercept_solution, select_sonar_target, set_engine_state,
                       set_propulsion_mode, set_sonar_mode, trigger_active_sonar)
from mine_warfare import deploy_minefield
from world_map import PORTS
from ship_inventory import equip_vis, fire_vis, holster_weapon, reload_vis
from torpedo_system import (can_reload_torpedo, consume_torpedo_tube, flood_torpedo_tubes,
                             ready_torpedo, reload_torpedo, tube_status)
from torpedo_tdc import manual_tdc_solution, set_manual_tdc_data

DEPTH_STEP_METERS = 1.0


def _engines_running(data: GameData) -> bool:
    return data.interior_systems.get("engines") == "PRACUJĄ"


def _ballast_system_status(data: GameData) -> tuple[bool, str]:
    state = getattr(data, "campaign_state", {})
    maintenance = state.get("maintenance", {}) if isinstance(state, dict) else {}
    if not isinstance(maintenance, dict):
        maintenance = {}
    try:
        integrity = float(maintenance.get("Hydraulika", 100.0))
    except (TypeError, ValueError):
        integrity = 0.0
    if integrity <= 0.0:
        return False, "AWARIA HYDRAULIKI — sterowanie balastem niedostępne."
    diesel_power = (
        data.depth <= 1.0 and _engines_running(data)
        and not data.electric_motor and data.fuel_percent > 0.0
    )
    if data.battery_percent <= 0.0 and not diesel_power:
        return False, "BRAK ZASILANIA HYDRAULIKI — uruchom diesle na powierzchni lub naładuj akumulatory."
    return True, ""


def _engine_toggle(data, _):
    running = not _engines_running(data)
    set_engine_state(data, running)
    if not running:
        data.autopilot = False
    return True, "Silniki uruchomione." if running else "Silniki zatrzymane."


def _reverse_toggle(data, _):
    data.reverse_gear = not bool(getattr(data, "reverse_gear", False))
    data.speed_level = 0
    data.autopilot = False
    return True, "BIEG WSTECZNY — telegraf od zera." if data.reverse_gear else "BIEG NAPRZÓD — telegraf od zera."


def _propulsion_toggle(data, _):
    wanted = not data.electric_motor
    set_propulsion_mode(data, wanted)
    return data.electric_motor == wanted, data.last_system_warning


def _telegraph(data, level):
    level = max(0, min(4, int(level)))
    if level and not _engines_running(data):
        data.speed_level = 0
        return False, "SILNIKI ZATRZYMANE — uruchom je (G lub pulpit maszynowy)."
    data.speed_level = level
    return True, f"Telegraf maszynowy: {level}/4."


def _telegraph_step(data, step):
    return _telegraph(data, data.speed_level + int(step))


def _depth_step(data, step):
    # Zachowujemy stary rozkaz: równomierna zmiana obu zbiorników nie zmienia trymu.
    ready, reason = _ballast_system_status(data)
    if not ready:
        return False, reason
    from ballast_model import adjust_tank_target
    ballast_step = DEPTH_STEP_METERS / 2.0 * int(step)
    adjust_tank_target(data, "forward", ballast_step)
    adjust_tank_target(data, "aft", ballast_step)
    return True, f"Zadane zanurzenie: {data.ballast_level * 2:.0f} m (krok {DEPTH_STEP_METERS:.0f} m)."


def _ballast_tank_step(data, tank, step):
    ready, reason = _ballast_system_status(data)
    if not ready:
        return False, reason
    from ballast_model import adjust_tank_target
    if isinstance(step, bool) or not isinstance(step, int):
        return False, "Nastawa zbiornika musi być całkowitym krokiem."
    value = adjust_tank_target(data, tank, float(step))
    label = "dziobowego" if tank == "forward" else "rufowego"
    return True, f"Nastawa balastu zbiornika {label}: {value:.0f}%."


def _ballast_both_step(data, step):
    ready, reason = _ballast_system_status(data)
    if not ready:
        return False, reason
    from ballast_model import adjust_tank_target
    if isinstance(step, bool) or not isinstance(step, int):
        return False, "Nastawa zbiorników musi być całkowitym krokiem."
    forward = adjust_tank_target(data, "forward", float(step))
    aft = adjust_tank_target(data, "aft", float(step))
    return True, f"Obie nastawy balastu: dziób {forward:.0f}%, rufa {aft:.0f}%."


def _ballast_hold(data, _):
    data.ballast_forward_target = data.ballast_forward
    data.ballast_aft_target = data.ballast_aft
    data.ballast_fast_dive = False
    data.ballast_emergency_blow = False
    return True, "Napełnianie i opróżnianie zbiorników wstrzymane."


def _ballast_quick_dive(data, _):
    ready, reason = _ballast_system_status(data)
    if not ready:
        return False, reason
    if data.depth > 1.0:
        return False, "SZYBKIE ZANURZENIE MOŻNA ROZPOCZĄĆ NA POWIERZCHNI."
    if data.ballast_forward >= 100.0 and data.ballast_aft >= 100.0:
        return False, "ZBIORNIKI SĄ JUŻ CAŁKOWICIE NAPEŁNIONE."
    data.ballast_forward_target = 100.0
    data.ballast_aft_target = 100.0
    data.ballast_emergency_blow = False
    data.ballast_fast_dive = True
    return True, "SZYBKIE ZANURZENIE — OTWARTO NASTAWY OBU ZBIORNIKÓW."


def _ballast_emergency_blow(data, _):
    if data.depth <= 1.0:
        return False, "AWARYJNE PRZEDMUCHIWANIE WYMAGA ZANURZENIA."
    if data.compressed_air_percent <= 0.0:
        return False, "BRAK SPRĘŻONEGO POWIETRZA — PRZEDMUCH NIEMOŻLIWY."
    if data.ballast_forward + data.ballast_aft <= 0.0:
        return False, "ZBIORNIKI BALASTOWE SĄ JUŻ PUSTE."
    data.ballast_forward_target = 0.0
    data.ballast_aft_target = 0.0
    data.ballast_fast_dive = False
    data.ballast_emergency_blow = True
    return True, "ALARM: AWARYJNE PRZEDMUCHIWANIE ZBIORNIKÓW!"


def _sonar_toggle(data, _):
    mode = "OFF" if data.sonar_mode == "PASSIVE" else "PASSIVE"
    set_sonar_mode(data, mode)
    return True, "SONAR PASYWNY WŁĄCZONY" if mode == "PASSIVE" else "SONAR WYŁĄCZONY"


def _sonar_ping(data, _):
    if trigger_active_sonar(data):
        return True, "IMPULS AKTYWNEGO SONARU — OKRĘT MOŻE ZOSTAĆ WYKRYTY"
    return False, data.last_system_warning


def _target_next(data, _):
    return select_sonar_target(data) is not None, data.last_torpedo_message


def _tubes_arm(data, _):
    systems = data.interior_systems
    if systems["torpedoes"] == "UZBROJONE":
        systems["torpedoes"] = "ZABEZPIECZONE"
        return True, "Wyrzutnie zabezpieczone."
    status = tube_status(data)
    if status["flooded"] <= 0:
        return False, "Najpierw załaduj torpedę i zalej wyrzutnię (R, potem F)."
    systems["torpedoes"] = "UZBROJONE"
    return True, "Wyrzutnie uzbrojone. Sprawdź sektor i odpal torpedę."


def _tubes_flood(data, launcher):
    return flood_torpedo_tubes(data, launcher)


def _torpedo_reload(data, launcher):
    return reload_torpedo(data, launcher)


def _tdc_manual_data(data, values):
    if not isinstance(values, dict):
        return False, "DANE TDC MUSZĄ BYĆ PRZEKAZANE W POSTACI SŁOWNIKA."
    target_id = values.get("target_id", data.selected_target_id)
    if target_id is None:
        return False, "WYBIERZ KONTAKT PRZED WPROWADZENIEM DANYCH TDC."
    contact = next((item for item in data.sonar_contacts
                    if item.get("id") == target_id and item.get("detected")
                    and not item.get("sunk", False)), None)
    if contact is None:
        return False, "DANE TDC MOŻNA PRZYPISAĆ TYLKO DO WYKRYTEGO, AKTYWNEGO KONTAKTU."
    try:
        set_manual_tdc_data(
            data, target_id,
            values["bearing_degrees"], values["range_nm"],
            values["course_degrees"], values["speed_knots"],
        )
    except (KeyError, TypeError, ValueError) as exc:
        return False, f"NIEPRAWIDŁOWE DANE TDC: {exc}"
    data.campaign_state["tdc_mode"] = "MANUAL"
    return True, "RĘCZNE DANE TDC ZAPISANE — TRYB MANUAL."


def _torpedo_fire(data, launcher=None):
    if data.interior_systems.get("torpedoes") != "UZBROJONE":
        return False, "WYRZUTNIE ZABEZPIECZONE — uzbrój je (U)."
    campaign = getattr(data, "campaign_state", {})
    tdc_mode = campaign.get("tdc_mode", "AUTO") if isinstance(campaign, dict) else "AUTO"
    selected_contact = next(
        (item for item in data.sonar_contacts
         if item.get("id") == data.selected_target_id
         and item.get("detected") and not item.get("sunk", False)),
        None,
    )

    # MANUAL nigdy nie może przejść do strzału prostego ani korzystać z
    # ukrytego modelu ruchu po utracie wykrycia lub pomiaru.
    solution = None
    if tdc_mode == "MANUAL":
        if selected_contact is None:
            return False, "TRYB MANUAL WYMAGA WYBRANEGO, WYKRYTEGO I AKTYWNEGO KONTAKTU."
        solution = manual_tdc_solution(data, selected_contact, use_manual_data=True)
        if solution is None:
            return False, "TRYB MANUAL WYMAGA POPRAWNYCH, AKTUALNYCH RĘCZNYCH DANYCH TDC."

    if launcher is None:
        if selected_contact is not None:
            if solution is None:
                solution = manual_tdc_solution(data, selected_contact, use_manual_data=False)
            if solution is None:
                return False, "NIE MOŻNA WYZNACZYĆ KURSU TORPEDY."
            relative = (solution[0] - data.heading_degrees + 180.0) % 360.0 - 180.0
            launcher = "DZIÓB" if abs(relative) <= 70.0 else "RUFA" if abs(relative) >= 110.0 else None
            if launcher is None:
                return False, "CEL POZA SEKTORAMI WYRZUTNI."
        else:
            launcher = "DZIÓB" if ready_torpedo(data, "DZIÓB") else "RUFA"
    if not ready_torpedo(data, launcher):
        return False, f"Wyrzutnia {'rufowa' if launcher == 'RUFA' else 'dziobowa'} nie jest załadowana i zalana. Użyj R, a potem F."
    if selected_contact is None:
        fired = fire_torpedo_straight(data, launcher_preference=launcher)
    else:
        fired = fire_torpedo(data, launcher_preference=launcher)
    if fired:
        consume_torpedo_tube(data, launcher)
    return fired, data.last_torpedo_message

def _gun_aim(data, step):
    data.gun_bearing_degrees = max(-160.0, min(160.0, float(data.gun_bearing_degrees) + float(step)))
    return True, f"Kąt obrotu działa: {data.gun_bearing_degrees:+.0f}°."


def _gun_elevation(data, step):
    data.gun_elevation_degrees = max(0.0, min(45.0, float(data.gun_elevation_degrees) + float(step)))
    return True, f"Podniesienie lufy: {data.gun_elevation_degrees:.0f}°."


def _gun_fire(data, _):
    fired = fire_deck_gun(data)
    if fired:
        data.gun_flash = 0.24
    return fired, data.last_torpedo_message


def _periscope_toggle(data, _):
    raised = data.interior_systems["periscope"] == "PODNIESIONY"
    data.interior_systems["periscope"] = "SCHOWANY" if raised else "PODNIESIONY"
    return True, "Peryskop schowany." if raised else "Peryskop podniesiony. P — spójrz przez okular."


def _radio_toggle(data, _):
    on = data.interior_systems["radio"] == "WŁĄCZONE"
    if not on and float(data.campaign_state.get("maintenance", {}).get("Radiostacja", 100)) < 10:
        return False, "Radiostacja uszkodzona — wymaga naprawy."
    data.interior_systems["radio"] = "WYŁĄCZONE" if on else "WŁĄCZONE"
    return True, "Radiostacja wyłączona." if on else "Radiostacja włączona — nasłuch meldunków wywiadu (do 12 m)."


def _autopilot_toggle(data, _):
    state = data.campaign_state
    route = state.setdefault("navigation_route", [])
    if data.autopilot:
        data.autopilot = False
        return True, "AUTOPILOT WYŁĄCZONY"
    if not route and data.world_waypoint_port in PORTS:
        latitude, longitude, _country = PORTS[data.world_waypoint_port]
        route.append({"latitude": latitude, "longitude": longitude, "name": data.world_waypoint_port})
        state["navigation_route_index"] = 0
    if not route and data.waypoint_x_nm is None:
        return False, "Dodaj punkty na mapie (M), aby wyznaczyć trasę."
    if not _engines_running(data):
        return False, "Autopilot wymaga uruchomionych silników (G)."
    if getattr(data, "reverse_gear", False):
        data.reverse_gear = False
        data.speed_level = 0
    data.autopilot = True
    if data.speed_level == 0:
        data.speed_level = 2
    return True, "AUTOPILOT TRASY WŁĄCZONY"


COMMANDS = {
    "engine_toggle": _engine_toggle,
    "propulsion_toggle": _propulsion_toggle,
    "reverse_toggle": _reverse_toggle,
    "telegraph": _telegraph,
    "telegraph_step": _telegraph_step,
    "depth_step": _depth_step,
    "ballast_forward_step": lambda data, step: _ballast_tank_step(data, "forward", step),
    "ballast_aft_step": lambda data, step: _ballast_tank_step(data, "aft", step),
    "ballast_both_step": _ballast_both_step,
    "ballast_hold": _ballast_hold,
    "ballast_quick_dive": _ballast_quick_dive,
    "ballast_emergency_blow": _ballast_emergency_blow,
    "autopilot_toggle": _autopilot_toggle,
    "sonar_toggle": _sonar_toggle,
    "sonar_ping": _sonar_ping,
    "target_next": _target_next,
    "tubes_arm": _tubes_arm,
    "tubes_flood_forward": lambda data, _: _tubes_flood(data, "DZIÓB"),
    "tubes_flood_aft": lambda data, _: _tubes_flood(data, "RUFA"),
    "torpedo_reload_forward": lambda data, _: _torpedo_reload(data, "DZIÓB"),
    "torpedo_reload_aft": lambda data, _: _torpedo_reload(data, "RUFA"),
    "tdc_manual_data": _tdc_manual_data,
    "torpedo_fire": _torpedo_fire,
    "torpedo_fire_forward": lambda data, _: _torpedo_fire(data, "DZIÓB"),
    "torpedo_fire_aft": lambda data, _: _torpedo_fire(data, "RUFA"),
    "gun_aim": _gun_aim,
    "gun_elevation": _gun_elevation,
    "gun_fire": _gun_fire,
    "periscope_toggle": _periscope_toggle,
    "radio_toggle": _radio_toggle,
    "mine_lay": lambda data, _: deploy_minefield(data),
    "use_medkit": lambda data, _: treat_crew(data),
    "use_repair_kit": lambda data, _: field_repair(data),
    "equip_vis": lambda data, _: equip_vis(data),
    "holster_weapon": lambda data, _: holster_weapon(data),
    "reload_vis": lambda data, _: reload_vis(data),
    "fire_vis": lambda data, _: fire_vis(data),
}

# Które stanowisko może wydać który rozkaz. Dowódca może wydać każdy.
STATION_COMMANDS = {
    "navigation": {"telegraph", "telegraph_step", "depth_step", "ballast_forward_step", "ballast_aft_step", "ballast_both_step", "ballast_quick_dive", "ballast_emergency_blow", "autopilot_toggle", "reverse_toggle"},
    "ballast": {"ballast_forward_step", "ballast_aft_step", "ballast_both_step", "ballast_hold", "ballast_quick_dive", "ballast_emergency_blow"},
    "engines": {"engine_toggle", "propulsion_toggle", "telegraph", "telegraph_step", "reverse_toggle"},
    "sonar": {"sonar_toggle", "sonar_ping", "target_next"},
    "torpedoes": {"tubes_arm", "tubes_flood_forward", "torpedo_reload_forward", "torpedo_fire_forward", "tdc_manual_data", "target_next"},
    "torpedoes_aft": {"tubes_arm", "tubes_flood_aft", "torpedo_reload_aft", "torpedo_fire_aft", "tdc_manual_data", "target_next"},
    "deck_gun": {"gun_aim", "gun_elevation", "gun_fire", "target_next"},
    "periscope": {"periscope_toggle", "target_next", "torpedo_fire"},
    "radio": {"radio_toggle"},
    "mines": {"mine_lay"},
    "weapons": {"use_medkit", "use_repair_kit", "equip_vis", "holster_weapon", "reload_vis", "fire_vis"},
}


def execute(data: GameData, command: str, value=None) -> tuple[bool, str]:
    try:
        handler = COMMANDS[command]
    except KeyError as exc:
        raise ValueError(f"Nieznany rozkaz: {command}") from exc
    return handler(data, value)
