"""Warstwa pogody, wacht, hałasu i zdarzeń patrolowych kampanii."""
from __future__ import annotations

import math
import random

from game_core import apply_damage


WEATHER = {
    "clear": {"name": "bezchmurnie", "visibility": 18.0, "speed": 1.0, "noise": 0.0, "sea": 1},
    "cloudy": {"name": "pochmurno", "visibility": 14.0, "speed": 1.0, "noise": 0.1, "sea": 2},
    "rain": {"name": "deszcz", "visibility": 7.0, "speed": 0.94, "noise": 0.5, "sea": 3},
    "fog": {"name": "mgła", "visibility": 2.5, "speed": 0.97, "noise": 0.15, "sea": 1},
    "storm": {"name": "sztorm", "visibility": 4.0, "speed": 0.78, "noise": 1.0, "sea": 5},
}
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
    world.setdefault("incident_remaining", 65.0)
    world.setdefault("overheat_log_remaining", 0.0)
    world.setdefault("air_patrols_evaded", 0)
    world.setdefault("air_patrols_detected", 0)
    world.setdefault("journal", [])
    world.setdefault("events", 0)
    return world


def log_event(data, message, category="INFO"):
    world = _world(data)
    journal = world["journal"]
    journal.append({
        "minute": round(float(getattr(data, "game_minutes", 0.0)), 1),
        "category": str(category)[:16],
        "message": str(message)[:180],
    })
    del journal[:-80]
    world["events"] = int(world.get("events", 0)) + 1


def active_watch(data):
    world = _world(data)
    hour = int((float(getattr(data, "game_minutes", 0.0)) // 60) % 24)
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
        log_event(data, "Rozpoczęto patrol. Okręt opuścił bazę.", "MISJA")
    hours = delta_seconds / 3600.0
    rng = random.Random(int(float(data.game_minutes) * 10) + int(data.position_x_nm * 1000))

    # Pogoda zmienia się co kilkadziesiąt minut czasu gry.
    world["weather_remaining"] = max(0.0, float(world["weather_remaining"]) - delta_seconds / 60.0)
    if world["weather_remaining"] <= 0:
        previous = world["weather"]
        choices = ["clear", "cloudy", "rain", "fog", "storm"]
        weights = weather_weights(int((float(data.game_minutes) // 60) % 24))
        world["weather"] = rng.choices(choices, weights=weights, k=1)[0]
        world["weather_remaining"] = rng.uniform(25.0, 55.0)
        if world["weather"] != previous:
            log_event(data, f"Zmiana pogody: {WEATHER[world['weather']]['name']}.", "POGODA")

    conditions = WEATHER.get(world["weather"], WEATHER["clear"])
    hour = int((float(data.game_minutes) // 60) % 24)
    world["day_phase"] = "day" if 6 <= hour < 20 else "night"
    night_factor = 1.0 if world["day_phase"] == "day" else 0.65
    world["visibility_nm"] = conditions["visibility"] * night_factor
    world["sea_state"] = conditions["sea"]

    # Wachta i kondycja marynarzy. Obsada czynna regeneruje się wolniej.
    watch = active_watch(data)
    for member_index, member in enumerate(getattr(data, "crew", {}).values()):
        if not isinstance(member, dict):
            continue
        role = str(member.get("role", "")).lower()
        specialty = str(member.get("specialty", "")).lower()
        member.setdefault("assigned_watch", WATCHES[member_index % len(WATCHES)][0])
        assigned = member.get("watch", member["assigned_watch"]) == watch
        fatigue = float(member.get("fatigue", 0))
        morale = float(member.get("morale", 75))
        fatigue += hours * (1.7 if assigned else -1.0)
        member["fatigue"] = max(0.0, min(100.0, fatigue))
        if not assigned and morale < 100:
            member["morale"] = min(100.0, morale + hours * 0.35)
        elif assigned and fatigue > 80:
            member["morale"] = max(0.0, morale - hours * 0.15)
        if member["fatigue"] >= 98 and ("mechan" in role or "mechan" in specialty):
            world["engine_temperature"] = min(125.0, float(world["engine_temperature"]) + hours * 0.4)

    # Temperatura maszynowni zależy od obciążenia i chłodzenia.
    running = data.interior_systems.get("engines") == "PRACUJĄ"
    submerged = data.depth > 1.0
    temperature = float(world["engine_temperature"])
    if running and not submerged:
        temperature += hours * (2.5 + data.speed_level * 1.7)
    else:
        temperature -= hours * (5.0 if submerged else 3.5)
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
        world["incident_remaining"] = rng.uniform(45.0, 95.0)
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

    # Lotnictwo patrolowe stanowi zagrożenie głównie dla jednostki na powierzchni.
    world["air_patrol_remaining"] = float(world["air_patrol_remaining"]) - delta_seconds / 60.0
    if world["air_patrol_remaining"] <= 0:
        world["air_patrol_remaining"] = rng.uniform(70.0, 130.0)
        detection_chance = min(0.95, 0.35 + data.speed_level * 0.12 + world["visibility_nm"] / 80.0)
        if data.depth <= 2.0 and data.position_x_nm**2 + data.position_y_nm**2 > 0.25 and rng.random() < detection_chance:
            world["air_patrols_detected"] = int(world["air_patrols_detected"]) + 1
            world["air_alert"] = 18.0
            log_event(data, "Samolot patrolowy zauważył okręt — alarm! Zanurzyć się.", "ZAGROŻENIE")
        else:
            world["air_patrols_evaded"] = int(world["air_patrols_evaded"]) + 1
            log_event(data, "Samolot patrolowy w rejonie. Okręt pozostał niewykryty.", "ROZPOZNANIE")

    if world["air_alert"] > 0:
        world["air_alert"] = max(0.0, float(world["air_alert"]) - delta_seconds)
        if world["air_alert"] <= 0 and data.depth <= 2.0:
            apply_damage(data, hull=2.0, flooding=1.0)
            log_event(data, "Atak lotniczy uszkodził okręt.", "USZKODZENIA")
            world["air_alert"] = 0.0


def world_report(data):
    world = _world(data)
    return {
        "weather": WEATHER.get(world["weather"], WEATHER["clear"])["name"],
        "air_patrols_detected": int(world["air_patrols_detected"]),
        "air_patrols_evaded": int(world["air_patrols_evaded"]),
        "events": int(world["events"]),
        "engine_temperature": round(float(world["engine_temperature"]), 1),
    }
