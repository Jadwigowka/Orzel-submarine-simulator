"""Integracja napraw okrętu ze wspólnym schedulerem zadań załogi."""
from __future__ import annotations

import math

from crew_task_scheduler import CrewTaskError
from pump_system import get_crew_task_scheduler, save_crew_task_scheduler
from ship_inventory import consume_item, add_item, ensure_inventory


REPAIR_TASK_TYPE = "repair"
HULL_REPAIR_TASK_TYPE = "hull_repair"
REPAIR_DURATION_SECONDS = 60.0
HULL_REPAIR_DURATION_SECONDS = 90.0
MIN_REPAIR_HEALTH = 20.0
MAX_REPAIR_FATIGUE = 95.0

SYSTEM_SPECIALTIES = {
    "Silniki diesla": ("mechanika",),
    "Silniki elektryczne": ("mechanika",),
    "Akumulatory": ("mechanika",),
    "Hydraulika": ("mechanika",),
    "Pompy": ("mechanika",),
    "Peryskop": ("mechanika",),
    "Hydrofony": ("sonar",),
    "Radiostacja": ("łączność",),
    "Wyrzutnie torped": ("uzbrojenie",),
}


def _number(value, default=0.0):
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return result if math.isfinite(result) else default


def _crew_condition(member):
    health = max(0.0, min(100.0, _number(member.get("health", 100.0), 100.0)))
    fatigue = max(0.0, min(100.0, _number(
        member.get("fatigue", member.get("fatigue_level", 0.0)), 0.0
    )))
    skill = max(0.0, min(100.0, _number(member.get("skill", 45.0), 45.0)))
    available = member.get("available", True) is not False
    return health, fatigue, skill, available


def _has_required_specialties(member, task):
    required = set(task.get("required_specialties", ()))
    specialties = member.get("specialties", ())
    if isinstance(specialties, str):
        specialties = (specialties,)
    available = {str(item) for item in specialties if str(item)}
    for field in ("specialty", "role"):
        value = member.get(field)
        if value:
            available.add(str(value))
    return required.issubset(available)


def _eligible_crew(scheduler, task_id):
    candidates = []
    for crew_id in scheduler.available_crew(task_id):
        member = scheduler.crew.get(crew_id)
        if not isinstance(member, dict):
            continue
        health, fatigue, skill, available = _crew_condition(member)
        if not available or health < MIN_REPAIR_HEALTH or fatigue >= MAX_REPAIR_FATIGUE:
            continue
        # Umiejętności nie zastępują specjalizacji: wpływają na tempo pracy.
        efficiency = (
            (0.5 + skill / 100.0)
            * (0.5 + health / 200.0)
            * max(0.25, 1.0 - fatigue / 125.0)
        )
        candidates.append((efficiency, fatigue, str(crew_id), crew_id))
    return sorted(candidates, key=lambda item: (-item[0], item[1], item[2]))


def _active_task(scheduler, task_type, target):
    return next((
        task for task in scheduler.list_tasks(states=("queued", "assigned", "running", "paused"))
        if task["task_type"] == task_type and task["target"] == target
    ), None)


def _next_task_id(scheduler):
    number = 1
    while f"repair-{number}" in scheduler.tasks:
        number += 1
    return f"repair-{number}"


def _reserve_cost(data, money, kit_count=1):
    inventory = ensure_inventory(data)
    if inventory.get("zestawy naprawcze", 0) < kit_count:
        return False, "Brak zestawów naprawczych w magazynie."
    if data.money < money:
        return False, f"Naprawa wymaga {money} zł."
    if kit_count and not consume_item(data, "zestawy naprawcze", kit_count):
        return False, "Nie udało się zarezerwować zestawu naprawczego."
    data.money -= money
    return True, ""


def _enqueue_repair(data, task_type, target, specialties, duration, metadata,
                    money=0, kit_count=1):
    scheduler = get_crew_task_scheduler(data)
    existing = _active_task(scheduler, task_type, target)
    if existing is None and task_type == HULL_REPAIR_TASK_TYPE:
        existing = next((
            task for task in scheduler.list_tasks(states=("queued", "assigned", "running", "paused"))
            if task["task_type"] == HULL_REPAIR_TASK_TYPE
        ), None)
    if existing is not None:
        return True, f"Naprawa {existing['target']} jest już w kolejce lub trwa."
    inventory = ensure_inventory(data)
    if inventory.get("zestawy naprawcze", 0) < kit_count:
        return False, "Brak zestawów naprawczych w magazynie."
    if data.money < money:
        return False, f"Naprawa wymaga {money} zł."
    task_id = _next_task_id(scheduler)
    try:
        scheduler.add_task(
            task_id,
            task_type,
            target,
            required_specialties=specialties,
            priority=90 if task_type == HULL_REPAIR_TASK_TYPE else 60,
            duration=duration,
            interruptible=True,
            metadata={
                **metadata,
                "reserved_money": int(money),
                "reserved_kits": int(kit_count),
                "resources_reserved": False,
                "completion_applied": False,
            },
        )
    except (CrewTaskError, TypeError, ValueError):
        raise
    save_crew_task_scheduler(data, scheduler)
    return True, f"Zlecono naprawę: {target}. Oczekiwanie na wykwalifikowanego marynarza."


def schedule_system_repair(data, system):
    from campaign_management import ensure_campaign_data

    ensure_campaign_data(data)
    maintenance = data.campaign_state["maintenance"]
    if system not in maintenance:
        return False, "Nieznany system okrętu."
    current = max(0.0, min(100.0, _number(maintenance[system], 100.0)))
    missing = math.ceil(100.0 - current)
    if missing <= 0:
        return False, "Ten system nie wymaga naprawy."
    if system not in SYSTEM_SPECIALTIES:
        return False, "Brak przypisanej specjalizacji dla tego systemu."
    restored = min(35, missing)
    cost = restored * 12
    return _enqueue_repair(
        data, REPAIR_TASK_TYPE, system, SYSTEM_SPECIALTIES[system],
        REPAIR_DURATION_SECONDS,
        {"repair_kind": "maintenance", "system": system, "restored": restored},
        money=cost,
    )


def schedule_field_repair(data):
    from campaign_management import ensure_campaign_data

    ensure_campaign_data(data)
    inventory = ensure_inventory(data)
    if inventory.get("narzędzia", 0) <= 0:
        return False, "Brak narzędzi — naprawa niemożliwa."
    if inventory.get("zestawy naprawcze", 0) <= 0:
        return False, "Brak zestawów naprawczych w magazynie."
    if data.flooding_percent > 0 or data.hull_integrity < 75:
        from damage_model import ensure_damage_state, COMPARTMENT_KEYS

        damage = ensure_damage_state(data)
        target = min(
            COMPARTMENT_KEYS,
            key=lambda key: damage[key]["integrity"],
        )
        return _enqueue_repair(
            data, HULL_REPAIR_TASK_TYPE, "kadłub", ("mechanika",),
            HULL_REPAIR_DURATION_SECONDS,
            {"repair_kind": "hull", "compartment": target, "restored": 10.0,
             "flooding_reduction": 20.0},
        )
    maintenance = data.campaign_state["maintenance"]
    if not maintenance:
        return False, "Brak systemów wymagających naprawy."
    system = min(maintenance, key=maintenance.get)
    if maintenance[system] >= 90:
        return False, "Nic nie wymaga naprawy, której załoga może dokonać na morzu."
    if system not in SYSTEM_SPECIALTIES:
        return False, "Brak przypisanej specjalizacji dla tego systemu."
    restored = min(20, 90 - math.floor(maintenance[system]))
    return _enqueue_repair(
        data, REPAIR_TASK_TYPE, system, SYSTEM_SPECIALTIES[system],
        REPAIR_DURATION_SECONDS,
        {"repair_kind": "field_maintenance", "system": system, "restored": restored},
    )


def cancel_repair_task(data, task_id):
    """Anuluje naprawę i zwraca wcześniej zarezerwowane zasoby."""
    scheduler = get_crew_task_scheduler(data)
    task = scheduler.get_task(task_id)
    if task is None or task["task_type"] not in {REPAIR_TASK_TYPE, HULL_REPAIR_TASK_TYPE}:
        return False
    if not scheduler.cancel(task_id):
        return False
    metadata = task.get("metadata", {})
    kits = max(0, int(metadata.get("reserved_kits", 0)))
    money = max(0, int(metadata.get("reserved_money", 0)))
    if metadata.get("resources_reserved"):
        if kits:
            add_item(data, "zestawy naprawcze", kits)
        data.money += money
    save_crew_task_scheduler(data, scheduler)
    return True


def _apply_repair(data, task):
    metadata = task.get("metadata", {})
    if metadata.get("completion_applied"):
        return
    kind = metadata.get("repair_kind")
    if kind == "maintenance":
        system = metadata["system"]
        maintenance = data.campaign_state.setdefault("maintenance", {})
        maintenance[system] = min(
            100.0,
            _number(maintenance.get(system, 100.0), 100.0)
            + max(0.0, _number(metadata.get("restored"), 0.0)),
        )
    elif kind == "field_maintenance":
        system = metadata["system"]
        maintenance = data.campaign_state.setdefault("maintenance", {})
        maintenance[system] = min(
            90.0,
            _number(maintenance.get(system, 100.0), 100.0)
            + max(0.0, _number(metadata.get("restored"), 0.0)),
        )
    elif kind == "hull":
        from damage_model import repair_compartments

        data.flooding_percent = max(
            0.0,
            _number(data.flooding_percent, 0.0)
            - max(0.0, _number(metadata.get("flooding_reduction"), 0.0)),
        )
        repair_compartments(data, max(0.0, _number(metadata.get("restored"), 0.0)))
    metadata["completion_applied"] = True


def advance_repair_tasks(data, delta_time):
    """Prowadzi naprawy, respektując alarmy, kwalifikacje i kondycję marynarzy."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("Czas napraw musi być skończony i nieujemny.")
    if delta_time == 0:
        return
    scheduler = get_crew_task_scheduler(data)
    world = data.campaign_state.get("world", {})
    alarm_active = False
    if isinstance(world, dict):
        for key in ("air_alert", "fire_alert", "general_alarm", "battle_stations"):
            try:
                alarm_active = alarm_active or float(world.get(key, 0) or 0) > 0
            except (TypeError, ValueError, OverflowError):
                continue
    for task in scheduler.list_tasks(states=("queued", "assigned", "running", "paused")):
        if task["task_type"] not in {REPAIR_TASK_TYPE, HULL_REPAIR_TASK_TYPE}:
            continue
        task_id = task["task_id"]
        if alarm_active:
            if task["state"] in ("assigned", "running"):
                scheduler.interrupt(task_id, "alarm")
            continue
        if task["state"] in ("queued", "paused"):
            candidates = _eligible_crew(scheduler, task_id)
            if not candidates:
                continue
            metadata = scheduler.tasks[task_id]["metadata"]
            if not metadata.get("resources_reserved"):
                ok, _reason = _reserve_cost(
                    data,
                    max(0, int(metadata.get("reserved_money", 0))),
                    max(0, int(metadata.get("reserved_kits", 0))),
                )
                if not ok:
                    continue
                metadata["resources_reserved"] = True
            try:
                scheduler.assign(task_id, candidates[0][3])
            except CrewTaskError:
                kits = max(0, int(metadata.get("reserved_kits", 0)))
                money = max(0, int(metadata.get("reserved_money", 0)))
                if kits:
                    add_item(data, "zestawy naprawcze", kits)
                data.money += money
                metadata["resources_reserved"] = False
                continue
            task = scheduler.start(task_id)
        elif task["state"] == "assigned":
            crew_id = task.get("assigned_crew_id")
            member = scheduler.crew.get(crew_id, {})
            health, fatigue, skill, available = _crew_condition(member)
            if (not available or health < MIN_REPAIR_HEALTH
                    or fatigue >= MAX_REPAIR_FATIGUE):
                scheduler.interrupt(task_id, "crew_unavailable")
                continue
            task = scheduler.start(task_id)
        else:
            task = scheduler.get_task(task_id)

        crew_id = task.get("assigned_crew_id")
        member = scheduler.crew.get(crew_id, {}) if crew_id is not None else {}
        if not isinstance(member, dict):
            scheduler.interrupt(task_id, "crew_missing")
            continue
        health, fatigue, skill, available = _crew_condition(member)
        current_task = scheduler.tasks.get(task_id, {})
        if not _has_required_specialties(member, current_task):
            scheduler.interrupt(task_id, "qualification_lost")
            continue
        if not available or health < MIN_REPAIR_HEALTH or fatigue >= MAX_REPAIR_FATIGUE:
            scheduler.interrupt(task_id, "crew_unavailable")
            continue
        efficiency = (
            (0.5 + skill / 100.0)
            * (0.5 + health / 200.0)
            * max(0.25, 1.0 - fatigue / 125.0)
        )
        effective_time = delta_time * efficiency
        if scheduler.advance(task_id, effective_time):
            completed = scheduler.tasks.get(task_id)
            if completed is not None:
                _apply_repair(data, completed)
    save_crew_task_scheduler(data, scheduler)
