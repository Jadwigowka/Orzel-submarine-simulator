"""Wyposażenie i magazyn pokładowy okrętu.

Stan magazynu jest przechowywany w campaign_state, więc działa ze starymi
zapisami i nie wymaga zmiany formatu pliku zapisu.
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


def ensure_inventory(data):
    state = getattr(data, "campaign_state", None)
    if not isinstance(state, dict):
        data.campaign_state = {}
        state = data.campaign_state
    inventory = state.setdefault("ship_inventory", {})
    if not isinstance(inventory, dict):
        inventory = {}
        state["ship_inventory"] = inventory
    for name, quantity in DEFAULT_INVENTORY.items():
        try:
            inventory[name] = max(0, int(inventory.get(name, quantity)))
        except (TypeError, ValueError):
            inventory[name] = quantity
    return inventory


def inventory_items(data):
    return tuple(sorted(ensure_inventory(data).items()))


def consume_item(data, name, quantity=1):
    if quantity <= 0:
        raise ValueError("Ilość musi być dodatnia.")
    inventory = ensure_inventory(data)
    available = int(inventory.get(name, 0))
    if available < quantity:
        return False
    inventory[name] = available - quantity
    return True


def add_item(data, name, quantity=1):
    if not name or quantity <= 0:
        raise ValueError("Nieprawidłowa nazwa lub ilość.")
    inventory = ensure_inventory(data)
    inventory[name] = max(0, int(inventory.get(name, 0))) + quantity
    return inventory[name]
