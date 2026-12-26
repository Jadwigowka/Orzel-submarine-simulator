"""Integracja pracy pomp z trwałym schedulerem załogi."""
from __future__ import annotations

import math

from crew_task_scheduler import CrewTaskError, CrewTaskScheduler
from damage_model import COMPARTMENT_KEYS, ensure_damage_state


PUMP_TASK_TYPE = "pump"
PUMP_CREW_RATE = 0.03
PUMP_TASK_PRIORITY = 80


def get_crew_task_scheduler(data):
    """Zwraca jedną instancję schedulera współdzieloną przez symulację i wnętrze."""
    crew = getattr(data, "crew", {})
    if not isinstance(crew, dict):
        crew = {}
    campaign = getattr(data, "campaign_state", None)
    if not isinstance(campaign, dict):
        data.campaign_state = {}
        campaign = data.campaign_state
    saved = campaign.get("crew_tasks", {})
    if not isinstance(saved, dict):
        saved = {}
    scheduler = getattr(data, "_crew_task_scheduler", None)
    if scheduler is None:
        scheduler = CrewTaskScheduler(crew=crew, tasks=saved.get("tasks", ()))
        data._crew_task_scheduler = scheduler
    elif scheduler.crew is not crew:
        scheduler.crew = crew
        scheduler._restore_reservations()
    return scheduler


def save_crew_task_scheduler(data, scheduler=None):
    """Utrwala stan wspólnej kolejki w kampanii bez dodawania obiektu do JSON."""
    if data is None:
        return
    campaign = getattr(data, "campaign_state", None)
    if not isinstance(campaign, dict):
        data.campaign_state = {}
        campaign = data.campaign_state
    scheduler = scheduler or get_crew_task_scheduler(data)
    state = scheduler.to_dict()
    if state["tasks"] or "crew_tasks" in campaign:
        campaign["crew_tasks"] = state


def _percent(value, default=100.0):
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(value):
        return default
    return max(0.0, min(100.0, value))


def get_pump_condition(data):
    campaign = getattr(data, "campaign_state", {})
    maintenance = campaign.get("maintenance", {}) if isinstance(campaign, dict) else {}
    if not isinstance(maintenance, dict):
        return 100.0
    return _percent(maintenance.get("Pompy", 100.0))


def _next_task_id(scheduler):
    number = 1
    while f"pump-{number}" in scheduler.tasks:
        number += 1
    return f"pump-{number}"


def _active_pump_task(scheduler):
    tasks = scheduler.list_tasks(states=("queued", "assigned", "running", "paused"))
    return next((task for task in tasks if task["task_type"] == PUMP_TASK_TYPE), None)


def _most_flooded_compartment(damage):
    return max(COMPARTMENT_KEYS, key=lambda key: damage[key]["flooding"])


def _pump_efficiency(member, condition):
    skill = _percent(member.get("skill", 50.0))
    health = _percent(member.get("health", 100.0))
    fatigue = _percent(member.get("fatigue", member.get("fatigue_level", 0.0)), 0.0)
    skill_factor = 0.5 + skill / 100.0
    health_factor = 0.5 + health / 200.0
    fatigue_factor = max(0.25, 1.0 - fatigue / 125.0)
    condition_factor = condition / 100.0
    return skill_factor * health_factor * fatigue_factor * condition_factor


def advance_pump_tasks(data, delta_time):
    """Aktualizuje pojedyncze zadanie obsługi pomp i zwraca dodatkową wydajność per przedział.

    Bazowa wydajność pomp mechanicznych nadal jest naliczana przez game_core.
    Ta funkcja dodaje wyłącznie efekt pracy przydzielonego marynarza, dzięki
    czemu UI nie może naliczyć tej samej czynności drugi raz.
    """
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("Czas pracy pomp musi być skończony i nieujemny.")
    if delta_time == 0:
        return {}

    damage = ensure_damage_state(data)
    scheduler = get_crew_task_scheduler(data)
    task = _active_pump_task(scheduler)
    flooded = [key for key in COMPARTMENT_KEYS if damage[key]["flooding"] > 0.1]

    if task is not None:
        target = task.get("metadata", {}).get("compartment")
        if target not in COMPARTMENT_KEYS or damage[target]["flooding"] <= 0.1:
            if task["state"] in ("assigned", "running"):
                scheduler.complete(task["task_id"])
            else:
                scheduler.cancel(task["task_id"])
            task = None

    if task is None and flooded:
        target = _most_flooded_compartment(damage)
        task_id = _next_task_id(scheduler)
        scheduler.add_task(
            task_id,
            PUMP_TASK_TYPE,
            target,
            required_specialties=("mechanika",),
            priority=PUMP_TASK_PRIORITY,
            interruptible=True,
            metadata={"compartment": target, "work_seconds": 0.0},
        )
        task = scheduler.get_task(task_id)

    if task is None:
        save_crew_task_scheduler(data, scheduler)
        return {}

    world = data.campaign_state.get("world", {})
    air_alert = world.get("air_alert", 0) if isinstance(world, dict) else 0
    try:
        alarm_active = float(air_alert) > 0
    except (TypeError, ValueError):
        alarm_active = False
    if alarm_active:
        if task["state"] in ("assigned", "running"):
            scheduler.interrupt(task["task_id"], "alarm_lotniczy")
        save_crew_task_scheduler(data, scheduler)
        return {}

    maintenance = data.campaign_state.setdefault("maintenance", {})
    if not isinstance(maintenance, dict):
        maintenance = {}
        data.campaign_state["maintenance"] = maintenance
    condition = _percent(maintenance.setdefault("Pompy", 100.0))
    if condition <= 0.0:
        if task["state"] in ("assigned", "running"):
            scheduler.interrupt(task["task_id"], "awaria_pompy")
        save_crew_task_scheduler(data, scheduler)
        return {}

    try:
        if task["state"] in ("queued", "paused"):
            assigned = scheduler.assign_best(task["task_id"])
            if assigned is None:
                save_crew_task_scheduler(data, scheduler)
                return {}
            task = scheduler.start(task["task_id"])
        elif task["state"] == "assigned":
            task = scheduler.start(task["task_id"])
        else:
            task = scheduler.get_task(task["task_id"])
    except CrewTaskError:
        save_crew_task_scheduler(data, scheduler)
        return {}

    crew_id = task.get("assigned_crew_id")
    member = scheduler.crew.get(crew_id, {}) if crew_id is not None else {}
    if not isinstance(member, dict):
        save_crew_task_scheduler(data, scheduler)
        return {}

    efficiency = _pump_efficiency(member, condition)
    additional_rate = PUMP_CREW_RATE * efficiency
    metadata = scheduler.tasks[task["task_id"]]["metadata"]
    metadata["work_seconds"] = max(0.0, float(metadata.get("work_seconds", 0.0))) + delta_time
    metadata["last_efficiency"] = efficiency
    save_crew_task_scheduler(data, scheduler)
    return {task["metadata"]["compartment"]: additional_rate}
