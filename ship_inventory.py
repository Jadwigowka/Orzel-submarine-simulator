"""Wyposażenie i magazyn pokładowy okrętu.

Stan magazynu jest przechowywany w campaign_state, więc działa ze starymi
zapisami i nie wymaga zmiany formatu pliku zapisu.

Każdy przedmiot ma jeden licznik. Wcześniej apteczki, części i miny istniały
w dwóch niezależnych miejscach, więc ekwipunek nie pokazywał zużycia.
"""

DEFAULT_INVENTORY = {
    "pistolety VIS": 12,
    "amunicja 9 mm": 240,
    "flary sygnałowe": 6,
    "apteczki": 4,
    "zestawy naprawcze": 6,
    "narzędzia": 12,
    "miny morskie": 8,
}
MINES = "miny morskie"
# Dawne liczniki zaopatrzenia, przenoszone do magazynu przy pierwszym użyciu.
LEGACY_SUPPLIES = {"medical": "apteczki", "spare_parts": "zestawy naprawcze"}
LEGACY_INVENTORY = {"broń osobista": "pistolety VIS", "amunicja strzelecka": "amunicja 9 mm"}
WEAPON_NAME = "VIS wz. 35"
WEAPON_STOCK = "pistolety VIS"
AMMO_STOCK = "amunicja 9 mm"
MAGAZINE_CAPACITY = 8


def _quantity(value, default):
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return default


def ensure_inventory(data):
    state = getattr(data, "campaign_state", None)
    if not isinstance(state, dict):
        data.campaign_state = {}
        state = data.campaign_state
    inventory = state.setdefault("ship_inventory", {})
    if not isinstance(inventory, dict):
        inventory = {}
        state["ship_inventory"] = inventory
    for old_name, new_name in LEGACY_INVENTORY.items():
        if old_name in inventory:
            if new_name not in inventory:
                inventory[new_name] = _quantity(inventory[old_name], DEFAULT_INVENTORY[new_name])
            inventory.pop(old_name, None)
    supplies = state.get("supplies")
    if isinstance(supplies, dict):
        for old_key, name in LEGACY_SUPPLIES.items():
            if old_key in supplies:
                # Licznik zaopatrzenia był tym, który faktycznie się zużywał.
                inventory[name] = _quantity(supplies.pop(old_key), DEFAULT_INVENTORY[name])
    for name, quantity in DEFAULT_INVENTORY.items():
        inventory[name] = _quantity(inventory.get(name, quantity), quantity)
    # O liczbie min decyduje moduł minowania; magazyn pokazuje ten sam stan.
    state["mine_inventory"] = _quantity(state.get("mine_inventory", inventory[MINES]), inventory[MINES])
    inventory[MINES] = state["mine_inventory"]
    return inventory


def inventory_items(data):
    return tuple(sorted(ensure_inventory(data).items()))


def _store(data, name, quantity):
    inventory = ensure_inventory(data)
    inventory[name] = quantity
    if name == MINES:
        data.campaign_state["mine_inventory"] = quantity


def consume_item(data, name, quantity=1):
    if quantity <= 0:
        raise ValueError("Ilość musi być dodatnia.")
    available = int(ensure_inventory(data).get(name, 0))
    if available < quantity:
        return False
    _store(data, name, available - quantity)
    return True


def add_item(data, name, quantity=1):
    if not name or quantity <= 0:
        raise ValueError("Nieprawidłowa nazwa lub ilość.")
    total = max(0, int(ensure_inventory(data).get(name, 0))) + quantity
    _store(data, name, total)
    return total


def weapon_state(data):
    """Trwały stan broni osobistej gracza; zapas pozostaje w magazynie okrętu."""
    ensure_inventory(data)
    equipment = data.campaign_state.setdefault("player_equipment", {})
    if not isinstance(equipment, dict):
        equipment = {}
        data.campaign_state["player_equipment"] = equipment
    weapon = equipment.get("weapon")
    if weapon not in (None, WEAPON_NAME):
        weapon = None
    equipment["weapon"] = weapon
    equipment["magazine"] = min(MAGAZINE_CAPACITY, _quantity(equipment.get("magazine", 0), 0))
    equipment["cooldown"] = max(0.0, float(equipment.get("cooldown", 0.0) or 0.0))
    equipment["shot_flash"] = max(0.0, float(equipment.get("shot_flash", 0.0) or 0.0))
    return equipment


def equip_vis(data):
    equipment = weapon_state(data)
    inventory = ensure_inventory(data)
    if equipment["weapon"] == WEAPON_NAME:
        return True, "VIS wz. 35 jest już dobyty."
    if inventory.get(WEAPON_STOCK, 0) <= 0:
        return False, "W magazynie nie ma pistoletu VIS."
    equipment["weapon"] = WEAPON_NAME
    if equipment["magazine"] <= 0:
        return reload_vis(data)
    return True, "Dobyto pistolet VIS wz. 35."


def holster_weapon(data):
    equipment = weapon_state(data)
    if equipment["weapon"] is None:
        return False, "Broń jest już schowana."
    equipment["weapon"] = None
    equipment["shot_flash"] = 0.0
    return True, "Schowano pistolet VIS."


def reload_vis(data):
    equipment = weapon_state(data)
    if equipment["weapon"] != WEAPON_NAME:
        return False, "Najpierw dobądź pistolet VIS."
    missing = MAGAZINE_CAPACITY - equipment["magazine"]
    available = ensure_inventory(data).get(AMMO_STOCK, 0)
    amount = min(missing, available)
    if amount <= 0:
        return False, "Magazynek jest pełny albo brak amunicji 9 mm."
    consume_item(data, AMMO_STOCK, amount)
    equipment["magazine"] += amount
    return True, f"Załadowano {amount} nabojów. Magazynek: {equipment['magazine']}/{MAGAZINE_CAPACITY}."


def fire_vis(data):
    equipment = weapon_state(data)
    if equipment["weapon"] != WEAPON_NAME:
        return False, "Broń nie jest dobyta. Otwórz TAB i wybierz VIS."
    if equipment["cooldown"] > 0.0:
        return False, "VIS: mechanizm nie jest jeszcze gotowy."
    if equipment["magazine"] <= 0:
        return False, "VIS: pusty magazynek. Naciśnij R, aby przeładować."
    equipment["magazine"] -= 1
    equipment["cooldown"] = 0.28
    equipment["shot_flash"] = 0.12
    equipment["shots_fired"] = int(equipment.get("shots_fired", 0)) + 1
    world = data.campaign_state.setdefault("world", {})
    world["noise_level"] = min(10.0, float(world.get("noise_level", 0.0)) + 2.5)
    return True, f"VIS: strzał. Amunicja {equipment['magazine']}/{MAGAZINE_CAPACITY}."


def advance_personal_weapon(data, delta_time):
    """Przesuwa mechanikę broni według czasu symulacji (np. cooldown)."""
    equipment = weapon_state(data)
    dt = max(0.0, float(delta_time))
    equipment["cooldown"] = max(0.0, equipment["cooldown"] - dt)


def advance_personal_weapon_visual(data, delta_time):
    """Przesuwa błysk i odrzut według czasu rzeczywistego, nie przyspieszenia kampanii."""
    equipment = weapon_state(data)
    dt = max(0.0, float(delta_time))
    equipment["shot_flash"] = max(0.0, equipment["shot_flash"] - dt)
