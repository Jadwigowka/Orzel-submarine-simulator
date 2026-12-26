"""Warstwa pogody, wacht, hałasu i zdarzeń patrolowych kampanii."""
from __future__ import annotations

import math
import random

from game_core import apply_damage
from world_map import within_port_safe_zone


WEATHER = {
    "clear": {"name": "bezchmurnie", "visibility": 18.0, "speed": 1.0, "noise": 0.0, "sea": 1},
    "cloudy": {"name": "pochmurno", "visibility": 14.0, "speed": 1.0, "noise": 0.1, "sea": 2},
    "rain": {"name": "deszcz", "visibility": 7.0, "speed": 0.94, "noise": 0.5, "sea": 3},
    "fog": {"name": "mgła", "visibility": 2.5, "speed": 0.97, "noise": 0.15, "sea": 1},
    "storm": {"name": "sztorm", "visibility": 4.0, "speed": 0.78, "noise": 1.0, "sea": 5},
}
# Porty i kotwicowiska zapewniają osłonę przed patrolami lotniczymi.
PORT_SAFE_ZONE_NM = 1.5

WATCHES = (
    ("Wachta I", 0, 4),
    ("Wachta II", 4, 8),
    ("Wachta III", 8, 12),
    ("Wachta IV", 12, 16),
    ("Wachta V", 16, 20),
    ("Wachta VI", 20, 24),
)


def _world(data):
    state = getattr(data, "campaign_state", None)
    if not isinstance(state, dict):
        data.campaign_state = {}
        state = data.campaign_state
    world = state.setdefault("world", {})
    world.setdefault("weather", "clear")
    world.setdefault("weather_remaining", 35.0)
    world.setdefault("engine_temperature", 25.0)
    world.setdefault("noise_level", 0.0)
    world.setdefault("visibility_nm", 18.0)
    world.setdefault("sea_state", 1)
    world.setdefault("day_phase", "day")
    world.setdefault("active_watch", "Wachta I")
    world.setdefault("watch_remaining", 240.0)
    world.setdefault("air_patrol_remaining", 90.0)
    world.setdefault("air_alert", 0.0)
    world.setdefault("aircraft_patrols", [])
    world.setdefault("aircraft_serial", 0)
    world.setdefault("incident_remaining", 65.0)
    world.setdefault("overheat_log_remaining", 0.0)
    world.setdefault("air_patrols_evaded", 0)
    world.setdefault("air_patrols_detected", 0)
    world.setdefault("journal", [])
    world.setdefault("events", 0)
    world.setdefault("daylight", 1.0)
    # Ziarno jest zapisane w kampanii: zdarzenia są różne w każdej kampanii,
    # ale wczytanie zapisu nie pozwala ich przelosować.
    world.setdefault("seed", random.randrange(1 << 30))
    return world


def _next_rng(world, channel):
    """Losowanie dla jednego zdarzenia; każdy rodzaj zdarzeń ma własną sekwencję.

    Dzięki temu wynik nie zależy od długości kroku ani od kolejności zdarzeń.
    """
    key = f"rolls_{channel}"
    world[key] = int(world.get(key, 0)) + 1
    return random.Random(f"{int(world['seed'])}:{channel}:{world[key]}")


def clock_minutes(data):
    """Zegar kampanii w minutach; game_minutes liczy tylko bieżącą misję."""
    calendar = getattr(data, "campaign_state", {}).get("calendar")
    if isinstance(calendar, dict) and "elapsed_seconds" in calendar:
        return float(calendar["elapsed_seconds"]) / 60.0
    return float(getattr(data, "game_minutes", 0.0))


def daylight_factor(minutes):
    """0 w nocy, 1 w dzień, płynny świt (5–7) i zmierzch (19–21)."""
    hour = (minutes / 60.0) % 24.0
    return max(0.0, min(1.0, (hour - 5.0) / 2.0, (21.0 - hour) / 2.0))


def log_event(data, message, category="INFO"):
    world = _world(data)
    journal = world["journal"]
    minutes = clock_minutes(data)
    day = str(getattr(data, "date", None) or "")
    clock = f"{int(minutes // 60) % 24:02d}:{int(minutes % 60):02d}"
    journal.append({
        "stamp": f"{day[8:10]}.{day[5:7]} {clock}" if len(day) == 10 else clock,
        "minute": round(float(getattr(data, "game_minutes", 0.0)), 1),
        "category": str(category)[:16],
        "message": str(message)[:180],
    })
    del journal[:-80]
    world["events"] = int(world.get("events", 0)) + 1


def active_watch(data):
    world = _world(data)
    hour = int((clock_minutes(data) // 60) % 24)
    watch = next((name for name, start, end in WATCHES if start <= hour < end), "Wachta VI")
    if watch != world["active_watch"]:
        world["active_watch"] = watch
        log_event(data, f"Zmiana służby: {watch}.", "ZAŁOGA")
    return watch


def weather_weights(hour):
    """Wagi pogody: mgła jest częstsza o świcie, ale może wystąpić cały dzień."""
    hour = int(hour) % 24
    if 4 <= hour < 9:
        return (27, 27, 16, 24, 8)
    return (32, 32, 18, 8, 12)


def advance_world(data, delta_seconds):
    """Aktualizuje środowisko i załogę; delta_seconds to czas symulacji."""
    if not math.isfinite(delta_seconds) or delta_seconds < 0:
        raise ValueError("Czas symulacji musi być skończony i nieujemny.")
    if delta_seconds == 0:
        return
    world = _world(data)
    if not world["journal"]:
        log_event(data, "Rozpoczęto kampanię. Okręt gotowy do wyjścia w morze.", "MISJA")
    hours = delta_seconds / 3600.0

    # Pogoda zmienia się co kilkadziesiąt minut czasu gry.
    world["weather_remaining"] = float(world["weather_remaining"]) - delta_seconds / 60.0
    if world["weather_remaining"] <= 0:
        previous = world["weather"]
        choices = ["clear", "cloudy", "rain", "fog", "storm"]
        weights = weather_weights(int((clock_minutes(data) // 60) % 24))
        rng = _next_rng(world, "weather")
        world["weather"] = rng.choices(choices, weights=weights, k=1)[0]
        world["weather_remaining"] += rng.uniform(25.0, 55.0)
        if world["weather"] != previous:
            log_event(data, f"Zmiana pogody: {WEATHER[world['weather']]['name']}.", "POGODA")

    conditions = WEATHER.get(world["weather"], WEATHER["clear"])
    world["daylight"] = daylight_factor(clock_minutes(data))
    world["day_phase"] = "day" if world["daylight"] >= 0.5 else "night"
    world["visibility_nm"] = conditions["visibility"] * (0.65 + 0.35 * world["daylight"])
    world["sea_state"] = conditions["sea"]

    # Wachta i kondycja marynarzy. To jedyne miejsce, które zmienia zmęczenie na morzu;
    # doba ma 4 h wachty i 20 h odpoczynku, więc długi patrol męczy powoli.
    watch = active_watch(data)
    at_sea = not in_port(data)
    for member_index, member in enumerate(getattr(data, "crew", {}).values()):
        if not isinstance(member, dict):
            continue
        role = str(member.get("role", "")).lower()
        specialty = str(member.get("specialty", "")).lower()
        member.setdefault("assigned_watch", WATCHES[member_index % len(WATCHES)][0])
        assigned = member.get("watch", member["assigned_watch"]) == watch
        fatigue = float(member.get("fatigue", 0))
        morale = float(member.get("morale", 75))
        if at_sea:
            fatigue += hours * (6.0 if assigned else -1.0)
        member["fatigue"] = max(0.0, min(100.0, fatigue))
        if not assigned and morale < 100:
            member["morale"] = min(100.0, morale + hours * 0.35)
        elif assigned and fatigue > 80:
            member["morale"] = max(0.0, morale - hours * 0.15)
        if member["fatigue"] >= 98 and ("mechan" in role or "mechan" in specialty):
            world["engine_temperature"] = min(125.0, float(world["engine_temperature"]) + hours * 0.4)

    # Temperatura dąży do równowagi zależnej od obciążenia (stała czasowa ok. 1,5 h).
    running = data.interior_systems.get("engines") == "PRACUJĄ"
    submerged = data.depth > 1.0
    diesel = running and not submerged and not data.electric_motor
    if diesel:
        wear = 100.0 - float(data.campaign_state.get("maintenance", {}).get("Silniki diesla", 100))
        # Sprawny silnik wytrzymuje pełną moc; zużyty przegrzewa się przy 4/4.
        target = 45.0 + 13.0 * int(data.speed_level) + wear * 0.5
    elif running:
        target = 35.0 + 4.0 * int(data.speed_level)
    else:
        target = 20.0
    temperature = float(world["engine_temperature"])
    temperature = target + (temperature - target) * math.exp(-hours / 1.5)
    world["engine_temperature"] = max(15.0, min(130.0, temperature))
    if world["engine_temperature"] > 100.0:
        excess = world["engine_temperature"] - 100.0
        maintenance = data.campaign_state.setdefault("maintenance", {})
        maintenance["Silniki diesla"] = max(0.0, float(maintenance.get("Silniki diesla", 100)) - hours * excess * 0.12)
        world["overheat_log_remaining"] = max(0.0, float(world["overheat_log_remaining"]) - delta_seconds / 60.0)
        if world["overheat_log_remaining"] <= 0:
            log_event(data, "Przegrzewanie silników — zmniejsz obciążenie.", "AWARIA")
            world["overheat_log_remaining"] = 10.0
    else:
        world["overheat_log_remaining"] = 0.0

    # Hałas wpływa na wykrywalność przez sonar w game_core.
    engine_noise = 1.5 if running and not submerged and not data.electric_motor else 0.2
    speed_noise = max(0, int(data.speed_level)) * 0.9
    storm_noise = conditions["noise"]
    world["noise_level"] = min(8.0, engine_noise + speed_noise + storm_noise)

    # Drobne zdarzenia załogowe: choroby, wypadki i konflikty.
    world["incident_remaining"] = float(world["incident_remaining"]) - delta_seconds / 60.0
    crew = [member for member in getattr(data, "crew", {}).values() if isinstance(member, dict)]
    if world["incident_remaining"] <= 0:
        rng = _next_rng(world, "incident")
        world["incident_remaining"] += rng.uniform(45.0, 95.0)
        if crew:
            incident = rng.choice(("argument", "injury", "illness"))
            first = rng.choice(crew)
            if incident == "argument" and len(crew) > 1:
                second = rng.choice([member for member in crew if member is not first])
                first["morale"] = max(0.0, float(first.get("morale", 75)) - 5.0)
                second["morale"] = max(0.0, float(second.get("morale", 75)) - 5.0)
                log_event(data, f"Konflikt między {first.get('name', 'marynarzem')} i {second.get('name', 'marynarzem')}.", "ZAŁOGA")
            elif incident == "injury":
                first["health"] = max(0.0, float(first.get("health", 100)) - 8.0)
                first["fatigue"] = min(100.0, float(first.get("fatigue", 0)) + 12.0)
                log_event(data, f"Wypadek na pokładzie: {first.get('name', 'marynarz')} został ranny.", "MEDYCYNA")
            else:
                first["health"] = max(0.0, float(first.get("health", 100)) - 5.0)
                first["morale"] = max(0.0, float(first.get("morale", 75)) - 3.0)
                log_event(data, f"Podejrzenie choroby u {first.get('name', 'marynarza')}.", "MEDYCYNA")

    # Strefa portowa chroni również przed patrolami lotniczymi.
    # Gdy okręt wróci pod osłonę, alarm i już nadlatujące samoloty są odwoływane.
    protected_by_port = within_port_safe_zone(data, PORT_SAFE_ZONE_NM)
    if protected_by_port:
        world["air_alert"] = 0.0
        world["aircraft_patrols"] = []
    else:
        planes = world.get("aircraft_patrols", [])
        active_planes = []
        for plane in planes if isinstance(planes, list) else []:
            if not isinstance(plane, dict):
                continue
            dx = float(data.position_x_nm) - float(plane.get("x_nm", data.position_x_nm))
            dy = float(data.position_y_nm) - float(plane.get("y_nm", data.position_y_nm))
            distance = math.hypot(dx, dy)
            if distance > 1e-6:
                step_nm = min(distance, 0.0556 * delta_seconds)  # ok. 200 w.
                plane["x_nm"] = float(plane.get("x_nm", 0.0)) + dx / distance * step_nm
                plane["y_nm"] = float(plane.get("y_nm", 0.0)) + dy / distance * step_nm
                plane["course"] = math.degrees(math.atan2(-dy, dx)) % 360.0
            plane["age_seconds"] = float(plane.get("age_seconds", 0.0)) + delta_seconds
            active_planes.append(plane)
        world["aircraft_patrols"] = [plane for plane in active_planes if plane["age_seconds"] < 36.0]

    # Lotnictwo patrolowe stanowi zagrożenie głównie dla jednostki na powierzchni.
    world["air_patrol_remaining"] = float(world["air_patrol_remaining"]) - delta_seconds / 60.0
    if world["air_patrol_remaining"] <= 0:
        rng = _next_rng(world, "air")
        world["air_patrol_remaining"] += rng.uniform(70.0, 130.0)
        detection_chance = min(0.95, 0.35 + data.speed_level * 0.12 + world["visibility_nm"] / 80.0)
        if (data.depth <= 2.0 and at_sea and not protected_by_port
                and world["daylight"] > 0.2 and rng.random() < detection_chance):
            world["air_patrols_detected"] = int(world["air_patrols_detected"]) + 1
            world["air_alert"] = 18.0
            log_event(data, "Samolot patrolowy zauważył okręt — alarm! Zanurzyć się.", "ZAGROŻENIE")
            world["aircraft_serial"] = int(world.get("aircraft_serial", 0)) + 1
            heading = math.radians(float(data.heading_degrees))
            for side in (-1, 1):
                # Samoloty nadlatują z różnych stron, wchodząc w stożek widoczności kamery.
                offset = side * 0.55
                plane_x = data.position_x_nm - math.sin(heading) * offset
                plane_y = data.position_y_nm - math.cos(heading) * offset
                world["aircraft_patrols"].append({
                    "id": f"A-{world['aircraft_serial']}-{side}",
                    "x_nm": plane_x, "y_nm": plane_y,
                    "course": float(data.heading_degrees), "altitude": 8.5,
                    "age_seconds": 0.0,
                })
        else:
            world["air_patrols_evaded"] = int(world["air_patrols_evaded"]) + 1
            log_event(data, "Samolot patrolowy w rejonie. Okręt pozostał niewykryty.", "ROZPOZNANIE")

    if world["air_alert"] > 0:
        world["air_alert"] = max(0.0, float(world["air_alert"]) - delta_seconds)
        if world["air_alert"] <= 0 and data.depth <= 2.0:
            apply_damage(data, hull=8.0, flooding=5.0, compartment="control_room")
            data.combat_events.append({"kind": "AIR_ATTACK", "x_nm": data.position_x_nm, "y_nm": data.position_y_nm})
            log_event(data, "Atak lotniczy uszkodził okręt.", "USZKODZENIA")
            world["air_alert"] = 0.0
            world["aircraft_patrols"] = []
        elif world["air_alert"] <= 0:
            world["aircraft_patrols"] = []


def in_port(data):
    """Okręt przy nabrzeżu (0,5 Mm od portu, który jest początkiem układu)."""
    return math.hypot(data.position_x_nm, data.position_y_nm) <= 0.5


RADIO_REPORT_MINUTES = 20.0


def advance_radio(data, delta_seconds):
    """Meldunki wywiadu: przybliżona pozycja statku handlowego.

    Radiostacja musi być włączona i sprawna, a antena wystawać z wody (do 12 m).
    """
    state = data.campaign_state
    if (data.interior_systems.get("radio") != "WŁĄCZONE" or data.depth > 12.0
            or float(state.get("maintenance", {}).get("Radiostacja", 100)) < 10):
        return None
    world = _world(data)
    world["radio_remaining"] = float(world.get("radio_remaining", 0.0)) - delta_seconds / 60.0
    if world["radio_remaining"] > 0:
        return None
    world["radio_remaining"] = RADIO_REPORT_MINUTES
    hidden = [item for item in data.sonar_contacts
              if item.get("kind") == "MERCHANT" and not item.get("sunk") and not item.get("detected")]
    if not hidden:
        return None
    contact = min(hidden, key=lambda item: math.hypot(item["x_nm"] - data.position_x_nm, item["y_nm"] - data.position_y_nm))
    rng = _next_rng(world, "radio")
    # Meldunek jest nieprecyzyjny: błąd do ok. 1 Mm.
    x, y = contact["x_nm"] + rng.uniform(-0.7, 0.7), contact["y_nm"] + rng.uniform(-0.7, 0.7)
    dx, dy = x - data.position_x_nm, y - data.position_y_nm
    bearing = math.degrees(math.atan2(dx, dy)) % 360.0
    text = (f"Radio: statek handlowy ok. {math.hypot(dx, dy):.0f} Mm na namiarze {bearing:03.0f}°, "
            f"kurs {(contact['course'] + 90.0) % 360.0:03.0f}°, {contact['speed']:.0f} w.")
    reports = state.setdefault("intel_reports", [])
    reports.append({"x_nm": x, "y_nm": y, "minute": float(data.game_minutes), "text": text})
    del reports[:-5]
    log_event(data, text, "RADIO")
    return text


def world_report(data):
    world = _world(data)
    return {
        "weather": WEATHER.get(world["weather"], WEATHER["clear"])["name"],
        "air_patrols_detected": int(world["air_patrols_detected"]),
        "air_patrols_evaded": int(world["air_patrols_evaded"]),
        "events": int(world["events"]),
        "engine_temperature": round(float(world["engine_temperature"]), 1),
    }
