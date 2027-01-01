"""Model uszkodzeń przestrzennych kadłuba i zalewania przedziałów."""
from __future__ import annotations

import math

COMPARTMENTS = (
    ("stern_electric", "Przedział rufowy — silniki elektryczne", -15.0, -10.0),
    ("diesel_room", "Maszynownia — silniki diesla", -10.0, -5.0),
    ("petty_battery", "Przedział podoficerski — akumulatory II", -5.0, -1.5),
    ("control_room", "Centrala nawigacyjna", -1.5, 4.0),
    ("officer_battery", "Przedział oficerski — akumulatory I", 4.0, 8.5),
    ("bow_torpedo", "Przedział torpedowy dziobowy", 8.5, 15.0),
)
COMPARTMENT_KEYS = tuple(item[0] for item in COMPARTMENTS)
_LABELS = {item[0]: item[1] for item in COMPARTMENTS}
_ADJACENT = tuple(zip(COMPARTMENT_KEYS, COMPARTMENT_KEYS[1:]))


def _finite_percent(value, default):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(number):
        return default
    return max(0.0, min(100.0, number))


def ensure_damage_state(data):
    state = getattr(data, "campaign_state", None)
    if not isinstance(state, dict):
        data.campaign_state = {}
        state = data.campaign_state
    damage = state.setdefault("compartment_damage", {})
    if not isinstance(damage, dict):
        damage = {}
        state["compartment_damage"] = damage
    integrity = _finite_percent(getattr(data, "hull_integrity", 100.0), 100.0)
    flooding = _finite_percent(getattr(data, "flooding_percent", 0.0), 0.0)
    for key in COMPARTMENT_KEYS:
        section = damage.setdefault(key, {})
        if not isinstance(section, dict):
            section = {}
            damage[key] = section
        section["integrity"] = _finite_percent(section.get("integrity", integrity), integrity)
        section["flooding"] = _finite_percent(section.get("flooding", flooding), flooding)
        try:
            leak_rate = float(section.get("leak_rate", 0.0))
        except (TypeError, ValueError, OverflowError):
            leak_rate = 0.0
        section["leak_rate"] = max(0.0, min(0.05, leak_rate)) if math.isfinite(leak_rate) else 0.0

    # Zachowaj starsze zapisy i naprawy, które wcześniej zmieniały tylko agregat.
    average_integrity = sum(damage[key]["integrity"] for key in COMPARTMENT_KEYS) / len(COMPARTMENT_KEYS)
    average_flooding = sum(damage[key]["flooding"] for key in COMPARTMENT_KEYS) / len(COMPARTMENT_KEYS)
    integrity_delta = integrity - average_integrity
    flooding_delta = flooding - average_flooding
    if abs(integrity_delta) > 0.01:
        for key in COMPARTMENT_KEYS:
            damage[key]["integrity"] = _finite_percent(damage[key]["integrity"] + integrity_delta, integrity)
    if abs(flooding_delta) > 0.01:
        for key in COMPARTMENT_KEYS:
            damage[key]["flooding"] = _finite_percent(damage[key]["flooding"] + flooding_delta, flooding)
    return damage


def compartment_for_contact(data, contact):
    """Przypisuje trafienie do sekcji na podstawie kierunku, z którego nadchodzi."""
    dx = float(contact.get("x_nm", data.position_x_nm)) - float(data.position_x_nm)
    dy = float(contact.get("y_nm", data.position_y_nm)) - float(data.position_y_nm)
    bearing = math.degrees(math.atan2(-dy, dx)) % 360.0
    relative = (bearing - float(data.heading_degrees) + 180.0) % 360.0 - 180.0
    if abs(relative) <= 55.0:
        return "bow_torpedo"
    if abs(relative) >= 125.0:
        return "stern_electric"
    if relative >= 0.0:
        return "diesel_room"
    return "control_room"


def apply_compartment_hit(data, hull_damage=0.0, flooding=0.0, compartment=None, damage=None):
    """Nakłada lokalne uszkodzenie; agregat kadłuba nadal liczy średnią okrętu."""
    if compartment is not None and compartment not in COMPARTMENT_KEYS:
        raise ValueError(f"Nieznany przedział okrętu: {compartment!r}")
    damage = damage if isinstance(damage, dict) else ensure_damage_state(data)
    targets = COMPARTMENT_KEYS if compartment is None else (compartment,)
    scale = 1.0 if compartment is None else float(len(COMPARTMENT_KEYS))
    for key in targets:
        section = damage[key]
        section["integrity"] = _finite_percent(
            section["integrity"] - max(0.0, float(hull_damage)) * scale, 100.0
        )
        section["flooding"] = _finite_percent(
            section["flooding"] + max(0.0, float(flooding)) * scale, 0.0
        )
        section["leak_rate"] = max(
            section["leak_rate"],
            (100.0 - section["integrity"]) * 0.0002,
        )


def advance_compartment_flooding(data, delta_time, pump_rate=0.0):
    """Rozprowadza wodę między sąsiednimi sekcjami i odpompowuje ją lokalnie."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("Czas symulacji musi być skończony i nieujemny.")
    damage = ensure_damage_state(data)
    current_average = sum(damage[key]["flooding"] for key in COMPARTMENT_KEYS) / len(COMPARTMENT_KEYS)
    external_value = _finite_percent(getattr(data, "flooding_percent", current_average), current_average)
    difference = external_value - current_average
    if abs(difference) > 0.01:
        for key in COMPARTMENT_KEYS:
            damage[key]["flooding"] = _finite_percent(damage[key]["flooding"] + difference, 0.0)

    transfers = {key: 0.0 for key in COMPARTMENT_KEYS}
    for left, right in _ADJACENT:
        a, b = damage[left]["flooding"], damage[right]["flooding"]
        difference = a - b
        if abs(difference) <= 10.0:
            continue
        amount = min((abs(difference) - 10.0) * 0.00015 * delta_time,
                     abs(difference) * 0.25)
        source, target = (left, right) if difference > 0 else (right, left)
        transfers[source] -= amount
        transfers[target] += amount

    if isinstance(pump_rate, dict):
        pump_rates = {
            key: max(0.0, float(pump_rate.get(key, 0.0)))
            for key in COMPARTMENT_KEYS
        }
    else:
        legacy_rate = max(0.0, float(pump_rate))
        pump_rates = {key: legacy_rate for key in COMPARTMENT_KEYS}
    for key in COMPARTMENT_KEYS:
        section = damage[key]
        leak = section["leak_rate"] * delta_time
        pump = pump_rates[key] * delta_time
        section["flooding"] = _finite_percent(section["flooding"] + transfers[key] + leak - pump, 0.0)
    data.flooding_percent = sum(damage[key]["flooding"] for key in COMPARTMENT_KEYS) / len(COMPARTMENT_KEYS)
    return damage


def repair_compartments(data, amount=20.0):
    """Naprawia lokalne poszycie i ogranicza przecieki w całym okręcie."""
    damage = ensure_damage_state(data)
    restored = 0.0
    for key in COMPARTMENT_KEYS:
        section = damage[key]
        before = section["integrity"]
        section["integrity"] = min(100.0, before + max(0.0, float(amount)))
        restored += section["integrity"] - before
        section["leak_rate"] = max(0.0, (100.0 - section["integrity"]) * 0.0002)
    average = sum(damage[key]["integrity"] for key in COMPARTMENT_KEYS) / len(COMPARTMENT_KEYS)
    data.hull_integrity = average
    return restored


def damage_summary(data):
    damage = ensure_damage_state(data)
    return tuple({
        "key": key,
        "label": _LABELS[key],
        "integrity": damage[key]["integrity"],
        "flooding": damage[key]["flooding"],
    } for key in COMPARTMENT_KEYS)
