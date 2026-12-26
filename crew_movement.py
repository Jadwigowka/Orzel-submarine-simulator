"""Niezależna od grafiki symulacja ruchu członków załogi."""
import math


def advance_crew_walkers(walkers, delta_time, left=-9.0, right=9.0, blocked_x=None, reserved_indices=None):
    """Przesuwa marynarzy po głównym korytarzu i odbija ich od końców przedziałów.

    blocked_x to pozycja gracza: marynarz zatrzymuje się przed nim i zawraca.
    """
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("Czas ruchu załogi musi być skończony i nieujemny.")
    reserved_indices = set(reserved_indices or ())
    for index, walker in enumerate(walkers):
        if index in reserved_indices:
            continue
        x = float(walker.get("x", left))
        direction = 1 if walker.get("direction", 1) >= 0 else -1
        speed = max(0.0, float(walker.get("speed", 0.5)))
        if blocked_x is not None and 0.0 < (blocked_x - x) * direction < 0.8:
            direction = -direction
        x += direction * speed * delta_time
        if x >= right:
            x, direction = right, -1
        elif x <= left:
            x, direction = left, 1
        walker["x"] = x
        walker["direction"] = direction
        walker["walk_phase"] = (
            float(walker.get("walk_phase", 0.0)) + delta_time * speed * 7.0
        ) % (2 * math.pi)



def create_torpedo_reload_task(walkers, side, reserved_indices=None):
    """Przydziela marynarza i przygotowuje trasę ręcznego przeładunku."""
    if side not in ("bow", "stern"):
        raise ValueError("Nieznana grupa wyrzutni.")
    reserved_indices = set(reserved_indices or ())
    available = [index for index in range(len(walkers)) if index not in reserved_indices]
    if not available:
        return None
    storage_x, tube_x = (10.8, 13.1) if side == "bow" else (-12.35, -13.1)
    index = min(
        available,
        key=lambda item: (float(walkers[item].get("x", 0.0)) - storage_x) ** 2
        + (float(walkers[item].get("z", 0.0))) ** 2,
    )
    walker = walkers[index]
    return {
        "side": side,
        "walker_index": index,
        "name": walker.get("name", f"Marynarz {index + 1}"),
        "storage_x": storage_x,
        "tube_x": tube_x,
        "phase": "to_storage",
        "timer": 0.0,
        "speed": 1.35,
    }


def advance_torpedo_reload_task(walkers, task, delta_time):
    """Aktualizuje ruch marynarza; zwraca True po umieszczeniu torpedy w wyrzutni."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("Czas przeładunku musi być skończony i nieujemny.")
    if not isinstance(task, dict):
        return False
    index = int(task.get("walker_index", -1))
    if not 0 <= index < len(walkers):
        return False
    walker = walkers[index]
    phase = task.get("phase")
    if phase in ("to_storage", "carry"):
        target = float(task["storage_x"] if phase == "to_storage" else task["tube_x"])
        x = float(walker.get("x", target))
        distance = target - x
        step = float(task.get("speed", 1.35)) * delta_time
        if abs(distance) <= step:
            walker["x"] = target
        else:
            walker["x"] = x + math.copysign(step, distance)
        walker["z"] = float(walker.get("z", 0.0)) + (0.0 - float(walker.get("z", 0.0))) * min(1.0, delta_time * 2.0)
        if abs(distance) <= step:
            task["phase"] = "pickup" if phase == "to_storage" else "insert"
            task["timer"] = 0.0
        walker["direction"] = 1 if target >= x else -1
        walker["walk_phase"] = (float(walker.get("walk_phase", 0.0)) + delta_time * 8.0) % (2 * math.pi)
        walker["carrying_torpedo"] = phase == "carry"
        return False
    if phase in ("pickup", "insert"):
        task["timer"] = float(task.get("timer", 0.0)) + delta_time
        walker["carrying_torpedo"] = phase == "insert"
        if task["timer"] >= (0.85 if phase == "pickup" else 1.0):
            if phase == "pickup":
                task["phase"] = "carry"
                task["timer"] = 0.0
                walker["carrying_torpedo"] = True
            else:
                walker["carrying_torpedo"] = False
                task["phase"] = "complete"
                return True
    return task.get("phase") == "complete"
