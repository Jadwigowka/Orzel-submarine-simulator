"""Zarządzanie kampanią: załoga, oficerowie, port, zaopatrzenie i rozkazy.

Moduł nie zmienia symulacji ruchu ani rendererów 3D. Wszystkie operacje
modyfikują stan GameData i są dostępne przez ekran portu.
"""
from __future__ import annotations

import math

import arcade

from ship_inventory import add_item, consume_item, ensure_inventory
from world_map import keep_contacts_at_sea, port_position

WIDTH, HEIGHT = 1280, 720
BG = (7, 22, 34, 255)
PANEL = (12, 39, 56, 245)
PANEL_ALT = (18, 54, 72, 255)
BUTTON = (24, 76, 96, 255)
HOVER = (39, 112, 132, 255)
TEXT = (235, 244, 242, 255)
MUTED = (166, 192, 198, 255)
GOLD = (224, 190, 119, 255)
GREEN = (111, 190, 145, 255)
RED = (214, 112, 94, 255)

TABS = ("ZAŁOGA", "ZAOPATRZENIE", "WARSZTAT", "ROZKAZY", "RAPORTY")
TAB_KEYS = ("crew", "supplies", "workshop", "orders", "reports")

FIRST_NAMES = (
    "Jan", "Antoni", "Władysław", "Michał", "Stanisław", "Józef", "Marian",
    "Tadeusz", "Zygmunt", "Kazimierz", "Henryk", "Stefan", "Edward", "Roman",
    "Franciszek", "Jerzy", "Aleksander", "Bruno", "Leon", "Witold",
)
LAST_NAMES = (
    "Nowak", "Kowalski", "Wiśniewski", "Wójcik", "Kamiński", "Lewandowski",
    "Zieliński", "Szymański", "Woźniak", "Dąbrowski", "Kozłowski", "Jankowski",
    "Mazur", "Krawczyk", "Piotrowski", "Grabowski", "Pawłowski", "Michalski",
    "Król", "Wieczorek",
)

OFFICER_ROLES = (
    ("I oficer", "Porucznik", 480, "dowodzenie"),
    ("Oficer nawigacyjny", "Porucznik", 450, "nawigacja"),
    ("Oficer mechanik", "Porucznik", 460, "mechanika"),
    ("Oficer broni", "Porucznik", 450, "uzbrojenie"),
    ("Oficer łączności", "Podporucznik", 420, "łączność"),
    ("Oficer wachtowy", "Podporucznik", 390, "organizacja"),
)
SAILOR_ROLES = (
    ("Sternik", "Mat", 32, "sterowanie"),
    ("Mechanik", "Mat", 35, "mechanika"),
    ("Torpedysta", "Mat", 34, "uzbrojenie"),
    ("Radiotelegrafista", "Mat", 33, "łączność"),
    ("Sonarzysta", "Mat", 36, "sonar"),
    ("Marynarz", "Marynarz", 25, "ogólne"),
)
SIDE_MISSIONS = {
    "convoy": {"id": "destroy_escort", "name": "Zniszcz eskortę",
               "brief": "Zatop co najmniej jeden okręt eskorty i wróć do portu.", "reward": 500},
    "patrol": {"id": "deep_patrol", "name": "Cichy patrol głębinowy",
               "brief": "Spędź 10 minut na głębokości 20–80 m bez aktywnego pościgu i wróć do portu.", "reward": 400},
    "recon": {"id": "extended_recon", "name": "Rozpoznanie rozszerzone",
              "brief": "Wykryj co najmniej 3 kontakty i wróć do portu.", "reward": 450},
}


MISSIONS = {
    "convoy": {
        "name": "Atak na konwój",
        "brief": "Wykryj i zaatakuj jednostki handlowe, a następnie wróć do portu.",
        "reward": 1800,
        "risk": "WYSOKIE",
    },
    "patrol": {
        "name": "Patrol bojowy",
        "brief": "Przeprowadź patrol na wyznaczonym akwenie i wróć bez utraty okrętu.",
        "reward": 950,
        "risk": "ŚREDNIE",
    },
    "recon": {
        "name": "Rozpoznanie",
        "brief": "Zbierz informacje o kontaktach na morzu i wróć do bazy.",
        "reward": 1200,
        "risk": "NISKIE",
    },
}


def _new_member(member_id: str, name: str, rank: str, role: str,
                salary: int, specialty: str, officer: bool = False) -> dict:
    return {
        "id": member_id,
        "name": name,
        "rank": rank,
        "role": role,
        "salary": int(salary),
        "specialty": specialty,
        "officer": bool(officer),
        "experience": 1 if officer else 0,
        "skill": 65 if officer else 45,
        "morale": 85,
        "fatigue": 0,
        "health": 100,
    }


def ensure_campaign_data(data) -> None:
    """Uzupełnia nowe pola bez naruszania starszych zapisów kampanii."""
    if not isinstance(getattr(data, "crew", None), dict):
        data.crew = {}
    structured = any(isinstance(member, dict) and "role" in member
                     for member in data.crew.values())
    if not structured and getattr(data, "crew_capacity", 0):
        data.crew = {}
        index = 1
        if data.captain:
            data.crew[f"crew-{index:03d}"] = _new_member(
                f"crew-{index:03d}", data.captain, "Kapitan marynarki",
                "Dowódca", 650, "dowodzenie", True)
            index += 1
        officer_count = max(0, min(data.officer_capacity - (1 if data.captain else 0), 5))
        for role, rank, salary, specialty in OFFICER_ROLES[:officer_count]:
            name = f"{FIRST_NAMES[(index * 3) % len(FIRST_NAMES)]} {LAST_NAMES[(index * 7) % len(LAST_NAMES)]}"
            member_id = f"crew-{index:03d}"
            data.crew[member_id] = _new_member(member_id, name, rank, role, salary, specialty, True)
            index += 1
        target = max(index - 1, int(data.crew_capacity * 0.72))
        while index <= target and index <= data.crew_capacity:
            role, rank, salary, specialty = SAILOR_ROLES[(index - 1) % len(SAILOR_ROLES)]
            name = f"{FIRST_NAMES[(index * 3) % len(FIRST_NAMES)]} {LAST_NAMES[(index * 7) % len(LAST_NAMES)]}"
            member_id = f"crew-{index:03d}"
            data.crew[member_id] = _new_member(member_id, name, rank, role, salary, specialty)
            index += 1

    for member_id, member in list(data.crew.items()):
        if not isinstance(member, dict) or "role" not in member:
            del data.crew[member_id]
            continue
        member.setdefault("id", str(member_id))
        member.setdefault("name", "Nieznany marynarz")
        member.setdefault("rank", "Marynarz")
        member.setdefault("salary", 25)
        member.setdefault("specialty", "ogólne")
        member.setdefault("officer", False)
        member.setdefault("experience", 0)
        member.setdefault("skill", 45)
        try:
            member["experience"] = max(0, int(member["experience"]))
        except (TypeError, ValueError):
            member["experience"] = 0
        member["officer"] = bool(member["officer"])
        member.setdefault("morale", 75)
        member.setdefault("fatigue", 0)
        member.setdefault("health", 100)
        for field in ("skill", "morale", "fatigue", "health"):
            try:
                member[field] = max(0, min(100, float(member[field])))
            except (TypeError, ValueError):
                member[field] = 50.0
        try:
            member["salary"] = max(0, int(member["salary"]))
        except (TypeError, ValueError):
            member["salary"] = 25

    state = getattr(data, "campaign_state", None)
    if not isinstance(state, dict):
        state = {}
    data.campaign_state = state
    default_supplies = {"food": 75}
    supplies = state.get("supplies")
    if not isinstance(supplies, dict):
        supplies = {}
    for key, default in default_supplies.items():
        try:
            supplies[key] = max(0, int(supplies.get(key, default)))
        except (TypeError, ValueError):
            supplies[key] = default
    state["supplies"] = supplies
    # Apteczki i zestawy naprawcze żyją w magazynie okrętowym (także ze starych zapisów).
    ensure_inventory(data)
    default_maintenance = {
        "Silniki diesla": 100, "Silniki elektryczne": 100,
        "Akumulatory": 100, "Peryskop": 100, "Hydrofony": 100,
        "Radiostacja": 100, "Wyrzutnie torped": 100, "Hydraulika": 100,
    }
    maintenance = state.get("maintenance")
    if not isinstance(maintenance, dict):
        maintenance = {}
    for key, default in default_maintenance.items():
        try:
            maintenance[key] = max(0.0, min(100.0, float(maintenance.get(key, default))))
        except (TypeError, ValueError):
            maintenance[key] = default
    state["maintenance"] = maintenance
    if state.get("mission_id") not in MISSIONS:
        state["mission_id"] = "convoy"
    state["mission_selected"] = bool(state.get("mission_selected", False))
    state["has_left_port"] = bool(state.get("has_left_port", False))
    try:
        sea_seconds = float(state.get("sea_seconds", 0.0))
        state["sea_seconds"] = max(0.0, sea_seconds) if math.isfinite(sea_seconds) else 0.0
    except (TypeError, ValueError, OverflowError):
        state["sea_seconds"] = 0.0
    try:
        patrol_start = float(state.get("patrol_start_sea_seconds", state["sea_seconds"]))
        if not math.isfinite(patrol_start):
            patrol_start = state["sea_seconds"]
        state["patrol_start_sea_seconds"] = max(0.0, min(state["sea_seconds"], patrol_start))
    except (TypeError, ValueError, OverflowError):
        state["patrol_start_sea_seconds"] = state["sea_seconds"]
    if not isinstance(state.get("mission_history"), list):
        state["mission_history"] = []
    for key, default in (("missions_completed", 0), ("days_at_sea", 0),
                         ("total_earned", 0), ("campaign_day", 1),
                         ("next_member_id", len(data.crew) + 1)):
        try:
            state[key] = max(0, int(state.get(key, default)))
        except (TypeError, ValueError):
            state[key] = default
    try:
        state["food_clock"] = max(0.0, float(state.get("food_clock", 0.0))) % 60.0
    except (TypeError, ValueError):
        state["food_clock"] = 0.0


def crew_members(data) -> list[dict]:
    ensure_campaign_data(data)
    return sorted(
        [member for member in data.crew.values()
         if isinstance(member, dict) and "role" in member],
        key=lambda member: (not bool(member.get("officer", False)), str(member.get("role", "")), str(member.get("name", ""))),
    )


def crew_readiness(data) -> tuple[int, int, float]:
    members = crew_members(data)
    officers = sum(bool(member.get("officer")) for member in members)
    morale = sum(float(member.get("morale", 0)) for member in members) / max(1, len(members))
    return len(members), officers, morale


def hire_member(data, officer: bool = False) -> tuple[bool, str]:
    ensure_campaign_data(data)
    members = crew_members(data)
    if len(members) >= data.crew_capacity:
        return False, "Osiągnięto maksymalną liczebność załogi."
    if officer:
        officers = sum(bool(member.get("officer")) for member in members)
        if officers >= data.officer_capacity:
            return False, "Brak wolnego etatu oficerskiego."
        role, rank, salary, specialty = OFFICER_ROLES[officers % len(OFFICER_ROLES)]
        cost = 650
    else:
        role, rank, salary, specialty = SAILOR_ROLES[(len(members) + 1) % len(SAILOR_ROLES)]
        cost = 120
    if data.money < cost:
        return False, f"Potrzeba {cost} zł na zaciąg."
    state = data.campaign_state
    index = int(state.get("next_member_id", len(members) + 1))
    member_id = f"crew-{index:03d}"
    while member_id in data.crew:
        index += 1
        member_id = f"crew-{index:03d}"
    name = f"{FIRST_NAMES[(index * 3) % len(FIRST_NAMES)]} {LAST_NAMES[(index * 7) % len(LAST_NAMES)]}"
    if index > len(FIRST_NAMES):
        name += f" {index}"
    data.crew[member_id] = _new_member(member_id, name, rank, role, salary, specialty, officer)
    state["next_member_id"] = index + 1
    data.money -= cost
    return True, f"Przyjęto: {name} — {role}."


def promote_member(data, member_id: str | None) -> tuple[bool, str]:
    ensure_campaign_data(data)
    member = data.crew.get(member_id)
    if not isinstance(member, dict) or member.get("officer"):
        return False, "Wybierz marynarza, którego można awansować."
    if sum(bool(item.get("officer")) for item in crew_members(data)) >= data.officer_capacity:
        return False, "Brak wolnego etatu oficerskiego."
    if data.money < 300:
        return False, "Awans wymaga 300 zł."
    data.money -= 300
    member.update({"rank": "Bosman", "role": "Podoficer", "officer": True,
                   "specialty": "organizacja", "salary": 55,
                   "skill": min(100, int(member.get("skill", 40)) + 15)})
    return True, f"Awansowano {member.get('name', 'marynarza')}."


def assign_role(data, member_id: str | None) -> tuple[bool, str]:
    ensure_campaign_data(data)
    member = data.crew.get(member_id)
    if not isinstance(member, dict):
        return False, "Najpierw wybierz członka załogi."
    if member.get("role") == "Dowódca":
        return False, "Funkcja dowódcy jest przypisana do kapitana kampanii."
    roles = OFFICER_ROLES if member.get("officer") else SAILOR_ROLES
    current = next((index for index, role in enumerate(roles)
                    if role[0] == member.get("role")), -1)
    role, rank, salary, specialty = roles[(current + 1) % len(roles)]
    member.update({"role": role, "rank": rank, "salary": salary, "specialty": specialty})
    return True, f"Nowy przydział: {member.get('name', 'marynarz')} — {role}."


WATCH_NAMES = ("Wachta I", "Wachta II", "Wachta III", "Wachta IV", "Wachta V", "Wachta VI")


def assign_watch(data, member_id: str | None) -> tuple[bool, str]:
    """Przypisuje wybranego marynarza do kolejnej z sześciu wacht."""
    ensure_campaign_data(data)
    member = data.crew.get(member_id)
    if not isinstance(member, dict):
        return False, "Najpierw wybierz członka załogi."
    current = member.get("assigned_watch", member.get("watch", ""))
    try:
        index = WATCH_NAMES.index(current)
    except ValueError:
        index = -1
    selected = WATCH_NAMES[(index + 1) % len(WATCH_NAMES)]
    member["assigned_watch"] = selected
    member["watch"] = selected
    return True, f"{member.get('name', 'Marynarz')}: przydzielono {selected}."


def dismiss_member(data, member_id: str | None) -> tuple[bool, str]:
    member = data.crew.get(member_id)
    if not isinstance(member, dict):
        return False, "Najpierw wybierz członka załogi."
    if member.get("role") == "Dowódca":
        return False, "Nie można zwolnić dowódcy kampanii."
    name = member.get("name", "Marynarz")
    del data.crew[member_id]
    return True, f"Zwolniono: {name}."


SUPPLY_CATALOG = {
    # klucz: (nazwa, cena, ilość w paczce, przedmiot magazynu, limit)
    "food": ("żywności", 90, 10, None, 300),
    "spare_parts": ("zestawów naprawczych", 180, 1, "zestawy naprawcze", 20),
    "medical": ("apteczek", 120, 1, "apteczki", 20),
    "mines": ("min morskich", 150, 1, "miny morskie", 20),
    "gun_ammo": ("nabojów do działa", 150, 10, None, 100),
}


def supply_stock(data, item: str) -> int:
    if item == "food":
        return int(data.campaign_state["supplies"].get("food", 0))
    if item == "gun_ammo":
        return int(data.gun_ammo)
    return int(ensure_inventory(data)[SUPPLY_CATALOG[item][3]])


def buy_supply(data, item: str, amount: int = 1) -> tuple[bool, str]:
    ensure_campaign_data(data)
    if item not in SUPPLY_CATALOG or amount < 1:
        return False, "Nieprawidłowe zamówienie."
    label, price, unit, stock_name, limit = SUPPLY_CATALOG[item]
    quantity = unit * amount
    if supply_stock(data, item) + quantity > limit:
        return False, f"Magazyn pełny: limit {limit} ({label})."
    cost = price * amount
    if data.money < cost:
        return False, f"Brakuje środków: {cost} zł."
    data.money -= cost
    if item == "food":
        data.campaign_state["supplies"]["food"] += quantity
    elif item == "gun_ammo":
        data.gun_ammo += quantity
    else:
        add_item(data, stock_name, quantity)
    return True, f"Zakupiono {quantity} jednostek: {label}."


def treat_crew(data) -> tuple[bool, str]:
    """Zużywa apteczkę na najciężej rannego; działa w porcie i na morzu."""
    ensure_campaign_data(data)
    if ensure_inventory(data)["apteczki"] <= 0:
        return False, "Brak apteczek w magazynie."
    injured = [member for member in crew_members(data) if float(member.get("health", 100)) < 100]
    if not injured:
        return False, "Żaden członek załogi nie wymaga pomocy medycznej."
    member = min(injured, key=lambda item: float(item.get("health", 100)))
    consume_item(data, "apteczki")
    member["health"] = min(100, float(member.get("health", 100)) + 25)
    return True, f"Udzielono pomocy: {member.get('name', 'marynarz')} ({member['health']:.0f}% zdrowia)."


def field_repair(data) -> tuple[bool, str]:
    """Naprawa siłami załogi na morzu; słabsza niż w stoczni i zużywa zestaw."""
    ensure_campaign_data(data)
    inventory = ensure_inventory(data)
    if inventory["zestawy naprawcze"] <= 0:
        return False, "Brak zestawów naprawczych w magazynie."
    if inventory["narzędzia"] <= 0:
        return False, "Brak narzędzi — naprawa niemożliwa."
    maintenance = data.campaign_state["maintenance"]
    system = min(maintenance, key=maintenance.get)
    if data.flooding_percent > 0 or data.hull_integrity < 75:
        consume_item(data, "zestawy naprawcze")
        data.flooding_percent = max(0.0, data.flooding_percent - 20.0)
        data.hull_integrity = max(data.hull_integrity, min(75.0, data.hull_integrity + 10.0))
        from damage_model import repair_compartments
        repair_compartments(data, 10.0)
        return True, (f"Uszczelniono kadłub: {data.hull_integrity:.0f}%, "
                      f"zalanie {data.flooding_percent:.0f}%.")
    if maintenance[system] < 90:
        consume_item(data, "zestawy naprawcze")
        maintenance[system] = min(90.0, maintenance[system] + 20.0)
        return True, f"Naprawiono: {system} ({maintenance[system]:.0f}%)."
    return False, "Nic nie wymaga naprawy, której załoga może dokonać na morzu."


def repair_system(data, system: str) -> tuple[bool, str]:
    ensure_campaign_data(data)
    maintenance = data.campaign_state["maintenance"]
    if system not in maintenance:
        return False, "Nieznany system okrętu."
    current = float(maintenance[system])
    missing = math.ceil(100 - current)
    if missing <= 0:
        return False, "Ten system nie wymaga naprawy."
    if ensure_inventory(data)["zestawy naprawcze"] <= 0:
        return False, "Brak zestawów naprawczych. Zamów je w zaopatrzeniu."
    restored = min(35, missing)
    cost = restored * 12
    if data.money < cost:
        return False, f"Naprawa wymaga {cost} zł."
    data.money -= cost
    consume_item(data, "zestawy naprawcze")
    maintenance[system] = min(100, current + restored)
    return True, f"Naprawiono {system}: +{restored}%."


def service_ship(data, action: str) -> tuple[bool, str]:
    ensure_campaign_data(data)
    if action == "hull":
        missing = math.ceil(100 - data.hull_integrity)
        flooding = math.ceil(data.flooding_percent)
        cost = missing * 10 + flooding * 3
        if not missing and not flooding:
            return False, "Kadłub nie wymaga naprawy."
        if data.money < cost:
            return False, f"Naprawa kadłuba i odpompowanie wody wymagają {cost} zł."
        data.money -= cost
        data.hull_integrity = 100
        data.flooding_percent = 0
        from damage_model import repair_compartments
        repair_compartments(data, 100.0)
        return True, f"Kadłub naprawiony, zalanie usunięte. Koszt: {cost} zł."
    if action == "fuel":
        missing = math.ceil(100 - data.fuel_percent)
        cost = missing * 4
        if not missing:
            return False, "Zbiorniki paliwa są pełne."
        if data.money < cost:
            return False, f"Uzupełnienie paliwa wymaga {cost} zł."
        data.money -= cost
        data.fuel_percent = 100
        return True, f"Uzupełniono paliwo. Koszt: {cost} zł."
    if action == "battery":
        missing = math.ceil(100 - data.battery_percent)
        cost = missing * 3
        if not missing:
            return False, "Akumulatory są naładowane."
        if data.money < cost:
            return False, f"Ładowanie wymaga {cost} zł."
        data.money -= cost
        data.battery_percent = 100
        return True, f"Naładowano akumulatory. Koszt: {cost} zł."
    if action == "oxygen":
        missing = math.ceil(100 - data.oxygen_percent)
        cost = missing * 2
        if not missing:
            return False, "Zapas tlenu jest pełny."
        if data.money < cost:
            return False, f"Uzupełnienie tlenu wymaga {cost} zł."
        data.money -= cost
        data.oxygen_percent = 100
        return True, f"Uzupełniono tlen. Koszt: {cost} zł."
    if action == "torpedoes":
        missing = data.max_torpedo_in_magazine - data.torpedos_in_magazine
        cost = missing * 100
        if not missing:
            return False, "Magazyn torped jest pełny."
        if data.money < cost:
            return False, f"Uzupełnienie torped wymaga {cost} zł."
        data.money -= cost
        data.torpedos_in_magazine = data.max_torpedo_in_magazine
        return True, f"Uzupełniono {missing} torped. Koszt: {cost} zł."
    return False, "Nieznana usługa portowa."


def choose_mission(data, mission_id: str) -> tuple[bool, str]:
    ensure_campaign_data(data)
    if mission_id not in MISSIONS:
        return False, "Nieznany rozkaz."
    data.campaign_state["mission_id"] = mission_id
    side = SIDE_MISSIONS[mission_id]
    data.campaign_state["side_mission"] = {**side, "progress_seconds": 0.0, "completed": False}
    data.campaign_state["mission_selected"] = False
    return True, f"Wybrano rozkaz: {MISSIONS[mission_id]['name']} + zadanie poboczne: {side['name']}."


def advance_crew(data, delta_time: float) -> None:
    """Zużycie żywności i systemów, odpoczynek w porcie oraz morale."""
    if delta_time <= 0:
        return
    state = data.campaign_state
    # Pełna walidacja całej załogi w każdym kroku pochłaniała większość czasu symulacji.
    if not data.crew or "maintenance" not in state or "supplies" not in state:
        ensure_campaign_data(data)
        state = data.campaign_state
    members = [member for member in data.crew.values()
               if isinstance(member, dict) and "role" in member]
    if not members:
        data.crew_morale = max(0, data.crew_morale - delta_time * 0.01)
        return
    at_sea = math.hypot(data.position_x_nm, data.position_y_nm) > 0.5
    if at_sea:
        state["sea_seconds"] = float(state.get("sea_seconds", 0.0)) + delta_time
        state["days_at_sea"] = int(state["sea_seconds"] // 86400)
    if at_sea:
        maintenance = state["maintenance"]
        if data.interior_systems.get("engines") == "PRACUJĄ":
            engine = "Silniki elektryczne" if data.electric_motor or data.depth > 1.0 else "Silniki diesla"
            wear = delta_time * (0.000004 + 0.00001 * max(0, min(4, data.speed_level)))
            maintenance[engine] = max(0.0, maintenance[engine] - wear)
        if data.depth > 1.0 or data.electric_motor:
            maintenance["Akumulatory"] = max(0.0, maintenance["Akumulatory"] - delta_time * 0.000003)
        if data.sonar_mode == "PASSIVE":
            maintenance["Hydrofony"] = max(0.0, maintenance["Hydrofony"] - delta_time * 0.000002)
        if data.interior_systems.get("periscope") == "PODNIESIONY":
            maintenance["Peryskop"] = max(0.0, maintenance["Peryskop"] - delta_time * 0.000002)
    food_clock = float(state.get("food_clock", 0.0))
    if at_sea:
        food_clock += delta_time / 60.0
    while food_clock >= 60.0:
        food_clock -= 60.0
        ration_cost = max(1, (len(members) + 29) // 30)
        food = int(state["supplies"].get("food", 0))
        if food >= ration_cost:
            state["supplies"]["food"] = food - ration_cost
        else:
            state["supplies"]["food"] = 0
            for member in members:
                member["morale"] = max(5, int(member.get("morale", 70)) - 3)
    state["food_clock"] = food_clock
    for member in members:
        # Zmęczenie na morzu liczy wyłącznie system wacht (advance_world).
        fatigue = float(member.get("fatigue", 0))
        member["fatigue"] = fatigue if at_sea else max(0.0, fatigue - delta_time * 0.002)
        if member["fatigue"] > 70:
            member["morale"] = max(5, float(member.get("morale", 70)) - delta_time * 0.0003)
        elif not at_sea and member.get("morale", 100) < 100:
            member["morale"] = min(100, float(member.get("morale", 70)) + delta_time * 0.00015)
        if data.oxygen_percent <= 0:
            member["morale"] = max(5, float(member.get("morale", 70)) - delta_time * 0.0002)
        if member["fatigue"] > 95 and member["morale"] < 20:
            member["health"] = max(0, float(member.get("health", 100)) - delta_time * 0.00002)
    data.crew_morale = sum(float(member.get("morale", 0)) for member in members) / len(members)


def advance_side_mission(data, delta_time: float) -> None:
    """Aktualizuje opcjonalne zadanie poboczne; zaliczenie wymaga powrotu do bazy."""
    if delta_time <= 0:
        return
    state = getattr(data, "campaign_state", {})
    side = state.get("side_mission")
    if not isinstance(side, dict) or side.get("completed"):
        return
    mission_id = side.get("id")
    at_port = (
        math.hypot(data.position_x_nm, data.position_y_nm) <= 0.5
        and data.depth <= 1.0 and data.speed_level == 0
        and data.interior_systems.get("engines") == "ZATRZYMANE"
    )
    if mission_id == "deep_patrol":
        hunted = any(item.get("kind") == "ESCORT" and not item.get("sunk")
                     and item.get("alert_seconds", 0) > 0 for item in data.sonar_contacts)
        if not at_port and 20.0 <= data.depth <= 80.0 and not hunted:
            side["progress_seconds"] = min(600.0, float(side.get("progress_seconds", 0.0)) + delta_time)
        if at_port and float(side.get("progress_seconds", 0.0)) >= 600.0:
            side["completed"] = True
    elif mission_id == "extended_recon":
        discovered = sum(1 for item in data.sonar_contacts
                         if item.get("discovered") or item.get("detected"))
        side["progress"] = min(3, discovered)
        if at_port and discovered >= 3:
            side["completed"] = True
    elif mission_id == "destroy_escort":
        sunk = any(item.get("kind") == "ESCORT" and item.get("sunk")
                   for item in data.sonar_contacts)
        side["progress"] = 1 if sunk else 0
        if at_port and sunk:
            side["completed"] = True


def side_objective_text(data) -> str:
    side = getattr(data, "campaign_state", {}).get("side_mission")
    if not isinstance(side, dict):
        return ""
    if side.get("completed"):
        return f"ZADANIE POBOCZNE: {side.get('name', 'ukończone')} — ZALICZONE"
    mission_id = side.get("id")
    if mission_id == "deep_patrol":
        remaining = max(0, math.ceil((600.0 - float(side.get("progress_seconds", 0.0))) / 60.0))
        return f"POBOCZNE: cichy patrol 20–80 m ({remaining} min) + powrót do portu"
    if mission_id == "extended_recon":
        return f"POBOCZNE: rozpoznanie kontaktów ({int(side.get('progress', 0))}/3) + powrót"
    if mission_id == "destroy_escort":
        return f"POBOCZNE: zatop eskortę ({int(side.get('progress', 0))}/1) + powrót"
    return ""


def record_mission(data, outcome: str) -> None:
    ensure_campaign_data(data)
    state = data.campaign_state
    mission_id = state.get("mission_id", "convoy")
    mission = MISSIONS.get(mission_id, MISSIONS["convoy"])
    side = state.get("side_mission", {})
    side_reward = int(side.get("reward", 0)) if outcome == "WON" and isinstance(side, dict) and side.get("completed") else 0
    reward = (mission["reward"] if outcome == "WON" else 0) + side_reward
    data.money += reward
    state["total_earned"] += reward
    if outcome == "WON":
        state["missions_completed"] += 1
    for member in crew_members(data):
        member["experience"] = int(member.get("experience", 0)) + (1 if outcome == "WON" else 0)
        if outcome == "WON":
            member["skill"] = min(100, float(member.get("skill", 45)) + 1.5)
            member["morale"] = min(100, float(member.get("morale", 75)) + 4)
    elapsed = float(state.get("calendar", {}).get("elapsed_seconds", 0.0))
    state["campaign_day"] = int(elapsed // 86400) + 1
    state["mission_history"].append({
        "day": state.get("campaign_day", 1),
        "mission": mission["name"],
        "outcome": outcome,
        "reward": reward,
        "side_mission": side.get("name") if isinstance(side, dict) and side.get("completed") else None,
        "side_reward": side_reward,
        "hull": round(float(data.hull_integrity), 1),
        "crew": len(crew_members(data)),
    })
    state["mission_selected"] = False


def _button(x, y, w, h, label, active=False, hover_amount=0.0):
    amount = max(0.0, min(1.0, float(hover_amount)))
    expand = 1.5 * amount
    left, right = x - expand, x + w + expand
    bottom, top = y - expand, y + h + expand
    if active:
        color = HOVER
    else:
        color = tuple(
            round(BUTTON[index] + (HOVER[index] - BUTTON[index]) * amount)
            for index in range(3)
        ) + (BUTTON[3],)
    outline = GOLD if amount > 0.05 else (85, 133, 148, 255)
    arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, color)
    arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, outline, 1 + int(amount))
    arcade.draw_text(label, x + w / 2, y + h / 2, TEXT, 12,
                     anchor_x="center", anchor_y="center")


class PortManagementView(arcade.View):
    """Ekran bazy morskiej z pięcioma działającymi sekcjami."""

    def __init__(self, data, return_view):
        super().__init__()
        self.data = data
        self.return_view = return_view
        ensure_campaign_data(data)
        self.tab = "crew"
        members = crew_members(data)
        self.selected_member_id = members[0]["id"] if members else None
        self.message = "Baza gotowa. Wybierz sekcję."
        self.message_color = GOLD
        self.scroll = 0
        self.mouse_x = -1.0
        self.mouse_y = -1.0
        self.hover_target = None
        self.hover_amounts = {}

    def _notify(self, success: bool, message: str):
        self.message = message
        self.message_color = GREEN if success else RED

    def _hire_member(self, officer: bool):
        before = set(self.data.crew)
        success, message = hire_member(self.data, officer)
        if success:
            added = [member_id for member_id in self.data.crew if member_id not in before]
            if added:
                self.selected_member_id = added[-1]
        self._notify(success, message)

    def _dismiss_selected(self):
        success, message = dismiss_member(self.data, self.selected_member_id)
        if success:
            members = crew_members(self.data)
            self.selected_member_id = members[0]["id"] if members else None
        self._notify(success, message)

    def _start_mission(self):
        ensure_campaign_data(self.data)
        total, officers, morale = crew_readiness(self.data)
        if not self.data.captain:
            self._notify(False, "Przed rejsem musisz wyznaczyć kapitana.")
            return
        if total < max(6, int(self.data.crew_capacity * 0.4)):
            self._notify(False, "Za mało marynarzy. Uzupełnij obsadę przed rejsem.")
            return
        if officers < min(2, self.data.officer_capacity):
            self._notify(False, "Rejs wymaga co najmniej dwóch oficerów.")
            return
        previous_contacts = self.data.sonar_contacts
        try:
            from game_core import initialize_sonar_contacts
            self.data.sonar_contacts = []
            initialize_sonar_contacts(self.data)
        except Exception as error:
            self.data.sonar_contacts = previous_contacts
            self._notify(False, f"Nie udało się przygotować kontaktów: {error}")
            return
        wages = max(1, round(sum(int(member.get("salary", 0)) for member in crew_members(self.data)) * 0.1))
        if self.data.money >= wages:
            self.data.money -= wages
            wage_message = f"Rozliczono żołd za rejs: {wages} zł."
        else:
            for member in crew_members(self.data):
                member["morale"] = max(10, int(member.get("morale", 80)) - 12)
            wage_message = "Brak środków na pełny żołd — morale załogi spadło."
        self.data.position_x_nm = 0.0
        self.data.position_y_nm = 0.0
        self.data.heading_degrees = 0.0
        self.data.depth = 0.0
        self.data.speed_level = 0
        self.data.game_minutes = 0.0
        self.data.campaign_state["patrol_start_sea_seconds"] = float(
            self.data.campaign_state.get("sea_seconds", 0.0)
        )
        self.data.autopilot = False
        self.data.waypoint_x_nm = None
        self.data.waypoint_y_nm = None
        self.data.active_torpedoes = []
        self.data.selected_target_id = None
        self.data.active_ping_timer = 0.0
        self.data.self_detectable_timer = 0.0
        self.data.sonar_scan_timer = 0.0
        self.data.combat_events.clear()
        self.data.sonar_mode = "OFF"
        if hasattr(self.return_view, "time_scale"):
            self.return_view.time_scale = 1
        self.data.interior_systems["engines"] = "ZATRZYMANE"
        # Nowy patrol: pozycja geograficzna wraca do nabrzeża, stare pola minowe zostają w poprzednim akwenie.
        port = self.data.current_port or self.data.starting_port or "Gdynia"
        self.data.world_latitude, self.data.world_longitude = port_position(port)
        self.data.campaign_state.update(minefields=[], intel_reports=[], navigation_route=[],
                                        navigation_route_index=0, has_left_port=False,
                                        area_x_nm=0.0, area_y_nm=0.0)
        keep_contacts_at_sea(self.data)
        self.data.world_waypoint_port = None
        self.data.ballast_level = 0.0
        self.data.campaign_state["mission_selected"] = True
        self._notify(True, wage_message)
        self.window.show_view(self.return_view)

    def _actions(self):
        if self.tab == "crew":
            return [
                (30, 82, 205, 42, "ZACIĄG: MARYNARZ", lambda: self._hire_member(False)),
                (245, 82, 205, 42, "ZACIĄG: OFICER", lambda: self._hire_member(True)),
                (460, 82, 175, 42, "AWANSUJ", lambda: self._notify(*promote_member(self.data, self.selected_member_id))),
                (645, 82, 175, 42, "ZWOLNIJ", self._dismiss_selected),
                (830, 82, 220, 42, "ZMIEN STANOWISKO", lambda: self._notify(*assign_role(self.data, self.selected_member_id))),
                (1060, 82, 190, 42, "ZMIEN WACHTĘ", lambda: self._notify(*assign_watch(self.data, self.selected_member_id))),
            ]
        if self.tab == "supplies":
            return [
                (30, 82, 185, 42, "ŻYWNOŚĆ  +10", lambda: self._notify(*buy_supply(self.data, "food"))),
                (225, 82, 185, 42, "ZESTAW NAPR.  +1", lambda: self._notify(*buy_supply(self.data, "spare_parts"))),
                (420, 82, 185, 42, "APTECZKA  +1", lambda: self._notify(*buy_supply(self.data, "medical"))),
                (615, 82, 185, 42, "TORPEDY", lambda: self._notify(*service_ship(self.data, "torpedoes"))),
                (810, 82, 130, 42, "MINA  +1", lambda: self._notify(*buy_supply(self.data, "mines"))),
                (950, 82, 130, 42, "NABOJE  +10", lambda: self._notify(*buy_supply(self.data, "gun_ammo"))),
                (1090, 82, 160, 42, "POMOC MEDYCZNA", lambda: self._notify(*treat_crew(self.data))),
            ]
        if self.tab == "workshop":
            return [
                (30, 82, 180, 42, "KADŁUB", lambda: self._notify(*service_ship(self.data, "hull"))),
                (220, 82, 180, 42, "PALIWO", lambda: self._notify(*service_ship(self.data, "fuel"))),
                (410, 82, 180, 42, "AKUMULATORY", lambda: self._notify(*service_ship(self.data, "battery"))),
                (600, 82, 180, 42, "TLEN", lambda: self._notify(*service_ship(self.data, "oxygen"))),
            ]
        if self.tab == "orders":
            return [
                (30, 82, 220, 42, "ATAK NA KONWÓJ", lambda: self._notify(*choose_mission(self.data, "convoy"))),
                (260, 82, 220, 42, "PATROL BOJOWY", lambda: self._notify(*choose_mission(self.data, "patrol"))),
                (490, 82, 220, 42, "ROZPOZNANIE", lambda: self._notify(*choose_mission(self.data, "recon"))),
                (720, 82, 260, 42, "ZATWIERDŹ I WYJDŹ", self._start_mission),
            ]
        return []

    def _hover_key(self, kind, value):
        return (kind, self.tab, value) if kind == "action" else (kind, value)

    def on_mouse_motion(self, x, y, dx, dy):
        self.mouse_x, self.mouse_y = x, y
        self.hover_target = None
        if 565 <= y <= 607:
            for index, key in enumerate(TAB_KEYS):
                left = 28 + index * 205
                if left <= x <= left + 195:
                    self.hover_target = self._hover_key("tab", key)
                    return
        for bx, by, bw, bh, label, _ in self._actions():
            if bx <= x <= bx + bw and by <= y <= by + bh:
                self.hover_target = self._hover_key("action", label)
                return

    def on_update(self, delta_time):
        blend = min(1.0, max(0.0, delta_time) * 14.0)
        keys = set(self.hover_amounts)
        if self.hover_target is not None:
            keys.add(self.hover_target)
        for key in keys:
            current = self.hover_amounts.get(key, 0.0)
            target = 1.0 if key == self.hover_target else 0.0
            value = current + (target - current) * blend
            if target == 0.0 and value < 0.01:
                self.hover_amounts.pop(key, None)
            else:
                self.hover_amounts[key] = value

    def on_mouse_press(self, x, y, button, modifiers):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        if 565 <= y <= 607:
            for index, key in enumerate(TAB_KEYS):
                left = 28 + index * 205
                if left <= x <= left + 195:
                    self.tab = key
                    self.scroll = 0
                    return
        if self.tab == "crew" and 35 <= x <= 660 and 185 <= y <= 440:
            members = crew_members(self.data)
            row = round((410 - y) / 34)
            index = row + self.scroll
            if 0 <= index < len(members):
                self.selected_member_id = members[index]["id"]
                return
        for bx, by, bw, bh, label, action in self._actions():
            if bx <= x <= bx + bw and by <= y <= by + bh:
                action()
                return
        if self.tab == "workshop" and 1020 <= x <= 1210 and 190 <= y <= 550:
            index = round((440 - y) / 43)
            names = list(self.data.campaign_state["maintenance"])
            if 0 <= index < len(names):
                self._notify(*repair_system(self.data, names[index]))
                return
        if self.tab == "reports" and y < 690:
            self.scroll = max(0, self.scroll + (1 if y < 180 else -1))

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.tab == "crew":
            maximum = max(0, len(crew_members(self.data)) - 7)
        elif self.tab == "reports":
            maximum = max(0, len(self.data.campaign_state["mission_history"]) - 8)
        else:
            maximum = 0
        self.scroll = max(0, min(maximum, self.scroll - int(scroll_y)))

    def on_key_press(self, symbol, modifiers):
        if symbol == arcade.key.ESCAPE:
            self.window.show_view(self.return_view)
        elif symbol in (arcade.key.KEY_1, arcade.key.KEY_2, arcade.key.KEY_3,
                        arcade.key.KEY_4, arcade.key.KEY_5):
            self.tab = TAB_KEYS[symbol - arcade.key.KEY_1]
            self.scroll = 0

    def on_draw(self):
        self.clear()
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, BG)
        arcade.draw_lrbt_rectangle_filled(20, 1260, 620, 700, PANEL)
        arcade.draw_text("BAZA MORSKA  /  CENTRUM DOWODZENIA", 42, 664,
                         TEXT, 23, bold=True)
        arcade.draw_text(
            f"{self.data.boat or 'BRAK OKRĘTU'}   •   {getattr(self.data, 'current_port', None) or self.data.starting_port or 'PORT NIEUSTALONY'}"
            f"   •   STAN KASY: {self.data.money:,} ZŁ".replace(",", " "),
            42, 638, MUTED, 12)
        for index, (key, label) in enumerate(zip(TAB_KEYS, TABS)):
            hover = self.hover_amounts.get(self._hover_key("tab", key), 0.0)
            _button(28 + index * 205, 565, 195, 42, label,
                    self.tab == key, hover)
        arcade.draw_lrbt_rectangle_filled(20, 1260, 145, 548, PANEL)
        arcade.draw_lrbt_rectangle_filled(20, 1260, 18, 126, PANEL)
        self._draw_content()
        for x, y, w, h, label, _ in self._actions():
            hover = self.hover_amounts.get(self._hover_key("action", label), 0.0)
            _button(x, y, w, h, label, hover_amount=hover)
        arcade.draw_text(self.message, 42, 40, self.message_color, 13)
        arcade.draw_text("1–5: sekcje   •   ESC: powrót do rejsu", 1235, 40,
                         MUTED, 11, anchor_x="right")

    def _draw_content(self):
        data = self.data
        state = data.campaign_state
        if self.tab == "crew":
            members = crew_members(data)
            total, officers, morale = crew_readiness(data)
            arcade.draw_text("EWIDENCJA ZAŁOGI", 42, 515, TEXT, 18, bold=True)
            arcade.draw_text(
                f"Stan osobowy: {total}/{data.crew_capacity}    Oficerowie: {officers}/{data.officer_capacity}"
                f"    Średnie morale: {morale:.0f}%",
                42, 485, MUTED, 12)
            arcade.draw_text("WYBIERZ OSOBĘ, ABY OTWORZYĆ KARTĘ PERSONALNĄ", 42, 455, GOLD, 10)
            arcade.draw_lrbt_rectangle_filled(35, 660, 185, 440, (8, 28, 41, 255))
            for row, member in enumerate(members[self.scroll:self.scroll + 7]):
                y = 410 - row * 34
                active = member["id"] == self.selected_member_id
                arcade.draw_lrbt_rectangle_filled(
                    42, 653, y - 7, y + 23, PANEL_ALT if active else (9, 30, 43, 255))
                kind = "OF." if member.get("officer") else "MAR."
                arcade.draw_text(
                    f"{kind}  {member.get('rank', '—')} {member.get('name', '—')}",
                    54, y + 2, GOLD if member.get("officer") else TEXT,
                    10, bold=bool(member.get("officer")))
                arcade.draw_text(str(member.get("role", "—")), 640, y + 2,
                                 MUTED, 10, anchor_x="right")
            selected = next(
                (member for member in members if member["id"] == self.selected_member_id),
                None,
            )
            arcade.draw_lrbt_rectangle_filled(680, 1225, 185, 440, PANEL_ALT)
            if selected:
                initials = "".join(part[0] for part in str(selected.get("name", "?")).split()[:2]).upper()
                avatar_color = GOLD if selected.get("officer") else BUTTON
                arcade.draw_circle_filled(745, 365, 43, avatar_color)
                arcade.draw_text(initials, 745, 355, BG, 22, bold=True, anchor_x="center")
                arcade.draw_text(str(selected.get("name", "Nieznany")), 810, 405,
                                 TEXT, 18, bold=True)
                arcade.draw_text(
                    f"{selected.get('rank', '—')}  •  {selected.get('role', '—')}",
                    810, 378, GOLD if selected.get("officer") else MUTED, 12)
                arcade.draw_text(
                    "OFICER" if selected.get("officer") else "MARYNARZ",
                    810, 353, GOLD if selected.get("officer") else MUTED, 10, bold=True)
                arcade.draw_lrbt_rectangle_filled(710, 1195, 325, 327, (75, 105, 118, 255))
                stats = (
                    ("Specjalizacja", selected.get("specialty", "ogólna")),
                    ("Doświadczenie", str(selected.get("experience", 0))),
                    ("Umiejętności", f"{selected.get('skill', 0):.0f}%"),
                    ("Morale", f"{selected.get('morale', 0):.0f}%"),
                    ("Zmęczenie", f"{selected.get('fatigue', 0):.0f}%"),
                    ("Zdrowie", f"{selected.get('health', 100):.0f}%"),
                    ("Żołd / rejs", f"{selected.get('salary', 0)} zł"),
                    ("Przydzielona wachta", selected.get("assigned_watch", selected.get("watch", "automatyczna"))),
                )
                for index, (label, value) in enumerate(stats):
                    column = index % 2
                    row = index // 2
                    x = 715 + column * 245
                    y = 300 - row * 28
                    arcade.draw_text(label, x, y, MUTED, 10)
                    arcade.draw_text(str(value), x, y - 13, TEXT, 12, bold=True)
            else:
                arcade.draw_text("BRAK WYBRANEGO CZŁONKA ZAŁOGI", 952, 315,
                                 MUTED, 13, anchor_x="center")
            arcade.draw_text("Żołd jest rozliczany przy rozpoczęciu kolejnego rejsu.",
                             42, 170, MUTED, 11)
        elif self.tab == "supplies":
            arcade.draw_text("MAGAZYN I ZAOPATRZENIE", 42, 515, TEXT, 18, bold=True)
            supplies = state["supplies"]
            inventory = ensure_inventory(data)
            lines = (
                ("Żywność", f"{supplies.get('food', 0)} racji", "Koszt: 90 zł / 10 racji"),
                ("Zestawy naprawcze", f"{inventory['zestawy naprawcze']}", "Koszt: 180 zł / zestaw"),
                ("Apteczki", f"{inventory['apteczki']}", "Koszt: 120 zł / sztuka"),
                ("Miny morskie", f"{inventory['miny morskie']}", "Koszt: 150 zł / sztuka"),
                ("Naboje do działa", f"{data.gun_ammo}", "Koszt: 150 zł / 10 sztuk"),
                ("Torpedy", f"{data.torpedos_in_magazine}/{data.max_torpedo_in_magazine}", "Koszt: 100 zł / sztuka"),
                ("Paliwo", f"{data.fuel_percent:.0f}%", "Uzupełnianie dostępne w warsztacie"),
                ("Akumulatory", f"{data.battery_percent:.0f}%", "Ładowanie dostępne w warsztacie"),
                ("Tlen", f"{data.oxygen_percent:.0f}%", "Uzupełnianie dostępne w warsztacie"),
            )
            for index, (label, value, note) in enumerate(lines):
                y = 462 - index * 36
                arcade.draw_text(label, 55, y, TEXT, 14)
                arcade.draw_text(value, 490, y, GOLD, 14, bold=True)
                arcade.draw_text(note, 700, y, MUTED, 12)
        elif self.tab == "workshop":
            arcade.draw_text("STAN TECHNICZNY I NAPRAWY", 42, 515, TEXT, 18, bold=True)
            arcade.draw_text("Kliknij wybrany system, aby zużyć zestaw naprawczy i naprawić go.",
                             42, 485, MUTED, 12)
            names = list(state["maintenance"])
            for index, name in enumerate(names):
                y = 440 - index * 43
                health = max(0, min(100, float(state["maintenance"][name])))
                color = GREEN if health >= 70 else GOLD if health >= 35 else RED
                arcade.draw_text(name, 55, y, TEXT, 13)
                arcade.draw_lrbt_rectangle_filled(500, 930, y, y + 12, (35, 55, 66, 255))
                if health:
                    arcade.draw_lrbt_rectangle_filled(500, 500 + 430 * health / 100, y,
                                                       y + 12, color)
                arcade.draw_text(f"{health:.0f}%", 950, y, color, 12)
                _button(1030, y - 8, 170, 30, "NAPRAW  (+35%)")
            arcade.draw_text(
                f"Kadłub: {data.hull_integrity:.0f}%   •   Paliwo: {data.fuel_percent:.0f}%"
                f"   •   Bateria: {data.battery_percent:.0f}%   •   Tlen: {data.oxygen_percent:.0f}%"
                f"   •   Zestawy naprawcze: {ensure_inventory(data)['zestawy naprawcze']}",
                42, 170, MUTED, 12)
        elif self.tab == "orders":
            mission_id = state.get("mission_id", "convoy")
            arcade.draw_text("TABLICA ROZKAZÓW", 42, 515, TEXT, 18, bold=True)
            arcade.draw_text("Wybierz kontrakt przed wyjściem w morze.", 42, 485, MUTED, 12)
            for index, (key, mission) in enumerate(MISSIONS.items()):
                y = 420 - index * 95
                active = key == mission_id
                arcade.draw_lrbt_rectangle_filled(40, 1215, y - 20, y + 48,
                                                   PANEL_ALT if active else (9, 30, 43, 255))
                arcade.draw_text(mission["name"], 60, y + 20, GOLD if active else TEXT, 15, bold=True)
                arcade.draw_text(mission["brief"], 60, y - 5, MUTED, 11)
                arcade.draw_text(
                    f"NAGRODA: {mission['reward']} ZŁ   •   RYZYKO: {mission['risk']}",
                    870, y + 8, TEXT, 11)
            arcade.draw_text("Uwaga: warianty patrolu i rozpoznania są kontraktami kampanii; ich cele są rozliczane po powrocie.",
                             42, 170, GOLD, 10)
        elif self.tab == "reports":
            history = list(reversed(state["mission_history"]))
            arcade.draw_text("DZIENNIK KAMPANII", 42, 515, TEXT, 18, bold=True)
            arcade.draw_text(
                f"Ukończone misje: {state['missions_completed']}   •   Łączne nagrody: {state['total_earned']} zł"
                f"   •   Dzień kampanii: {state['campaign_day']}",
                42, 485, MUTED, 12)
            if not history:
                arcade.draw_text("Brak raportów. Pierwszy raport pojawi się po zakończeniu misji.",
                                 55, 420, GOLD, 13)
            for row, report in enumerate(history[self.scroll:self.scroll + 8]):
                y = 430 - row * 42
                result = "SUKCES" if report.get("outcome") == "WON" else "NIEPOWODZENIE"
                color = GREEN if report.get("outcome") == "WON" else RED
                arcade.draw_text(
                    f"Dzień {report.get('day', '?')}  •  {report.get('mission', 'Misja')}  •  {result}",
                    55, y, color, 12)
                arcade.draw_text(
                    f"Nagroda: {report.get('reward', 0)} zł   •   Kadłub: {report.get('hull', 0)}%"
                    f"   •   Załoga: {report.get('crew', 0)}",
                    690, y, MUTED, 11)
