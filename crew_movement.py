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


def _station_route_segments(walker, station, speed):
    """Buduje trasę z odcinkami marszu i animowanymi przejściami poziomów."""
    import interior_layout as layout

    level = int(walker.get("level", 0))
    target_level = int(station.level)
    if level not in (0, 1, 2) or target_level not in (0, 1, 2):
        return None

    connectors = {
        0: ("ladder_up", "ladder_down", 1.40, "ladder"),
        1: ("hatch", "deck_hatch", 1.55, "hatch"),
    }
    segments = []
    x, z = float(walker.get("x", 0.0)), float(walker.get("z", 0.0))

    def append_walk(destination):
        nonlocal x, z
        target = (float(destination.stand[0]), float(destination.stand[1]))
        route = layout.path_to(x, z, destination)
        if math.dist((x, z), target) > 0.05 and not route:
            return False
        if route:
            segments.append({
                "kind": "walk",
                "level": level,
                "path": [[float(px), float(pz)] for px, pz in route],
                "waypoint_index": 0,
            })
        x, z = target
        return True

    while level != target_level:
        lower = level if level < target_level else level - 1
        if lower not in connectors:
            return None
        lower_key, upper_key, duration, transition_kind = connectors[lower]
        if level < target_level:
            source = layout.STATION_BY_KEY[lower_key]
            destination = layout.STATION_BY_KEY[upper_key]
        else:
            source = layout.STATION_BY_KEY[upper_key]
            destination = layout.STATION_BY_KEY[lower_key]

        if not append_walk(source):
            return None
        source_position = [float(source.stand[0]), float(source.stand[1])]
        destination_position = [
            float(destination.stand[0]), float(destination.stand[1])
        ]
        segments.append({
            "kind": "transition",
            "from_level": level,
            "to_level": int(destination.level),
            "start": source_position,
            "end": destination_position,
            "duration": duration,
            "elapsed": 0.0,
            "connector": transition_kind,
        })
        level = int(destination.level)
        x, z = destination_position

    if not append_walk(station):
        return None
    return segments


def create_station_movement_task(walkers, station, reserved_indices=None):
    """Przydziela wolnego marynarza i wyznacza trasę także przez drabinki/włazy.

    Przejście poziomu jest osobnym, czasowym segmentem trasy. Pozycja NPC
    zmienia się płynnie w czasie animacji; poziom zmienia się dopiero po jej
    zakończeniu. Wszystkie odcinki poziome korzystają z A* i kolizji wnętrza.
    """
    if not hasattr(station, "stand") or not hasattr(station, "level"):
        raise ValueError("Stanowisko musi udostępniać stand i level.")
    reserved_indices = set(reserved_indices or ())
    candidates = []
    for index, walker in enumerate(walkers):
        if index in reserved_indices or walker.get("transition"):
            continue
        speed = max(0.1, float(walker.get("task_speed", 1.35)))
        segments = _station_route_segments(walker, station, speed)
        if segments is None:
            continue
        cost = 0.0
        for segment in segments:
            if segment["kind"] == "transition":
                cost += float(segment["duration"]) * speed
            else:
                points = segment["path"]
                previous = (float(walker.get("x", 0.0)), float(walker.get("z", 0.0)))
                for point in points:
                    cost += math.dist(previous, point)
                    previous = tuple(point)
        candidates.append((cost, index, segments, speed))

    if not candidates:
        return None
    _cost, index, segments, speed = min(candidates, key=lambda item: (item[0], item[1]))
    walker = walkers[index]
    return {
        "walker_index": index,
        "station_key": str(station.key),
        "level": int(walker.get("level", 0)),
        "current_level": int(walker.get("level", 0)),
        "segments": segments,
        "segment_index": 0,
        "speed": speed,
        "phase": "moving" if segments else "complete",
    }


def _advance_station_walk_segment(walkers, task, segment, remaining, other_walkers):
    """Przesuwa NPC po jednym poziomie; zwraca pozostały dystans i blokadę."""
    import interior_layout as layout

    index = int(task["walker_index"])
    walker = walkers[index]
    path = segment["path"]
    waypoint_index = int(segment.get("waypoint_index", 0))
    level = int(segment["level"])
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
        if not layout._segment_is_free((x, z), (next_x, next_z), level):
            return remaining, waypoint_index, True
        for other_index, other in enumerate(other_walkers or ()):
            if other_index == index or int(other.get("level", 0)) != level:
                continue
            other_x = float(other.get("x", next_x))
            other_z = float(other.get("z", next_z))
            current_distance = math.hypot(x - other_x, z - other_z)
            next_distance = math.hypot(next_x - other_x, next_z - other_z)
            if next_distance < 0.52 and next_distance < current_distance - 1e-6:
                return remaining, waypoint_index, True
        walker["x"], walker["z"] = next_x, next_z
        walker["direction"] = 1 if dx >= 0 else -1
        walker["walk_phase"] = (
            float(walker.get("walk_phase", 0.0)) + step * 3.2
        ) % (2 * math.pi)
        remaining -= step
        if step < distance:
            break
    segment["waypoint_index"] = waypoint_index
    return remaining, waypoint_index, False


def advance_station_movement_task(walkers, task, delta_time, other_walkers=None):
    """Prowadzi marynarza po trasie; przejścia poziomów są animowane, nie teleportowane."""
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

    # Nowy format segmentów obsługuje marsz i drabinki/włazy.
    if isinstance(task.get("segments"), list):
        remaining = max(0.0, float(delta_time))
        segments = task["segments"]
        segment_index = int(task.get("segment_index", 0))
        while segment_index < len(segments):
            segment = segments[segment_index]
            if segment.get("kind") == "walk":
                if int(walker.get("level", 0)) != int(segment["level"]):
                    task["phase"] = "cancelled"
                    return False
                remaining, waypoint_index, blocked = _advance_station_walk_segment(
                    walkers, task, segment, remaining, other_walkers
                )
                if blocked:
                    break
                if waypoint_index < len(segment["path"]):
                    break
                segment_index += 1
                task["segment_index"] = segment_index
                task["current_level"] = int(segment["level"])
                if remaining <= 1e-9:
                    continue
                continue

            if segment.get("kind") == "transition":
                duration = max(0.01, float(segment["duration"]))
                elapsed = float(segment.get("elapsed", 0.0))
                step_time = min(remaining, duration - elapsed)
                elapsed += step_time
                progress = min(1.0, elapsed / duration)
                start, end = segment["start"], segment["end"]
                walker["x"] = float(start[0]) + (float(end[0]) - float(start[0])) * progress
                walker["z"] = float(start[1]) + (float(end[1]) - float(start[1])) * progress
                walker["walk_phase"] = (
                    float(walker.get("walk_phase", 0.0)) + step_time * 7.0
                ) % (2 * math.pi)
                walker["direction"] = 1 if float(end[0]) >= float(start[0]) else -1
                walker["transition"] = {
                    "from_level": int(segment["from_level"]),
                    "to_level": int(segment["to_level"]),
                    "progress": progress,
                    "connector": segment.get("connector", "ladder"),
                }
                segment["elapsed"] = elapsed
                remaining -= step_time
                if progress >= 1.0 - 1e-9:
                    walker["x"], walker["z"] = float(end[0]), float(end[1])
                    walker["level"] = int(segment["to_level"])
                    walker.pop("transition", None)
                    task["current_level"] = int(segment["to_level"])
                    segment_index += 1
                    task["segment_index"] = segment_index
                    if remaining <= 1e-9:
                        continue
                    continue
                break

            task["phase"] = "cancelled"
            return False

        if segment_index >= len(segments):
            task["phase"] = "complete"
            walker["walk_phase"] = 0.0
            walker.pop("transition", None)
            return True
        return False

    # Kompatybilność ze starszymi, jednosegmentowymi zapisami zadań.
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
        next_x, next_z = x + dx / distance * step, z + dz / distance * step
        blocked = False
        for other_index, other in enumerate(other_walkers or ()):
            if other_index == index or int(other.get("level", 0)) != int(task.get("level", 0)):
                continue
            other_x = float(other.get("x", next_x))
            other_z = float(other.get("z", next_z))
            if (math.hypot(next_x - other_x, next_z - other_z) < 0.52
                    and math.hypot(x - other_x, z - other_z) > math.hypot(next_x - other_x, next_z - other_z)):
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
