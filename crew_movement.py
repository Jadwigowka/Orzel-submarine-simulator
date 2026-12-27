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
        z = float(walker.get("z", 0.0))
        level = int(walker.get("level", 0))
        for other_index, other in enumerate(walkers):
            if other_index == index or int(other.get("level", 0)) != level:
                continue
            other_x = float(other.get("x", left))
            other_z = float(other.get("z", 0.0))
            before = math.hypot(x - other_x, z - other_z)
            after = math.hypot((x + (-2 * direction * speed * delta_time)) - other_x, z - other_z)
            if before < 0.52 and before < after:
                direction = -direction
                x = float(walker.get("x", left)) + direction * speed * delta_time
                if math.hypot(x - other_x, z - other_z) < 0.52:
                    x = float(walker.get("x", left))
                break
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


def create_station_movement_task(walkers, station, reserved_indices=None):
    """Przydziela wolnego marynarza i wyznacza trasę do stanowiska.

    Trasa korzysta z istniejącego path_to() i modelu kolizji wnętrza.
    Zadanie nie zmienia stanu urządzenia ani kampanii — odpowiada wyłącznie
    za przemieszczenie NPC. Przejścia między poziomami pozostają osobnym
    zadaniem (drabinki/włazy).
    """
    from interior_layout import path_to

    if not hasattr(station, "stand") or not hasattr(station, "level"):
        raise ValueError("Stanowisko musi udostępniać stand i level.")
    reserved_indices = set(reserved_indices or ())
    available = [
        index for index in range(len(walkers))
        if index not in reserved_indices
    ]
    if not available:
        return None

    level = int(station.level)
    same_level = [
        index for index in available
        if int(walkers[index].get("level", 0)) == level
    ]
    if not same_level:
        return None

    index = min(
        same_level,
        key=lambda item: (
            float(walkers[item].get("x", 0.0)) - float(station.stand[0])
        ) ** 2 + (
            float(walkers[item].get("z", 0.0)) - float(station.stand[1])
        ) ** 2,
    )
    walker = walkers[index]
    start = (float(walker.get("x", 0.0)), float(walker.get("z", 0.0)))
    target = (float(station.stand[0]), float(station.stand[1]))
    route = path_to(start[0], start[1], station)
    if math.dist(start, target) > 0.05 and not route:
        return None
    return {
        "walker_index": index,
        "station_key": str(station.key),
        "level": level,
        "path": [[float(x), float(z)] for x, z in route],
        "waypoint_index": 0,
        "target": [target[0], target[1]],
        "speed": max(0.1, float(walker.get("task_speed", 1.35))),
        "phase": "complete" if not route else "moving",
    }


def advance_station_movement_task(walkers, task, delta_time, other_walkers=None):
    """Prowadzi marynarza po trasie; True oznacza osiągnięcie stanowiska."""
    if not math.isfinite(delta_time) or delta_time < 0:
        raise ValueError("Czas ruchu załogi musi być skończony i nieujemny.")
    if not isinstance(task, dict):
        return False
    if task.get("phase") == "complete":
        return True
    if task.get("phase") != "moving":
        return False

    index = int(task.get("walker_index", -1))
    if not 0 <= index < len(walkers):
        task["phase"] = "cancelled"
        return False
    walker = walkers[index]
    if int(walker.get("level", 0)) != int(task.get("level", 0)):
        task["phase"] = "cancelled"
        return False

    path = task.get("path")
    waypoint_index = int(task.get("waypoint_index", 0))
    if not isinstance(path, list) or not 0 <= waypoint_index < len(path):
        task["phase"] = "cancelled"
        return False

    remaining = max(0.0, float(task.get("speed", 1.35)) * delta_time)
    while remaining > 1e-9 and waypoint_index < len(path):
        waypoint = path[waypoint_index]
        target_x, target_z = float(waypoint[0]), float(waypoint[1])
        x, z = float(walker.get("x", target_x)), float(walker.get("z", target_z))
        dx, dz = target_x - x, target_z - z
        distance = math.hypot(dx, dz)
        if distance <= 0.04:
            walker["x"], walker["z"] = target_x, target_z
            waypoint_index += 1
            continue
        step = min(distance, remaining)
        next_x = x + dx / distance * step
        next_z = z + dz / distance * step
        blocked = False
        for other_index, other in enumerate(other_walkers or ()):
            if other_index == index or int(other.get("level", 0)) != int(task.get("level", 0)):
                continue
            other_x = float(other.get("x", next_x))
            other_z = float(other.get("z", next_z))
            current_distance = math.hypot(x - other_x, z - other_z)
            next_distance = math.hypot(next_x - other_x, next_z - other_z)
            if next_distance < 0.52 and next_distance < current_distance - 1e-6:
                blocked = True
                break
        if blocked:
            break
        walker["x"], walker["z"] = next_x, next_z
        walker["direction"] = 1 if dx >= 0 else -1
        walker["walk_phase"] = (
            float(walker.get("walk_phase", 0.0)) + step * 3.2
        ) % (2 * math.pi)
        remaining -= step
        if step < distance:
            break

    task["waypoint_index"] = waypoint_index
    if waypoint_index >= len(path):
        target_x, target_z = task["target"]
        walker["x"], walker["z"] = float(target_x), float(target_z)
        walker["walk_phase"] = 0.0
        task["phase"] = "complete"
        return True
    return False
