"""Prosta symulacja min morskich stawianych przez okręt podwodny."""
import math

from game_core import sink_contact
from ship_inventory import MINES, consume_item, ensure_inventory

MAX_MINES = 20
MINE_TRIGGER_RADIUS_NM = 0.22
MINE_DAMAGE = 100.0


def ensure_mine_inventory(data):
    state = data.campaign_state.setdefault("minefields", [])
    if "mine_inventory" not in data.campaign_state:
        ensure_inventory(data)
    data.campaign_state.setdefault("mines_laid", 0)
    if not isinstance(state, list):
        data.campaign_state["minefields"] = []


def deploy_minefield(data):
    """Stawia pojedynczą minę zewnętrzną; wymaga małej prędkości i zanurzenia."""
    ensure_mine_inventory(data)
    if data.campaign_state["mine_inventory"] <= 0:
        return False, "Brak min w magazynie."
    if float(getattr(data, "depth", 0.0)) > 25.0:
        return False, "Miny można stawiać na małej głębokości (maks. 25 m)."
    if int(getattr(data, "speed_level", 0)) > 1:
        return False, "Zwolnij do prędkości 0–1 przed postawieniem miny."
    if getattr(data, "current_port", None) and math.hypot(
        float(getattr(data, "position_x_nm", 0.0)),
        float(getattr(data, "position_y_nm", 0.0))
    ) < 0.25:
        return False, "Nie można stawiać min w porcie."
    mine = {
        "x_nm": float(data.position_x_nm),
        "y_nm": float(data.position_y_nm),
        "armed": True,
        "triggered": False,
        "age_seconds": 0.0,
    }
    data.campaign_state["minefields"].append(mine)
    consume_item(data, MINES)
    data.campaign_state["mines_laid"] += 1
    return True, f"Postawiono minę morską. Pozostało: {data.campaign_state['mine_inventory']}."


def advance_minefields(data, delta_seconds):
    """Aktualizuje uzbrojenie i detonację min w pobliżu jednostek przeciwnika."""
    ensure_mine_inventory(data)
    dt = max(0.0, float(delta_seconds))
    mines = data.campaign_state["minefields"]
    for mine in mines:
        if mine.get("triggered"):
            continue
        mine["age_seconds"] = float(mine.get("age_seconds", 0.0)) + dt
        if mine["age_seconds"] < 2.0:
            continue
        for contact in getattr(data, "sonar_contacts", []):
            if contact.get("sunk") or contact.get("kind") not in ("MERCHANT", "ESCORT"):
                continue
            distance = math.hypot(
                float(contact.get("x_nm", 0.0)) - mine["x_nm"],
                float(contact.get("y_nm", 0.0)) - mine["y_nm"]
            )
            if distance <= MINE_TRIGGER_RADIUS_NM:
                contact["hull_percent"] = max(
                    0.0, float(contact.get("hull_percent", 100.0)) - MINE_DAMAGE
                )
                if contact["hull_percent"] <= 0:
                    sink_contact(data, contact)
                mine["triggered"] = True
                mine["triggered_by"] = contact.get("id")
                data.combat_events.append({
                    "kind": "MINE_HIT",
                    "x_nm": mine["x_nm"],
                    "y_nm": mine["y_nm"],
                    "target_id": contact.get("id"),
                    "sunk": bool(contact.get("sunk")),
                })
                break
