"""Obsługa załadunku i zalewania wyrzutni torpedowych."""


def ensure_torpedo_state(data):
    state = data.campaign_state.setdefault("torpedo_tubes", {})
    if not isinstance(state, dict):
        state = {}
        data.campaign_state["torpedo_tubes"] = state
    for side, capacity in (("bow", data.front_torpedo_launchers), ("stern", data.back_torpedo_launchers)):
        capacity = max(0, int(capacity))
        loaded = state.get(f"{side}_loaded")
        flooded = state.get(f"{side}_flooded")
        if not isinstance(loaded, int) or isinstance(loaded, bool):
            loaded = capacity
        if not isinstance(flooded, int) or isinstance(flooded, bool):
            flooded = 0
        loaded = max(0, min(capacity, loaded))
        flooded = max(0, min(loaded, flooded))
        state[f"{side}_loaded"] = loaded
        state[f"{side}_flooded"] = flooded
    return state


def tube_status(data):
    state = ensure_torpedo_state(data)
    loaded = state["bow_loaded"] + state["stern_loaded"]
    flooded = state["bow_flooded"] + state["stern_flooded"]
    reserve = max(0, int(data.torpedos_in_magazine) - loaded)
    return {"loaded": loaded, "flooded": flooded, "reserve": reserve,
            "bow_loaded": state["bow_loaded"], "bow_flooded": state["bow_flooded"],
            "stern_loaded": state["stern_loaded"], "stern_flooded": state["stern_flooded"]}


def _side(launcher):
    return "stern" if str(launcher).upper() in ("RUFA", "STERN", "AFT") else "bow"


def can_reload_torpedo(data, launcher="DZIÓB"):
    """Sprawdza możliwość przeładunku bez zmieniania stanu wyrzutni."""
    state = ensure_torpedo_state(data)
    side = _side(launcher)
    capacity = data.back_torpedo_launchers if side == "stern" else data.front_torpedo_launchers
    if capacity <= 0:
        return False, "Ten okręt nie ma wyrzutni w tej części."
    if state[f"{side}_loaded"] >= capacity:
        return False, f"Wyrzutnie {'rufowe' if side == 'stern' else 'dziobowe'} są pełne."
    if tube_status(data)["reserve"] <= 0:
        return False, "Brak torped w zapasie. Wróć do portu po zaopatrzenie."
    return True, "Można rozpocząć ręczny przeładunek."


def reload_torpedo(data, launcher="DZIÓB"):
    """Kończy ręczny przeładunek jednej torpedy z zapasu do wyrzutni."""
    allowed, message = can_reload_torpedo(data, launcher)
    if not allowed:
        return False, message
    state = ensure_torpedo_state(data)
    side = _side(launcher)
    state[f"{side}_loaded"] += 1
    return True, f"Ręcznie załadowano torpedę do wyrzutni {'rufowej' if side == 'stern' else 'dziobowej'}."


def flood_torpedo_tubes(data, launcher="DZIÓB"):
    """Zalewa wodą jedną grupę wyrzutni przed otwarciem drzwi zewnętrznych."""
    state = ensure_torpedo_state(data)
    side = _side(launcher)
    loaded_key, flooded_key = f"{side}_loaded", f"{side}_flooded"
    loaded = state[loaded_key]
    if loaded <= 0:
        return False, f"Brak załadowanych torped w wyrzutniach {'rufowych' if side == 'stern' else 'dziobowych'}."
    if state[flooded_key] >= loaded:
        return False, "Wyrzutnie są już zalane i wyrównane ciśnieniowo."
    amount = loaded - state[flooded_key]
    state[flooded_key] = loaded
    return True, f"Zalano {amount} wyrzutni {'rufowych' if side == 'stern' else 'dziobowych'}. Gotowe do strzału."


def ready_torpedo(data, launcher):
    state = ensure_torpedo_state(data)
    side = _side(launcher)
    return state[f"{side}_loaded"] > 0 and state[f"{side}_flooded"] > 0


def consume_torpedo_tube(data, launcher):
    """Opróżnia jedną zalaną wyrzutnię po udanym strzale."""
    state = ensure_torpedo_state(data)
    side = _side(launcher)
    loaded_key, flooded_key = f"{side}_loaded", f"{side}_flooded"
    if state[loaded_key] <= 0 or state[flooded_key] <= 0:
        return False
    state[loaded_key] -= 1
    state[flooded_key] -= 1
    return True
