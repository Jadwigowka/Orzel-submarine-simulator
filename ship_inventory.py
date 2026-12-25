"""Wyposażenie i magazyn pokładowy okrętu.

Stan magazynu jest przechowywany w campaign_state, więc działa ze starymi
zapisami i nie wymaga zmiany formatu pliku zapisu.

Każdy przedmiot ma jeden licznik. Wcześniej apteczki, części i miny istniały
w dwóch niezależnych miejscach, więc ekwipunek nie pokazywał zużycia.
"""

DEFAULT_INVENTORY = {
    "broń osobista": 12,
    "amunicja strzelecka": 240,
    "flary sygnałowe": 6,
    "apteczki": 4,
    "zestawy naprawcze": 6,
    "narzędzia": 12,
    "miny morskie": 8,
}
MINES = "miny morskie"
# Dawne liczniki zaopatrzenia, przenoszone do magazynu przy pierwszym użyciu.
LEGACY_SUPPLIES = {"medical": "apteczki", "spare_parts": "zestawy naprawcze"}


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
