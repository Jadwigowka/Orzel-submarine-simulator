"""Centralna reakcja zadań załogi na alarmy okrętowe.

Warstwa domenowa bez zależności od Arcade. Konkretne adaptery stanowisk
pozostają odpowiedzialne za wznowienie własnych zadań po ustaniu alarmu.
"""
from __future__ import annotations

import math


def advance_crew_alarm_response(data):
    """Przerywa wszystkie przerywalne zadania, gdy trwa alarm lotniczy.

    Kontrola jest wykonywana przy każdym kroku symulacji: dzięki temu zadanie,
    które zostałoby błędnie uruchomione już podczas alarmu, także zostanie
    zatrzymane. Scheduler zachowuje postęp, zmienia stan na paused i
    zwalnia rezerwację marynarza. Zadania nieprzerywalne pozostają aktywne.
    """
    campaign = getattr(data, "campaign_state", None)
    if not isinstance(campaign, dict):
        return []

    world = campaign.get("world", {})
    if not isinstance(world, dict):
        return []

    try:
        alert = float(world.get("air_alert", 0.0))
    except (TypeError, ValueError, OverflowError):
        return []
    if not math.isfinite(alert) or alert <= 0.0:
        return []

    # Lokalny import zapobiega cyklicznej zależności podczas ładowania modułów.
    from pump_system import get_crew_task_scheduler, save_crew_task_scheduler

    scheduler = get_crew_task_scheduler(data)
    interrupted = scheduler.interrupt_all("alarm_lotniczy")
    if interrupted:
        save_crew_task_scheduler(data, scheduler)
    return interrupted
