"""Układ wnętrza okrętu: przedziały, wyposażenie, kolizje i stanowiska.

Jedno źródło prawdy dla modelu 3D i dla ruchu postaci. Moduł nie używa Arcade,
więc drożność przejść i kolizje można sprawdzać zwykłym unittest.

Osie: +X to dziób, +Z prawa burta, Y w górę; 1 jednostka to około 1 m.
Długość przedziałów jest skrócona względem prawdziwego okrętu, ale kolejność
odpowiada ORP Orzeł: wyrzutnie rufowe i silniki elektryczne, diesle, przedział
podoficerski, centrala z kioskiem, przedział oficerski, wyrzutnie dziobowe.
"""
from __future__ import annotations

from dataclasses import dataclass
import heapq
import math

PLAYER_RADIUS = 0.28
WALK_SPEED = 2.4
RUN_SPEED = 4.2
FLOOR_Y = -1.48
CEILING_Y = 1.82
EYE_HEIGHT = 1.60
HALF_LENGTH = 15.0
HALF_WIDTH = 1.80
DOOR_HALF_WIDTH = 0.55
DOOR_TOP_Y = 0.55
WALL_HALF = 0.12
TOWER_FLOOR_Y = 2.10
TOWER_CEILING_Y = 4.30
TOWER_BOUNDS = (-1.20, 1.70, -1.05, 1.05)
REACH = 1.5
CLOSE_REACH = 1.0


@dataclass(frozen=True)
class Room:
    name: str
    x0: float
    x1: float


ROOMS = (
    Room("PRZEDZIAŁ RUFOWY — SILNIKI ELEKTRYCZNE", -15.0, -10.0),
    Room("MASZYNOWNIA — SILNIKI DIESLA", -10.0, -5.0),
    Room("PRZEDZIAŁ PODOFICERSKI — AKUMULATORY II", -5.0, -1.5),
    Room("CENTRALA NAWIGACYJNA", -1.5, 4.0),
    Room("PRZEDZIAŁ OFICERSKI — AKUMULATORY I", 4.0, 8.5),
    Room("PRZEDZIAŁ TORPEDOWY DZIOBOWY", 8.5, 15.0),
)
BULKHEADS = tuple(room.x1 for room in ROOMS[:-1])


@dataclass(frozen=True)
class Solid:
    """Prostopadłościan wyposażenia; blokuje ruch w rzucie poziomym."""
    name: str
    x0: float
    x1: float
    z0: float
    z1: float
    y0: float = FLOOR_Y
    y1: float = 0.0
    color: tuple = (0.30, 0.33, 0.32)
    level: int = 0
    drawn: bool = True


FURNITURE = (
    # Przedział rufowy
    Solid("wyrzutnie rufowe", -15.0, -13.85, -1.80, 1.80, drawn=False),
    Solid("silnik elektryczny LB", -12.9, -10.7, -1.75, -0.85, y1=-0.35, color=(0.30, 0.36, 0.40)),
    Solid("silnik elektryczny PB", -12.9, -10.7, 0.85, 1.75, y1=-0.35, color=(0.30, 0.36, 0.40)),
    # Maszynownia
    Solid("diesel LB", -9.4, -6.4, -1.75, -0.85, y1=0.10, color=(0.32, 0.37, 0.34)),
    Solid("diesel PB", -9.4, -6.4, 0.85, 1.75, y1=0.10, color=(0.32, 0.37, 0.34)),
    Solid("pulpit maszynowy", -5.95, -5.35, -1.75, -1.20, y1=-0.45, color=(0.22, 0.29, 0.30)),
    # Przedział podoficerski
    Solid("koje LB", -4.75, -2.75, -1.75, -0.90, y1=0.30, drawn=False),
    Solid("koje PB", -4.75, -2.75, 0.90, 1.75, y1=0.30, drawn=False),
    Solid("kuchnia", -2.45, -1.75, 1.10, 1.75, y1=-0.50, color=(0.48, 0.49, 0.46)),
    # Centrala
    Solid("pulpit min", -1.15, -0.25, -1.75, -1.30, y1=-0.40, color=(0.26, 0.30, 0.27)),
    Solid("stół nawigacyjny", 0.30, 1.70, -1.75, -1.00, y1=-0.60, color=(0.38, 0.29, 0.19)),
    Solid("stanowisko sterowe", 2.70, 3.60, -1.75, -1.20, y1=-0.50, color=(0.22, 0.29, 0.30)),
    Solid("kolumna peryskopu", 1.22, 1.58, 0.72, 1.08, y1=CEILING_Y, drawn=False),
    Solid("hydrofony", 2.60, 3.60, 1.20, 1.75, y1=-0.45, color=(0.22, 0.27, 0.31)),
    Solid("pulpit balastowy", -1.35, -0.85, 1.28, 1.75, y1=-0.42, color=(0.22, 0.30, 0.31)),
    Solid("drabinka kiosku", -0.70, -0.10, 1.05, 1.25, y1=CEILING_Y, drawn=False),
    # Przedział oficerski
    Solid("koje oficerskie", 4.40, 6.40, -1.75, -0.90, y1=0.30, drawn=False),
    Solid("stół oficerski", 6.90, 8.00, -1.75, -1.10, y1=-0.70, color=(0.40, 0.30, 0.19)),
    Solid("szafa broni", 4.50, 5.70, 1.25, 1.75, y1=0.75, color=(0.25, 0.29, 0.28)),
    Solid("radiostacja", 6.60, 7.80, 1.20, 1.75, y1=-0.50, color=(0.20, 0.28, 0.31)),
    # Przedział torpedowy
    Solid("torpedy zapasowe LB", 9.00, 12.60, -1.75, -1.05, y1=-0.35, drawn=False),
    Solid("torpedy zapasowe PB", 9.00, 12.60, 1.05, 1.75, y1=-0.35, drawn=False),
    Solid("wyrzutnie dziobowe", 13.85, 15.0, -1.80, 1.80, drawn=False),
    # Kiosk
    Solid("kolumna peryskopu w kiosku", 1.22, 1.58, 0.72, 1.05, y1=TOWER_CEILING_Y, level=1, drawn=False),
    Solid("drabinka włazu", 0.30, 0.90, -1.05, -0.85, y1=TOWER_CEILING_Y, level=1, drawn=False),
    Solid("pulpit sterowy kiosku", 0.86, 1.44, -0.56, -0.14,
          y0=TOWER_FLOOR_Y, y1=TOWER_FLOOR_Y + 0.52, level=1, drawn=False),
)


@dataclass(frozen=True)
class Station:
    """Stanowisko: punkt obsługi (x, z) i miejsce, w którym staje gracz."""
    name: str
    x: float
    z: float
    key: str
    stand: tuple
    level: int = 0


# Kolejność pierwszych pięciu odpowiada klawiszom 1–5 widoku przekrojowego.
STATIONS = (
    Station("STANOWISKO STEROWE", 3.15, -1.20, "navigation", (3.15, -0.70)),
    Station("PERYSKOP", 1.40, 0.72, "periscope", (1.40, 0.20)),
    Station("PULPIT MASZYNOWY", -5.65, -1.20, "engines", (-5.65, -0.70)),
    Station("RADIOSTACJA", 7.20, 1.20, "radio", (7.20, 0.70)),
    Station("WYRZUTNIE DZIOBOWE", 13.85, 0.0, "torpedoes", (13.10, 0.0)),
    Station("WYRZUTNIE RUFOWE", -14.20, 0.0, "torpedoes_aft", (-13.10, 0.0)),
    Station("STAWIANIE MIN", -0.70, -1.30, "mines", (-0.70, -0.75)),
    Station("MAGAZYN BRONI", 5.10, 1.25, "weapons", (5.10, 0.70)),
    Station("STÓŁ NAWIGACYJNY", 1.00, -1.00, "chart", (1.00, -0.45)),
    Station("HYDROFONY", 3.10, 1.20, "sonar", (3.10, 0.65)),
    Station("PULPIT BALASTOWY", -1.10, 1.30, "ballast", (-0.35, 0.70)),
    Station("DRABINKA DO KIOSKU", -0.40, 1.05, "ladder_up", (-0.40, 0.50)),
    Station("DRABINKA DO CENTRALI", -0.40, 0.85, "ladder_down", (-0.40, 0.30), 1),
    Station("STEROWANIE W KIOSKU", 1.15, -0.35, "tower_helm", (0.55, -0.35), 1),
    Station("PERYSKOP BOJOWY", 1.40, 0.72, "combat_periscope", (0.65, 0.65), 1),
    Station("WŁAZ WYJŚCIOWY", 0.60, -0.62, "hatch", (0.53, -0.54), 1),
    Station("WŁAZ DO OKRĘTU", 0.60, -1.38, "deck_hatch", (0.60, -1.20), 2),
    Station("DZIAŁO POKŁADOWE", 8.70, 0.0, "deck_gun", (8.05, -0.92), 2),
)
STATION_BY_KEY = {station.key: station for station in STATIONS}
SPAWN = (-0.4, 0.0)


def _wall_solids():
    solids = []
    for x in BULKHEADS:
        for z0, z1 in ((-HALF_WIDTH, -DOOR_HALF_WIDTH), (DOOR_HALF_WIDTH, HALF_WIDTH)):
            solids.append(Solid("gródź", x - WALL_HALF, x + WALL_HALF, z0, z1, y1=CEILING_Y, drawn=False))
    return tuple(solids)


SOLIDS = FURNITURE + _wall_solids()


def bounds(level=0):
    """Granice poruszania się (x0, x1, z0, z1) dla środka postaci."""
    r = PLAYER_RADIUS
    if level == 2:
        x0, x1, z0, z1 = -14.0, 14.0, -1.55, 1.55
    elif level:
        x0, x1, z0, z1 = TOWER_BOUNDS
    else:
        x0, x1, z0, z1 = -HALF_LENGTH, HALF_LENGTH, -HALF_WIDTH, HALF_WIDTH
    return x0 + r, x1 - r, z0 + r, z1 - r


def eye_y(level=0):
    return (TOWER_FLOOR_Y if level else FLOOR_Y) + EYE_HEIGHT


def is_free(x, z, level=0, radius=PLAYER_RADIUS):
    """Czy postać o danym promieniu mieści się w punkcie."""
    x0, x1, z0, z1 = bounds(level)
    if not (x0 - 1e-6 <= x <= x1 + 1e-6 and z0 - 1e-6 <= z <= z1 + 1e-6):
        return False
    if level == 2:
        obstacles = ((-1.35, 1.65, -0.92, 0.92), (8.15, 9.35, -0.62, 0.62))
        for x0, x1, z0, z1 in obstacles:
            dx = x - max(x0, min(x1, x))
            dz = z - max(z0, min(z1, z))
            if dx * dx + dz * dz < radius * radius - 1e-9:
                return False
        return True
    for solid in SOLIDS:
        if solid.level != level:
            continue
        dx = x - max(solid.x0, min(solid.x1, x))
        dz = z - max(solid.z0, min(solid.z1, z))
        if dx * dx + dz * dz < radius * radius - 1e-9:
            return False
    return True


def nearest_free(x, z, level=0):
    """Najbliższe wolne miejsce; ratuje postać, która znalazła się w przeszkodzie."""
    if is_free(x, z, level):
        return x, z
    x0, x1, z0, z1 = bounds(level)
    x, z = max(x0, min(x1, x)), max(z0, min(z1, z))
    for ring in range(0, 81):
        radius = ring * 0.05
        for step in range(24):
            angle = math.tau * step / 24
            px, pz = x + math.cos(angle) * radius, z + math.sin(angle) * radius
            if is_free(px, pz, level):
                return px, pz
    if level == 2:
        return (0.60, -1.20)
    return SPAWN if not level else (0.2, 0.0)


def approach_velocity(current, target, acceleration, delta_time):
    """Łagodnie zmienia wektor prędkości bez skoków i bez przekraczania celu."""
    current_x, current_z = current
    target_x, target_z = target
    dx, dz = target_x - current_x, target_z - current_z
    distance = math.hypot(dx, dz)
    max_change = max(0.0, float(acceleration)) * max(0.0, float(delta_time))
    if distance <= max_change or distance <= 1e-9:
        return target_x, target_z
    ratio = max_change / distance
    return current_x + dx * ratio, current_z + dz * ratio


def move(x, z, dx, dz, level=0):
    """Przesuwa postać, ślizgając ją po przeszkodach; krótkie kroki nie przeskakują ścian."""
    x, z = nearest_free(x, z, level)
    steps = max(1, math.ceil(math.hypot(dx, dz) / 0.06))
    step_x, step_z = dx / steps, dz / steps
    for _ in range(steps):
        if is_free(x + step_x, z + step_z, level):
            x, z = x + step_x, z + step_z
        elif abs(step_x) > 1e-9 and is_free(x + step_x, z, level):
            x += step_x
        elif abs(step_z) > 1e-9 and is_free(x, z + step_z, level):
            z += step_z
        else:
            break
    return x, z


def _segment_is_free(start, end, level, step=0.045):
    distance = math.hypot(end[0] - start[0], end[1] - start[1])
    count = max(1, math.ceil(distance / step))
    return all(
        is_free(
            start[0] + (end[0] - start[0]) * index / count,
            start[1] + (end[1] - start[1]) * index / count,
            level,
        )
        for index in range(1, count + 1)
    )


def _deck_path(x, z, goal):
    """A* po siatce pokładu; obchodzi kiosk i działo zamiast wpychać gracza w kolizję."""
    level, step = 2, 0.12
    x0, x1, z0, z1 = bounds(level)
    columns = math.floor((x1 - x0) / step) + 1
    rows = math.floor((z1 - z0) / step) + 1

    def point(cell):
        return x0 + cell[0] * step, z0 + cell[1] * step

    def cell_for(px, pz):
        raw_x = max(0, min(columns - 1, round((px - x0) / step)))
        raw_z = max(0, min(rows - 1, round((pz - z0) / step)))
        if is_free(*point((raw_x, raw_z)), level):
            return raw_x, raw_z
        best = None
        for radius in range(1, 8):
            for dx in range(-radius, radius + 1):
                for dz in range(-radius, radius + 1):
                    if max(abs(dx), abs(dz)) != radius:
                        continue
                    candidate = (raw_x + dx, raw_z + dz)
                    if not (0 <= candidate[0] < columns and 0 <= candidate[1] < rows):
                        continue
                    px2, pz2 = point(candidate)
                    if is_free(px2, pz2, level):
                        score = math.hypot(px2 - px, pz2 - pz)
                        if best is None or score < best[0]:
                            best = (score, candidate)
            if best is not None:
                return best[1]
        return None

    start_point = nearest_free(x, z, level)
    start, target = cell_for(*start_point), cell_for(*goal)
    if start is None or target is None:
        return []
    if start == target:
        return [goal] if math.dist(start_point, goal) > 0.04 else []

    def heuristic(cell):
        dx, dz = abs(cell[0] - target[0]), abs(cell[1] - target[1])
        return max(dx, dz) + (math.sqrt(2.0) - 1.0) * min(dx, dz)

    frontier = [(heuristic(start), 0.0, start)]
    came_from = {}
    costs = {start: 0.0}
    directions = (
        (1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
        (1, 1, math.sqrt(2.0)), (1, -1, math.sqrt(2.0)),
        (-1, 1, math.sqrt(2.0)), (-1, -1, math.sqrt(2.0)),
    )
    while frontier:
        _score, cost, current = heapq.heappop(frontier)
        if current == target:
            break
        if cost > costs.get(current, math.inf) + 1e-9:
            continue
        cx, cz = point(current)
        for dx, dz, move_cost in directions:
            neighbour = (current[0] + dx, current[1] + dz)
            if not (0 <= neighbour[0] < columns and 0 <= neighbour[1] < rows):
                continue
            nx, nz = point(neighbour)
            if not is_free(nx, nz, level):
                continue
            if dx and dz and (
                not is_free(cx + dx * step, cz, level)
                or not is_free(cx, cz + dz * step, level)
            ):
                continue
            new_cost = cost + move_cost
            if new_cost + 1e-9 >= costs.get(neighbour, math.inf):
                continue
            costs[neighbour] = new_cost
            came_from[neighbour] = current
            heapq.heappush(frontier, (new_cost + heuristic(neighbour), new_cost, neighbour))
    else:
        return []

    cells = [target]
    while cells[-1] != start:
        cells.append(came_from[cells[-1]])
    cells.reverse()
    points = [start_point, *(point(cell) for cell in cells[1:]), goal]

    # String-pulling usuwa zbędne zakręty, ale każdy skrót sprawdza kolizje.
    waypoints = []
    index = 0
    while index < len(points) - 1:
        chosen = index + 1
        for candidate in range(len(points) - 1, index, -1):
            if _segment_is_free(points[index], points[candidate], level):
                chosen = candidate
                break
        if math.dist(points[index], points[chosen]) > 0.04:
            waypoints.append(points[chosen])
        index = chosen
    return waypoints


def path_to(x, z, station: Station):
    """Trasa do stanowiska; na pokładzie omija przeszkody algorytmem A*."""
    stand_x, stand_z = station.stand
    if math.hypot(stand_x - x, stand_z - z) < 0.05:
        return []
    if station.level == 2:
        return _deck_path(x, z, (stand_x, stand_z))
    if station.level == 1:
        # Górny pas przejścia omija pulpit sterowy oraz kolumnę peryskopu.
        lane_z = 0.55
        return [(x, lane_z), (stand_x, lane_z), (stand_x, stand_z)]
    return [(x, 0.0), (stand_x, 0.0), (stand_x, stand_z)]


def room_name(x, level=0):
    if level == 2:
        return "POKŁAD — POKŁADOWE STANOWISKA"
    if level:
        return "KIOSK"
    for room in ROOMS:
        if x < room.x1:
            return room.name
    return ROOMS[-1].name


def station_in_reach(x, z, yaw, level=0):
    """Stanowisko, na które patrzy gracz, albo stojące tuż obok niego.

    Po dojściu do wybranego stanowiska pierwszeństwo ma jego punkt stania.
    Dzięki temu dwa blisko umieszczone urządzenia nie przejmują sobie F.
    """
    reached = [
        (math.hypot(station.stand[0] - x, station.stand[1] - z), station)
        for station in STATIONS if station.level == level
    ]
    reached = [item for item in reached if item[0] <= 0.12]
    if reached:
        return min(reached, key=lambda item: item[0])[1]
    best = None
    for station in STATIONS:
        if station.level != level:
            continue
        dx, dz = station.x - x, station.z - z
        distance = math.hypot(dx, dz)
        if distance > REACH:
            continue
        angle = 0.0 if distance < 0.35 else abs(
            (math.atan2(dz, dx) - yaw + math.pi) % math.tau - math.pi)
        if angle > math.radians(50) and distance > CLOSE_REACH:
            continue
        score = distance + angle * 0.8
        if best is None or score < best[0]:
            best = (score, station)
    return best[1] if best else None
