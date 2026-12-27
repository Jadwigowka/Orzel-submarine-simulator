"""Renderer 3D wnętrza okrętu i poruszanie się postaci.

Model powstaje z interior_layout, czyli z tych samych danych co kolizje.
Geometria jest proceduralna i nie wymaga dodatkowych assetów.
"""
from array import array
import math

import arcade
from arcade import gl

import interior_layout as layout
from interior_projection import project_world_point
import ship_commands
from ship_models import Mesh
from crew_movement import (
    advance_crew_walkers, create_torpedo_reload_task, advance_torpedo_reload_task,
    create_station_movement_task, advance_station_movement_task,
)
from crew_task_scheduler import CrewTaskError, CrewTaskScheduler
from pump_system import get_crew_task_scheduler, save_crew_task_scheduler
from ship_inventory import ensure_inventory
from damage_model import COMPARTMENTS, ensure_damage_state


VERTEX_SHADER = """#version 330
uniform WindowBlock {
    mat4 projection;
    mat4 view;
} window;
uniform vec3 offset;
in vec3 in_position;
in vec3 in_color;
in vec3 in_normal;
out vec3 vertex_color;
out vec3 normal;
out vec3 world;
void main() {
    world = in_position + offset;
    normal = in_normal;
    gl_Position = window.projection * window.view * vec4(world, 1.0);
    vertex_color = in_color;
}
"""

LAMP_START, LAMP_STEP, LAMP_COUNT = -13.75, 2.5, 12

# Lampy stoją co LAMP_STEP, więc wystarczą dwie najbliższe: koszt na piksel
# nie rośnie z długością okrętu, co ma znaczenie na starych układach graficznych.
FRAGMENT_SHADER = """#version 330
in vec3 vertex_color;
in vec3 normal;
in vec3 world;
out vec4 fragColor;
uniform vec3 eye;
uniform float ambient;
vec3 lamp_light(vec3 n, vec3 lamp) {
    vec3 to_lamp = lamp - world;
    float d2 = dot(to_lamp, to_lamp);
    float diffuse = max(dot(n, to_lamp) * inversesqrt(d2), 0.0);
    return vec3(1.0, 0.86, 0.62) * diffuse * 1.5 / (1.0 + 0.55 * d2);
}
void main() {
    // Barwa powyżej 1.0 oznacza powierzchnię świecącą (klosz lampy, kontrolka).
    if (max(vertex_color.r, max(vertex_color.g, vertex_color.b)) > 1.0) {
        fragColor = vec4(vertex_color, 1.0);
        return;
    }
    vec3 n = normalize(normal);
    if (dot(n, eye - world) < 0.0) n = -n;
    vec3 light = vec3(ambient) * (0.8 + 0.2 * n.y);
    if (world.y > %(tower)s) {
        light += lamp_light(n, vec3(0.2, %(tower_lamp)s, 0.0));
    } else {
        float index = clamp(floor((world.x - (%(start)s)) / %(step)s), 0.0, %(last)s);
        float x = %(start)s + index * %(step)s;
        light += lamp_light(n, vec3(x, 1.45, 0.0));
        light += lamp_light(n, vec3(x + %(step)s, 1.45, 0.0));
    }
    fragColor = vec4(vertex_color * light, 1.0);
}
""" % {"tower": f"{layout.CEILING_Y + 0.1:.2f}", "tower_lamp": f"{layout.TOWER_CEILING_Y - 0.4:.2f}",
       "start": f"{LAMP_START:.2f}", "step": f"{LAMP_STEP:.2f}", "last": f"{LAMP_COUNT - 2:.1f}"}


def _triangle(out, a, b, c, color):
    u = [b[i] - a[i] for i in range(3)]
    w = [c[i] - a[i] for i in range(3)]
    normal = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
    for point in (a, b, c):
        out.extend((*point, *color, *normal))


def _quad(out, a, b, c, d, color):
    _triangle(out, a, b, c, color)
    _triangle(out, a, c, d, color)


def _box(out, x0, y0, z0, x1, y1, z1, color, omit=()):
    p = {
        "000": (x0, y0, z0), "001": (x0, y0, z1),
        "010": (x0, y1, z0), "011": (x0, y1, z1),
        "100": (x1, y0, z0), "101": (x1, y0, z1),
        "110": (x1, y1, z0), "111": (x1, y1, z1),
    }
    faces = {
        "front": ("000", "100", "110", "010"),
        "back": ("101", "001", "011", "111"),
        "left": ("001", "000", "010", "011"),
        "right": ("100", "101", "111", "110"),
        "top": ("010", "110", "111", "011"),
        "bottom": ("001", "101", "100", "000"),
    }
    for name, keys in faces.items():
        if name not in omit:
            _quad(out, *(p[key] for key in keys), color)


GREEN_LAMP, RED_LAMP = (0.35, 1.25, 0.45), (1.30, 0.30, 0.22)
BRASS, STEEL, DARK_STEEL = (0.70, 0.56, 0.28), (0.45, 0.49, 0.48), (0.24, 0.25, 0.24)
WALL, FRAME, DOOR_TRIM = (0.31, 0.34, 0.32), (0.40, 0.43, 0.40), (0.50, 0.49, 0.42)


def _gauge(mesh, x, y, z, radius=0.12):
    """Zegar na ścianie; tarcza zwrócona do środka okrętu."""
    side = 1 if z < 0 else -1
    mesh.cylinder((x, y, z), (x, y, z + 0.05 * side), radius, BRASS, segments=14)
    mesh.cylinder((x, y, z + 0.05 * side), (x, y, z + 0.06 * side), radius * 0.82, (0.90, 0.89, 0.80), segments=14)
    mesh.cylinder((x, y, z + 0.07 * side), (x + radius * 0.5, y + radius * 0.4, z + 0.07 * side),
                  0.008, (0.10, 0.10, 0.10), segments=4)


def _bunks(v, solid):
    """Dwupiętrowe koje mieszczące się dokładnie w bryle kolizji."""
    x0, x1, z0, z1 = solid.x0, solid.x1, solid.z0, solid.z1
    # Zamykane schowki pod dolną koją.
    _box(v, x0 + 0.04, layout.FLOOR_Y, z0, x1 - 0.04, -1.00, z1 - 0.04 if z0 < 0 else z1, (0.28, 0.31, 0.30))
    for base_y in (-0.88, 0.02):
        _box(v, x0, base_y - 0.08, z0, x1, base_y, z1, (0.25, 0.29, 0.29))
        _box(v, x0 + 0.05, base_y, z0 + 0.05, x1 - 0.05, base_y + 0.14, z1 - 0.05, (0.42, 0.38, 0.31))
        _box(v, x0 + 0.10, base_y + 0.14, z0 + 0.09, x0 + 0.48, base_y + 0.22, z1 - 0.09, (0.78, 0.76, 0.68))
    for x in (x0, x1 - 0.05):
        for z in (z0, z1 - 0.05):
            _box(v, x, layout.FLOOR_Y, z, x + 0.05, 0.55, z + 0.05, (0.48, 0.49, 0.45))


def _engine(v, mesh, solid, electric):
    """Blok silnika z osprzętem w obrębie bryły kolizji."""
    x0, x1, z0, z1, top = solid.x0, solid.x1, solid.z0, solid.z1, solid.y1
    middle = (z0 + z1) / 2
    inner = z1 if z0 < 0 else z0
    side = 1 if z0 < 0 else -1
    _box(v, x0, layout.FLOOR_Y, z0, x1, layout.FLOOR_Y + 0.25, z1, DARK_STEEL)
    if electric:
        mesh.cylinder((x0 + 0.1, -0.85, middle), (x1 - 0.1, -0.85, middle), 0.44, solid.color, segments=20)
        for x in (x0 + 0.45, x1 - 0.55):
            mesh.cylinder((x, -0.85, middle), (x + 0.10, -0.85, middle), 0.449, BRASS, segments=20)
        _box(v, x0 + 0.6, -0.45, z0 + 0.2, x1 - 0.6, top, z1 - 0.2, (0.24, 0.29, 0.32))
        return
    _box(v, x0, layout.FLOOR_Y + 0.25, z0, x1, top - 0.35, z1, solid.color)
    _box(v, x0 + 0.1, top - 0.35, z0 + 0.12, x1 - 0.1, top - 0.10, z1 - 0.12, (0.38, 0.42, 0.39))
    count = 6
    for i in range(count):
        x = x0 + (i + 0.5) * (x1 - x0) / count
        mesh.cylinder((x, top - 0.10, middle), (x, top + 0.04, middle), 0.13, BRASS, segments=12)
        # Pokrywy inspekcyjne od strony przejścia.
        mesh.cylinder((x, -0.75, inner - 0.02 * side), (x, -0.75, inner + 0.03 * side), 0.14, (0.44, 0.47, 0.44), segments=12)
    mesh.cylinder((x0 + 0.1, top + 0.12, middle + 0.22 * -side), (x1 - 0.1, top + 0.12, middle + 0.22 * -side),
                  0.08, (0.62, 0.42, 0.26), segments=10)


def _ladder(mesh, solid, y0, y1):
    """Drabinka w płaszczyźnie równoległej do osi okrętu."""
    z = (solid.z0 + solid.z1) / 2
    for x in (solid.x0 + 0.05, solid.x1 - 0.05):
        mesh.cylinder((x, y0, z), (x, y1, z), 0.035, (0.58, 0.58, 0.52), segments=8)
    count = int((y1 - y0) / 0.32)
    for i in range(count):
        y = y0 + 0.25 + i * 0.32
        mesh.cylinder((solid.x0 + 0.05, y, z), (solid.x1 - 0.05, y, z), 0.025, (0.72, 0.68, 0.55), segments=6)


def _hull(v, mesh, cutaway):
    """Poszycie, wręgi, grodzie i drzwi wodoszczelne."""
    length, floor, ceiling = layout.HALF_LENGTH, layout.FLOOR_Y, layout.CEILING_Y
    half, chamfer_y, chamfer_z = layout.HALF_WIDTH, 0.95, 1.20
    _box(v, -length, floor - 0.2, -2.0, length, floor, 2.0, (0.25, 0.27, 0.25))
    if not cutaway:
        for side in (-1, 1):
            z = half * side
            _quad(v, (-length, floor, z), (length, floor, z), (length, chamfer_y, z), (-length, chamfer_y, z), WALL)
            _quad(v, (-length, chamfer_y, z), (length, chamfer_y, z),
                  (length, ceiling, chamfer_z * side), (-length, ceiling, chamfer_z * side), (0.33, 0.35, 0.32))
        _quad(v, (-length, ceiling, -chamfer_z), (length, ceiling, -chamfer_z),
              (length, ceiling, chamfer_z), (-length, ceiling, chamfer_z), (0.34, 0.35, 0.31))
        for i in range(int(length * 2)):
            x = -length + 0.5 + i
            for side in (-1, 1):
                a, b = sorted((half * side, (half - 0.05) * side))
                _box(v, x, floor, a, x + 0.06, chamfer_y, b, FRAME)
    door, top = layout.DOOR_HALF_WIDTH, layout.DOOR_TOP_Y
    for x in layout.BULKHEADS:
        a, b = x - layout.WALL_HALF, x + layout.WALL_HALF
        color = (0.38, 0.40, 0.36)
        _box(v, a, floor, -half, b, ceiling, -door, color)
        _box(v, a, floor, door, b, ceiling, half, color)
        _box(v, a, top, -door, b, ceiling, door, color)
        # Rama wokół otworu nie zwęża przejścia: leży na licu grodzi.
        for face0, face1 in ((a - 0.04, a), (b, b + 0.04)):
            _box(v, face0, floor, -door - 0.10, face1, top + 0.10, -door, DOOR_TRIM)
            _box(v, face0, floor, door, face1, top + 0.10, door + 0.10, DOOR_TRIM)
            _box(v, face0, top, -door, face1, top + 0.10, door, DOOR_TRIM)
        # Otwarte drzwi wodoszczelne przylegają do grodzi obok przejścia.
        _box(v, b + 0.04, floor + 0.08, door + 0.12, b + 0.10, top, half - 0.10, (0.44, 0.45, 0.39))
        mesh.cylinder((b + 0.10, -0.45, 1.17), (b + 0.13, -0.45, 1.17), 0.16, BRASS, segments=14)
        # Próg w kolorze ostrzegawczym, w poziomie podłogi.
        _box(v, a, floor, -door, b, floor + 0.02, door, (0.62, 0.50, 0.22))
    for x in (-length, length - 0.05):
        _box(v, x, floor, -half, x + 0.05, ceiling, half, (0.36, 0.39, 0.37))


def _build_interior(cutaway=False, front_launchers=4, back_launchers=0, damage_state=None):
    v = []
    mesh = Mesh()
    floor, ceiling = layout.FLOOR_Y, layout.CEILING_Y
    named = {solid.name: solid for solid in layout.FURNITURE}
    _hull(v, mesh, cutaway)
    # Bryły wyposażenia rysujemy z tej samej listy, z której liczymy kolizje.
    for solid in layout.FURNITURE:
        if not solid.drawn or solid.name.startswith(("diesel", "silnik")):
            continue
        _box(v, solid.x0, solid.y0, solid.z0, solid.x1, solid.y1, solid.z1, solid.color)
        inner = solid.z1 if solid.z0 < 0 else solid.z0
        a, b = sorted((inner, inner + (0.015 if solid.z0 < 0 else -0.015)))
        _box(v, solid.x0 + 0.06, floor + 0.12, a, solid.x1 - 0.06, solid.y1 - 0.10, b,
             tuple(c * 0.75 for c in solid.color))
    for name in ("diesel LB", "diesel PB"):
        _engine(v, mesh, named[name], False)
    for name in ("silnik elektryczny LB", "silnik elektryczny PB"):
        _engine(v, mesh, named[name], True)
    for name in ("koje LB", "koje PB", "koje oficerskie"):
        _bunks(v, named[name])

    # Wyrzutnie: liczba i strona zależą od typu okrętu.
    bow, stern = named["wyrzutnie dziobowe"], named["wyrzutnie rufowe"]
    spots = ((-0.55, -0.95), (0.55, -0.95), (-0.55, -0.15), (0.55, -0.15))
    for z, y in spots[:max(0, min(4, front_launchers))]:
        _launcher(mesh, bow.x0 + 0.18, bow.x1, y, z)
    for z, y in spots[:max(0, min(4, back_launchers))]:
        _launcher(mesh, stern.x1 - 0.18, stern.x0, y, z)
    # Kontrolki przy wyrzutniach i trymerownia za nimi.
    for x0, x1 in ((bow.x0 + 0.35, bow.x1), (stern.x0, stern.x1 - 0.35)):
        for a, b in ((-1.80, -1.0), (1.0, 1.80)):
            _box(v, x0, floor, a, x1, 0.4, b, (0.30, 0.33, 0.31))

    # Torpedy zapasowe na stelażach.
    for name in ("torpedy zapasowe LB", "torpedy zapasowe PB"):
        rack = named[name]
        middle = (rack.z0 + rack.z1) / 2
        for y in (-1.18, -0.62):
            mesh.cylinder((rack.x0 + 0.1, y, middle), (rack.x1 - 0.55, y, middle), 0.21, (0.40, 0.44, 0.42), segments=16)
            mesh.cylinder((rack.x1 - 0.55, y, middle), (rack.x1 - 0.1, y, middle), 0.21, (0.62, 0.20, 0.14), 0.05, 16)
        for x in (rack.x0 + 0.4, rack.x0 + 1.7, rack.x0 + 2.8):
            _box(v, x, floor, rack.z0, x + 0.08, rack.y1, rack.z0 + 0.10, DARK_STEEL)
            _box(v, x, floor, rack.z1 - 0.10, x + 0.08, rack.y1, rack.z1, DARK_STEEL)
            for y in (-1.44, -0.88):
                _box(v, x, y, rack.z0, x + 0.08, y + 0.05, rack.z1, DARK_STEEL)

    # Centrala: ster, telegraf maszynowy, mapa, hydrofony, pulpit min.
    helm = named["stanowisko sterowe"]
    mesh.cylinder((3.15, -0.30, helm.z1 - 0.05), (3.15, -0.30, helm.z1), 0.27, (0.55, 0.40, 0.18), segments=20)
    mesh.cylinder((3.15, -0.30, helm.z1), (3.15, -0.30, helm.z1 + 0.03), 0.05, BRASS, segments=10)
    mesh.cylinder((3.48, -0.50, -1.45), (3.48, -0.18, -1.45), 0.10, BRASS, segments=14)
    for x in (2.80, 3.10, 3.40):
        _gauge(mesh, x, 0.35, -1.78, 0.13)
    chart = named["stół nawigacyjny"]
    _box(v, chart.x0 + 0.08, chart.y1, chart.z0 + 0.06, chart.x1 - 0.08, chart.y1 + 0.02, chart.z1 - 0.06, (0.86, 0.83, 0.70))
    _box(v, chart.x0 + 0.30, chart.y1 + 0.02, -1.55, chart.x0 + 0.62, chart.y1 + 0.025, -1.20, (0.45, 0.58, 0.62))
    _box(v, chart.x0 + 0.75, chart.y1 + 0.02, -1.45, chart.x0 + 1.15, chart.y1 + 0.025, -1.42, (0.55, 0.20, 0.14))
    phones = named["hydrofony"]
    for x in (2.85, 3.35):
        mesh.cylinder((x, -0.45, 1.45), (x, -0.30, 1.45), 0.12, BRASS, segments=14)
    _box(v, phones.x0 + 0.1, -0.45, 1.55, phones.x1 - 0.1, 0.15, 1.72, (0.20, 0.24, 0.27))
    mesh.cylinder((3.10, -0.13, 1.54), (3.10, -0.13, 1.55), 0.17, (0.25, 0.75, 0.55), segments=18)
    mines = named["pulpit min"]
    for i in range(4):
        x = mines.x0 + 0.15 + i * 0.2
        mesh.cylinder((x, mines.y1, -1.42), (x, mines.y1 + 0.18, -1.42), 0.025, RED_LAMP, segments=8)
    column = named["kolumna peryskopu"]
    px, pz = (column.x0 + column.x1) / 2, (column.z0 + column.z1) / 2
    mesh.cylinder((px, floor, pz), (px, layout.TOWER_CEILING_Y, pz), 0.14, (0.60, 0.62, 0.58), segments=18)
    mesh.cylinder((px, -0.12, pz), (px, 0.30, pz), 0.18, (0.20, 0.22, 0.22), segments=18)
    mesh.cylinder((px, 0.12, pz - 0.18), (px, 0.12, pz - 0.28), 0.05, (0.08, 0.08, 0.08), segments=12)
    mesh.cylinder((px - 0.34, -0.02, pz), (px + 0.34, -0.02, pz), 0.025, (0.12, 0.12, 0.12), segments=8)

    # Pulpit maszynowy, radiostacja, szafa broni, stół i kuchnia.
    engine_desk = named["pulpit maszynowy"]
    for i, color in enumerate((GREEN_LAMP, RED_LAMP)):
        mesh.cylinder((-5.78 + i * 0.26, engine_desk.y1, -1.32), (-5.78 + i * 0.26, engine_desk.y1 + 0.04, -1.32), 0.04, color, segments=8)
    for x in (-5.80, -5.50):
        _gauge(mesh, x, 0.10, -1.78)
    radio = named["radiostacja"]
    _box(v, radio.x0 + 0.08, radio.y1, 1.42, radio.x1 - 0.08, 0.30, 1.72, (0.17, 0.22, 0.24))
    for i in range(4):
        x = radio.x0 + 0.22 + i * 0.25
        mesh.cylinder((x, 0.05, 1.42), (x, 0.05, 1.39), 0.07, (0.80, 0.78, 0.66), segments=12)
        mesh.cylinder((x, -0.25, 1.42), (x, -0.25, 1.38), 0.05, (0.12, 0.12, 0.12), segments=10)
    armory = named["szafa broni"]
    for shelf_y in (-0.95, -0.30, 0.35):
        _box(v, armory.x0 + 0.05, shelf_y, armory.z0 - 0.02, armory.x1 - 0.05, shelf_y + 0.05, armory.z0, (0.53, 0.48, 0.36))
    for i in range(5):
        x = armory.x0 + 0.18 + i * 0.21
        mesh.cylinder((x, -0.88, armory.z0 - 0.02), (x, -0.35, armory.z0 - 0.02), 0.018, (0.30, 0.20, 0.12), segments=6)
    galley = named["kuchnia"]
    for x in (galley.x0 + 0.18, galley.x0 + 0.50):
        mesh.cylinder((x, galley.y1, 1.42), (x, galley.y1 + 0.02, 1.42), 0.12, (0.10, 0.10, 0.10), segments=14)

    # Włazy do przedziałów akumulatorowych pod podłogą (poziomo, nie przeszkadzają).
    for x in (-3.6, 5.6):
        _box(v, x - 0.40, floor, -0.35, x + 0.40, floor + 0.012, 0.35, (0.55, 0.47, 0.20))
        _box(v, x - 0.34, floor, -0.29, x + 0.34, floor + 0.018, 0.29, (0.27, 0.30, 0.30))
    x = -13.4
    while x < 13.5:
        if all(abs(x - wall) > 0.3 for wall in layout.BULKHEADS):
            _box(v, x, floor, -0.48, x + 0.06, floor + 0.008, 0.48, (0.36, 0.38, 0.35))
        x += 0.9

    # Rurociągi pod stropem i przewód awaryjny; wszystkie ponad głową gracza.
    for side in (-1, 1):
        for z, y, radius, color in ((1.12, 1.60, 0.07, (0.52, 0.52, 0.46)), (1.34, 1.40, 0.05, (0.66, 0.40, 0.24)),
                                    (1.50, 1.20, 0.04, (0.30, 0.42, 0.48))):
            if side < 0 and radius == 0.05:
                color = (0.62, 0.16, 0.12)
            mesh.cylinder((-14.9, y, z * side), (14.9, y, z * side), radius, color, segments=8)
    for i in range(LAMP_COUNT):
        x = LAMP_START + i * LAMP_STEP
        _box(v, x - 0.17, 1.70, -0.17, x + 0.17, 1.80, 0.17, (1.45, 1.35, 1.10))

    # Kiosk: osobny poziom nad centralą, dostępny drabinką.
    ladder = named["drabinka kiosku"]
    _ladder(mesh, ladder, floor, layout.CEILING_Y)
    x0, x1, z0, z1 = layout.TOWER_BOUNDS
    _box(v, ladder.x0 - 0.1, ceiling - 0.03, 0.55, ladder.x1 + 0.1, ceiling - 0.01, 1.18, (0.05, 0.06, 0.06))
    if not cutaway:
        y0, y1 = layout.TOWER_FLOOR_Y, layout.TOWER_CEILING_Y
        _box(v, x0 - 0.1, y0 - 0.1, z0 - 0.1, x1 + 0.1, y0, z1 + 0.1, (0.25, 0.27, 0.25))
        # Strop z rzeczywistym otworem na okrągły właz.
        _box(v, x0 - 0.1, y1, z0 - 0.1, 0.27, y1 + 0.1, z1 + 0.1, (0.34, 0.35, 0.31))
        _box(v, 0.93, y1, z0 - 0.1, x1 + 0.1, y1 + 0.1, z1 + 0.1, (0.34, 0.35, 0.31))
        _box(v, 0.27, y1, z0 - 0.1, 0.93, y1 + 0.1, -0.95, (0.34, 0.35, 0.31))
        _box(v, 0.27, y1, -0.29, 0.93, y1 + 0.1, z1 + 0.1, (0.34, 0.35, 0.31))
        for a, b in ((x0 - 0.1, x0), (x1, x1 + 0.1)):
            _box(v, a, y0, z0 - 0.1, b, y1, z1 + 0.1, WALL)
        for a, b in ((z0 - 0.1, z0), (z1, z1 + 0.1)):
            _box(v, x0, y0, a, x1, y1, b, WALL)
        # Zejście do centrali oraz drabinka i właz na pokład.
        _box(v, -0.72, y0, 0.55, -0.08, y0 + 0.02, 1.02, (0.05, 0.06, 0.06))
        hatch = named["drabinka włazu"]
        _ladder(mesh, hatch, y0, y1)
        mesh.cylinder((0.60, y1 - 0.02, -0.62), (0.60, y1 - 0.10, -0.62), 0.38, (0.44, 0.46, 0.40), segments=22)
        mesh.cylinder((0.60, y1 - 0.10, -0.62), (0.60, y1 - 0.14, -0.62), 0.14, BRASS, segments=14)
        _box(v, 0.03, y1 - 0.12, -0.10, 0.37, y1 - 0.02, 0.10, (1.45, 1.35, 1.10))
        _gauge(mesh, 1.30, y0 + 1.6, z0 + 0.01)
        # Ręczne sterowanie i telegraf wewnątrz kiosku.
        _box(v, 0.86, y0, -0.56, 1.44, y0 + 0.52, -0.14, (0.19, 0.24, 0.25))
        mesh.cylinder((1.15, y0 + 0.78, -0.35), (1.15, y0 + 0.78, -0.18),
                      0.29, (0.42, 0.34, 0.19), segments=24)
        mesh.cylinder((1.15, y0 + 0.78, -0.36), (1.15, y0 + 0.78, -0.17),
                      0.055, BRASS, segments=12)
        for angle in (0.0, math.pi / 2, math.pi, math.pi * 1.5):
            ex = 1.15 + math.cos(angle) * 0.24
            ey = y0 + 0.78 + math.sin(angle) * 0.24
            mesh.cylinder((1.15, y0 + 0.78, -0.25), (ex, ey, -0.25),
                          0.025, DARK_STEEL, segments=8)
        for index, color in enumerate((GREEN_LAMP, RED_LAMP, (0.82, 0.67, 0.28))):
            mesh.cylinder((0.82 + index * 0.20, y0 + 0.58, -0.55),
                          (0.82 + index * 0.20, y0 + 0.66, -0.55),
                          0.045, color, segments=10)
    v.extend(mesh.data)
    if damage_state:
        from damage_geometry import damage_overlay_boxes
        for key, _label, x0, x1 in COMPARTMENTS:
            section = damage_state.get(key, {})
            overlays = damage_overlay_boxes(
                x0, x1, floor,
                section.get("integrity", 100.0),
                section.get("flooding", 0.0),
            )
            for _kind, bounds, color in overlays:
                _box(v, *bounds, color)
    return v


def _launcher(mesh, inner, outer, y, z):
    """Tylna część wyrzutni z mosiężną pokrywą i pokrętłem."""
    direction = 1 if outer > inner else -1
    mesh.cylinder((inner, y, z), (outer, y, z), 0.32, STEEL, segments=20)
    mesh.cylinder((inner - 0.08 * direction, y, z), (inner, y, z), 0.36, BRASS, segments=20)
    mesh.cylinder((inner - 0.18 * direction, y, z), (inner - 0.08 * direction, y, z), 0.07, (0.62, 0.20, 0.14), segments=10)



def _hatch_cover_vertices(center, angle):
    """Okrągła pokrywa włazu obracana wokół zawiasu."""
    mesh = Mesh()
    cx, cy, cz = center
    radius = 0.31
    hinge_z = cz + radius
    cosine, sine = math.cos(angle), math.sin(angle)

    def hinge_point(x, y, z):
        dz = z - hinge_z
        return (x, y - dz * sine, hinge_z + dz * cosine)

    middle = hinge_point(cx, cy, cz)
    points = []
    for index in range(24):
        theta = math.tau * index / 24
        points.append(hinge_point(cx + radius * math.cos(theta), cy,
                                  cz + radius * math.sin(theta)))
    for index in range(24):
        mesh.tri(middle, points[index], points[(index + 1) % 24], (0.37, 0.42, 0.41))
    mesh.cylinder(hinge_point(cx - radius, cy, hinge_z),
                  hinge_point(cx + radius, cy, hinge_z), 0.025, (0.62, 0.52, 0.30), segments=12)
    return mesh.data


def _build_deck():
    """Model pokładu dostępny pieszo: poszycie, kiosk, relingi i działo."""
    v, mesh = [], Mesh()
    # Morze pod pokładem i niebo renderowane jako tło widoku zewnętrznego.
    _box(v, -100.0, -0.72, -100.0, 100.0, -0.68, 100.0, (0.035, 0.16, 0.20))
    mesh.box(-14.8, 14.8, -0.55, 0.22, -1.78, 1.78, (0.18, 0.23, 0.25), 0.22)
    _box(v, -14.2, 0.22, -1.55, 14.2, 0.30, 1.55, (0.28, 0.32, 0.31))
    for x in range(-13, 14, 2):
        _box(v, x, 0.302, -1.42, x + 0.035, 0.31, 1.42, (0.43, 0.45, 0.41))
    for z in (-1.25, 1.25):
        _box(v, -13.8, 0.31, z, 13.8, 0.34, z + 0.035, (0.48, 0.39, 0.23))
    mesh.box(-1.25, 1.55, 0.28, 2.35, -0.92, 0.92, (0.25, 0.30, 0.31), 0.16)
    _box(v, -1.05, 2.35, -0.72, 1.35, 2.48, 0.72, (0.16, 0.21, 0.23))
    for z in (-0.62, 0.62):
        _box(v, -0.92, 1.35, z, 1.18, 2.05, z + 0.08, (0.12, 0.17, 0.18))
    mesh.cylinder((0.60, 0.31, -1.38), (0.60, 0.43, -1.38), 0.48, BRASS, segments=24)
    mesh.cylinder((0.60, 0.43, -1.38), (0.60, 0.47, -1.38), 0.39, DARK_STEEL, segments=24)
    mesh.cylinder((8.70, 0.31, 0.0), (8.70, 0.72, 0.0), 0.52, DARK_STEEL, segments=24)
    mesh.cylinder((8.70, 0.72, 0.0), (8.70, 0.88, 0.0), 0.34, BRASS, segments=20)
    # Lufa jest osobną geometrią aktualizowaną przy zmianie kąta i podniesienia.
    for side in (-1, 1):
        mesh.cylinder((8.45, 0.75, side * 0.42), (8.95, 0.75, side * 0.42), 0.045, BRASS, segments=8)
    for z in (-1.48, 1.48):
        for x in range(-14, 15, 2):
            mesh.cylinder((x, 0.32, z), (x, 0.88, z), 0.035, STEEL, segments=8)
        mesh.cylinder((-14.2, 0.88, z), (14.2, 0.88, z), 0.035, BRASS, segments=8)
    for x in (-1.35, 1.65):
        for z in (-1.0, 1.0):
            mesh.cylinder((x, 0.35, z), (x, 1.05, z), 0.035, STEEL, segments=8)
    v.extend(mesh.data)
    return v


class SubmarineInteriorRenderer:
    """Postać we wnętrzu, stanowiska i kamera (pierwszoosobowa lub przekrój)."""

    PANELS = ("navigation", "ballast", "engines", "radio", "torpedoes", "sonar")

    def __init__(self, window, game_data=None):
        self.window = window
        self.game_data = game_data
        self.ctx = window.ctx
        self.program = self.ctx.program(
            vertex_shader=VERTEX_SHADER, fragment_shader=FRAGMENT_SHADER
        )
        self.geometries = {}
        self.geometry_signatures = {}
        has_aft_tubes = bool(getattr(game_data, "back_torpedo_launchers", 0))
        self.stations = tuple(
            station for station in layout.STATIONS
            if station.key != "torpedoes_aft" or has_aft_tubes
        )
        self.mode = "first"
        self.level = 0
        self.position = [layout.SPAWN[0], layout.eye_y(0), layout.SPAWN[1]]
        self.yaw = 0.0
        self.pitch = 0.0
        self.distance = 25.0
        self.message = "WASD — ruch, SHIFT — bieg, mysz — rozglądanie, F — obsługa urządzenia."
        self.message_timer = 8.0
        self.selected_station_index = 0
        # Stanowisko, przy którym gracz pracuje; blokuje chodzenie, nie rozglądanie.
        self.active_station = None
        self.path = []
        self.inventory_open = False
        # Ruch postaci: faza kroku napędza kołysanie kamery podczas marszu i biegu.
        self.walk_phase = 0.0
        self.move_velocity = [0.0, 0.0]
        self.is_moving = False
        self.is_running = False
        # Wyjście przez właz jest krótką animacją, a nie natychmiastowym teleportem.
        self.hatch_exit_remaining = 0.0
        self.hatch_exit_duration = 1.45
        self.hatch_angle = 0.0
        self.hatch_target = 0.0
        self.hatch_exit_pending = False
        self.hatch_entry_pending = False
        self.hatch_entry_remaining = 0.0
        self.hatch_entry_start_y = self.position[1]
        self.ladder_transition = None
        self.hatch_geometry_cache = {}
        self.hatch_exit_start_y = self.position[1]
        self.hatch_exit_start_yaw = self.yaw
        self.deck_entry_remaining = 0.0
        self.deck_roll_phase = 0.0
        self.deck_gun_recoil = 0.0
        # Prośba do widoku gry: "deck", "enter_submarine", "map" albo "optics".
        self.request = None
        if game_data is not None:
            ensure_inventory(game_data)
        self.crew_walkers = []
        self.torpedo_reload_task = None
        crew_by_id = {
            crew_id: member for crew_id, member in getattr(game_data, "crew", {}).items()
            if isinstance(member, dict)
        } if game_data is not None else {}
        self.crew_scheduler = (
            get_crew_task_scheduler(game_data)
            if game_data is not None else CrewTaskScheduler(crew={})
        )
        self.crew_walker_by_id = {}
        for index, (crew_id, member) in enumerate(list(crew_by_id.items())[:8]):
            self.crew_walkers.append({
                "crew_id": crew_id,
                "name": member.get("name", f"Marynarz {index + 1}"),
                "x": -12.0 + index * 3.3,
                "z": -0.26 if index % 2 else 0.26,
                "level": 0,
                "direction": 1 if index % 2 == 0 else -1,
                "speed": 0.42 + (index % 3) * 0.09,
                "walk_phase": index * 0.7,
            })
            self.crew_walker_by_id[crew_id] = index
        self._restore_torpedo_reload_task()
        self._restore_station_movement_tasks()
        self.crew_geometries = {}
        self.deck_gun_geometry = None
        self.deck_gun_state = None
        # Ostatnia kamera 3D pozwala rysować interfejs przy rzeczywistym stanowisku,
        # zamiast zasłaniać całe wnętrze osobnym ekranem.
        self.camera_projection = None
        if self.crew_walkers:
            for facing in (-1, 1):
                for gait in range(4):
                    self.crew_geometries[(facing, gait)] = self._geometry(self._crew_model(facing, gait))
            torpedo_mesh = Mesh()
            torpedo_mesh.cylinder((-0.82, 0.0, 0.0), (0.82, 0.0, 0.0),
                                  0.095, (0.43, 0.48, 0.50), segments=14)
            torpedo_mesh.cylinder((0.82, 0.0, 0.0), (0.98, 0.0, 0.0),
                                  0.095, (0.66, 0.69, 0.67), radius_b=0.012, segments=14)
            self.torpedo_geometry = self._geometry(torpedo_mesh.data)
        else:
            self.torpedo_geometry = None

    def _geometry(self, vertices):
        buffer = self.ctx.buffer(data=array("f", vertices).tobytes())
        return self.ctx.geometry(
            [gl.BufferDescription(buffer, "3f 3f 3f", ["in_position", "in_color", "in_normal"])],
            mode=self.ctx.TRIANGLES,
        )

    def _scene(self):
        """Scena odświeża się po zmianie zalania, nie gromadząc starych geometrii."""
        if self.mode == "deck":
            damage_state, signature = None, None
        else:
            damage_state = ensure_damage_state(self.game_data) if self.game_data is not None else None
            signature = tuple(
                (key, round(float(damage_state[key]["integrity"])),
                 round(float(damage_state[key]["flooding"])))
                for key, _label, _x0, _x1 in COMPARTMENTS
            ) if damage_state else ()
        if (self.mode not in self.geometries
                or self.geometry_signatures.get(self.mode) != signature):
            vertices = (_build_deck() if self.mode == "deck" else _build_interior(
                cutaway=self.mode == "cutaway",
                front_launchers=getattr(self.game_data, "front_torpedo_launchers", 4) or 0,
                back_launchers=getattr(self.game_data, "back_torpedo_launchers", 0) or 0,
                damage_state=damage_state,
            ))
            # Pod tym kluczem przechowujemy tylko aktualną geometrię danego trybu.
            self.geometries[self.mode] = self._geometry(vertices)
            self.geometry_signatures[self.mode] = signature
        return self.geometries[self.mode]

    @staticmethod
    def _crew_model(facing=1, gait=0):
        """Prosty model marynarza z twarzą i czterema fazami chodu."""
        mesh = Mesh()
        uniform, skin, boots = (0.12, 0.20, 0.25), (0.64, 0.48, 0.35), (0.08, 0.09, 0.09)
        eye_white, eye_dark = (0.88, 0.84, 0.72), (0.025, 0.035, 0.04)
        stride = (0.10, 0.0, -0.10, 0.0)[gait % 4]
        mesh.box(-0.13, 0.13, 0.72, 1.32, -0.19, 0.19, uniform, 0.02)
        # Głowa, kark, nos, oczy i usta — twarz zwrócona w lokalny kierunek marszu.
        mesh.cylinder((0.0, 1.32, 0.0), (0.0, 1.40, 0.0), 0.05, skin, segments=10)
        mesh.cylinder((0.0, 1.38, 0.0), (0.0, 1.52, 0.0), 0.09, skin, 0.11, 12)
        mesh.box(-0.025, 0.025, 1.445, 1.49, -0.115, -0.075, skin)
        for eye_x in (-0.043, 0.043):
            mesh.box(eye_x - 0.014, eye_x + 0.014, 1.475, 1.495, -0.108, -0.095, eye_white)
            mesh.box(eye_x - 0.006, eye_x + 0.006, 1.478, 1.491, -0.114, -0.106, eye_dark)
        mesh.box(-0.025, 0.025, 1.425, 1.433, -0.108, -0.096, (0.22, 0.08, 0.07))
        # Ręce i nogi poruszają się w przeciwnych fazach.
        for side in (-1, 1):
            a, b = sorted((side * 0.20, side * 0.29))
            arm_stride = -stride if side < 0 else stride
            leg_stride = stride if side < 0 else -stride
            arm_center = (a + b) / 2 + arm_stride
            mesh.box(-0.07, 0.07, 0.72, 1.28, arm_center - 0.045, arm_center + 0.045, uniform)
            a, b = sorted((side * 0.02, side * 0.16))
            leg_center = (a + b) / 2 + leg_stride
            mesh.box(-0.09, 0.09, 0.08, 0.74, leg_center - 0.07, leg_center + 0.07, uniform)
            mesh.box(-0.11, 0.15, 0.0, 0.10, leg_center - 0.07, leg_center + 0.07, boots)
        # Granatowa czapka z daszkiem.
        mesh.cylinder((0.0, 1.58, 0.0), (0.0, 1.64, 0.0), 0.12, (0.05, 0.07, 0.13), 0.13, 12)
        mesh.box(-0.13, 0.13, 1.57, 1.60, -0.18, -0.08, (0.04, 0.06, 0.11))
        # Obrót modelu tak, by marynarz patrzył zgodnie z kierunkiem ruchu wzdłuż osi X.
        data = mesh.data
        for index in range(0, len(data), 9):
            x, y, z = data[index:index + 3]
            nx, ny, nz = data[index + 6:index + 9]
            if facing >= 0:
                data[index:index + 3] = [-z, y, x]
                data[index + 6:index + 9] = [-nz, ny, nx]
            else:
                data[index:index + 3] = [z, y, -x]
                data[index + 6:index + 9] = [nz, ny, -nx]
        return data

    # --- stan stanowiska ---------------------------------------------------
    @property
    def helm_control(self):
        return self.active_station in ("navigation", "tower_helm")

    def leave_station(self):
        if self.active_station:
            self.active_station = None
            self._say("Opuszczono stanowisko.", 2.5)

    def _say(self, text, seconds=4.0):
        self.message, self.message_timer = text, seconds

    def _save_crew_scheduler(self):
        if self.game_data is None:
            return
        save_crew_task_scheduler(self.game_data, self.crew_scheduler)

    def _restore_station_movement_tasks(self):
        """Przywraca marsz i zajęte stanowiska po wczytaniu kampanii."""
        for scheduled in self.crew_scheduler.list_tasks():
            if scheduled["task_type"] != "station_movement":
                continue
            metadata = scheduled.get("metadata", {})
            if metadata.get("occupying") and scheduled["state"] == "completed":
                crew_id = metadata.get("occupant_crew_id")
                walker_index = self.crew_walker_by_id.get(crew_id)
                station_key = metadata.get("station_key")
                station = layout.STATION_BY_KEY.get(station_key)
                if walker_index is None or station is None:
                    continue
                walker = self.crew_walkers[walker_index]
                position = metadata.get("position", station.stand)
                walker["x"], walker["z"] = float(position[0]), float(position[1])
                walker["level"] = station.level
                walker["station_key"] = station_key
                continue
            if scheduled["state"] not in ("assigned", "running"):
                continue
            crew_id = metadata.get("crew_id", scheduled.get("assigned_crew_id"))
            walker_index = self.crew_walker_by_id.get(crew_id)
            position = metadata.get("position")
            if (walker_index is None or not isinstance(position, (list, tuple))
                    or len(position) != 2):
                continue
            walker = self.crew_walkers[walker_index]
            walker["x"], walker["z"] = float(position[0]), float(position[1])
            movement = metadata.get("movement", {})
            if isinstance(movement, dict):
                walker["level"] = int(movement.get(
                    "current_level", movement.get("level", 0)
                ))
                walker.pop("transition", None)
                segments = movement.get("segments", [])
                segment_index = int(movement.get("segment_index", 0))
                if 0 <= segment_index < len(segments):
                    segment = segments[segment_index]
                    if segment.get("kind") == "transition":
                        duration = max(0.01, float(segment.get("duration", 1.0)))
                        walker["transition"] = {
                            "from_level": int(segment["from_level"]),
                            "to_level": int(segment["to_level"]),
                            "progress": min(1.0, float(segment.get("elapsed", 0.0)) / duration),
                            "connector": segment.get("connector", "ladder"),
                        }
            else:
                walker["level"] = 0

    def _restore_torpedo_reload_task(self):
        active = self.crew_scheduler.list_tasks(states=("assigned", "running"))
        for scheduled in active:
            if scheduled["task_type"] != "torpedo_reload":
                continue
            metadata = scheduled.get("metadata", {})
            crew_id = scheduled.get("assigned_crew_id")
            walker_index = self.crew_walker_by_id.get(crew_id)
            if walker_index is None or not 0 <= walker_index < len(self.crew_walkers):
                self.crew_scheduler.cancel(scheduled["task_id"])
                continue
            walker = self.crew_walkers[walker_index]
            phase = metadata.get("phase", "to_storage")
            if phase in ("pickup", "carry"):
                walker["x"] = float(metadata.get("storage_x", 10.8))
            elif phase == "insert":
                walker["x"] = float(metadata.get("tube_x", 13.1))
            walker["carrying_torpedo"] = phase in ("carry", "insert")
            self.torpedo_reload_task = {
                "side": metadata.get("side", "bow"),
                "walker_index": walker_index,
                "name": walker["name"],
                "storage_x": float(metadata.get("storage_x", 10.8)),
                "tube_x": float(metadata.get("tube_x", 13.1)),
                "phase": phase,
                "timer": float(metadata.get("timer", 0.0)),
                "speed": float(metadata.get("speed", 1.35)),
                "scheduler_task_id": scheduled["task_id"],
            }
            break
        self._save_crew_scheduler()

    def queue_crew_to_station(self, station_key):
        """Umieszcza żądanie dojścia marynarza do stanowiska w schedulerze."""
        if station_key not in layout.STATION_BY_KEY:
            return None
        task_number = len(self.crew_scheduler.tasks) + 1
        task_id = f"station-move-{station_key}-{task_number}"
        while task_id in self.crew_scheduler.tasks:
            task_number += 1
            task_id = f"station-move-{station_key}-{task_number}"
        self.crew_scheduler.add_task(
            task_id, "station_movement", station_key,
            metadata={"station_key": station_key},
        )
        self._save_crew_scheduler()
        return task_id

    def _reserved_crew_walker_indices(self):
        """Indeksy marynarzy zajętych zadaniem lub stojących przy stanowisku."""
        reserved = {
            self.crew_walker_by_id[crew_id]
            for crew_id in self.crew_scheduler.reservations
            if crew_id in self.crew_walker_by_id
        }
        reserved.update(
            index for index, walker in enumerate(self.crew_walkers)
            if walker.get("station_key")
        )
        return reserved

    def _update_crew_station_tasks(self, delta_time):
        """Przydziela i prowadzi ruch NPC; scheduler rezerwuje marynarza i stanowisko."""
        occupied = {}
        for scheduled in self.crew_scheduler.tasks.values():
            metadata = scheduled.get("metadata", {})
            if scheduled.get("task_type") == "station_movement":
                key = metadata.get("station_key", scheduled.get("target"))
                if key and (scheduled.get("state") in ("assigned", "running")
                            or metadata.get("occupying")):
                    occupied[key] = metadata.get(
                        "occupant_crew_id", metadata.get("crew_id")
                    )

        for scheduled in self.crew_scheduler.list_tasks(states=("queued",)):
            if scheduled["task_type"] != "station_movement":
                continue
            metadata = scheduled.get("metadata", {})
            station_key = metadata.get("station_key", scheduled["target"])
            station = layout.STATION_BY_KEY.get(station_key)
            if station is None or station_key in occupied:
                continue
            reserved_indices = {
                self.crew_walker_by_id[crew_id]
                for crew_id in self.crew_scheduler.reservations
                if crew_id in self.crew_walker_by_id
            }
            movement = create_station_movement_task(
                self.crew_walkers, station, reserved_indices=reserved_indices
            )
            if movement is None:
                continue
            walker_index = movement["walker_index"]
            walker = self.crew_walkers[walker_index]
            crew_id = walker.get("crew_id")
            if crew_id not in self.crew_scheduler.crew:
                continue
            try:
                self.crew_scheduler.assign(scheduled["task_id"], crew_id)
                self.crew_scheduler.start(scheduled["task_id"])
            except CrewTaskError:
                continue
            for previous in self.crew_scheduler.tasks.values():
                previous_metadata = previous.get("metadata", {})
                if (previous.get("task_type") == "station_movement"
                        and previous_metadata.get("occupying")
                        and previous_metadata.get("occupant_crew_id") == crew_id):
                    previous_metadata["occupying"] = False
            current = self.crew_scheduler.tasks[scheduled["task_id"]]
            walker.pop("station_key", None)
            current["metadata"].update({
                "station_key": station_key,
                "crew_id": crew_id,
                "movement": movement,
            })
            occupied[station_key] = crew_id

        for scheduled in self.crew_scheduler.list_tasks(states=("running",)):
            if scheduled["task_type"] != "station_movement":
                continue
            metadata = self.crew_scheduler.tasks[scheduled["task_id"]]["metadata"]
            movement = metadata.get("movement")
            crew_id = metadata.get("crew_id")
            walker_index = self.crew_walker_by_id.get(crew_id)
            if (not isinstance(movement, dict) or walker_index is None
                    or not 0 <= walker_index < len(self.crew_walkers)):
                self.crew_scheduler.cancel(scheduled["task_id"])
                continue
            completed = advance_station_movement_task(
                self.crew_walkers, movement, delta_time,
                other_walkers=self.crew_walkers,
            )
            walker = self.crew_walkers[walker_index]
            metadata["position"] = [walker["x"], walker["z"]]
            if completed:
                self.crew_scheduler.complete(scheduled["task_id"])
                metadata["occupying"] = True
                metadata["occupant_crew_id"] = crew_id
                self.crew_walkers[walker_index]["station_key"] = metadata["station_key"]
                self._say(
                    f"{self.crew_walkers[walker_index]['name']} zajmuje stanowisko "
                    f"{layout.STATION_BY_KEY[metadata['station_key']].name}.",
                    4.0,
                )
        self._save_crew_scheduler()

    def start_torpedo_reload(self, side):
        """Rozpoczyna widoczną pracę marynarza; stan wyrzutni zmieni się po animacji."""
        if side not in ("bow", "stern"):
            return False, "Nieznana grupa wyrzutni."
        if self.mode != "first" or self.level != 0:
            return False, "Przeładunek wymaga pracy w przedziale torpedowym."
        expected_station = "torpedoes" if side == "bow" else "torpedoes_aft"
        if self.active_station != expected_station:
            return False, "Podejdź do właściwego stanowiska wyrzutni."
        if self.torpedo_reload_task is not None:
            return False, "Załoga już przenosi torpedę."
        launcher = "DZIÓB" if side == "bow" else "RUFA"
        allowed, message = ship_commands.can_reload_torpedo(self.game_data, launcher)
        if not allowed:
            return False, message
        reserved_indices = {
            self.crew_walker_by_id[crew_id]
            for crew_id in self.crew_scheduler.reservations
            if crew_id in self.crew_walker_by_id
        }
        task = create_torpedo_reload_task(self.crew_walkers, side, reserved_indices=reserved_indices)
        if task is None:
            return False, "Brak dostępnych marynarzy do ręcznego przeładunku."
        crew_id = self.crew_walkers[task["walker_index"]].get("crew_id")
        if crew_id not in self.crew_scheduler.crew:
            return False, "Nie można przypisać marynarza do schedulera."
        task_number = len(self.crew_scheduler.tasks) + 1
        task_id = f"torpedo-reload-{side}-{task_number}"
        while task_id in self.crew_scheduler.tasks:
            task_number += 1
            task_id = f"torpedo-reload-{side}-{task_number}"
        try:
            self.crew_scheduler.add_task(
                task_id, "torpedo_reload", side, metadata={
                    "side": side,
                    "storage_x": task["storage_x"],
                    "tube_x": task["tube_x"],
                    "phase": task["phase"],
                    "timer": task["timer"],
                    "speed": task["speed"],
                },
            )
            self.crew_scheduler.assign(task_id, crew_id)
            self.crew_scheduler.start(task_id)
        except CrewTaskError:
            self.crew_scheduler.cancel(task_id)
            return False, "Marynarz jest już przydzielony do innego zadania."
        task["scheduler_task_id"] = task_id
        self.torpedo_reload_task = task
        self._save_crew_scheduler()
        self._say(f"{task['name']} idzie do magazynu po torpedę.", 30.0)
        return True, "Rozpoczęto ręczny przeładunek. Załoga przenosi torpedę do wyrzutni."

    def set_mode(self, mode):
        # Przełączenie kamery nie resetuje pozycji ani kierunku patrzenia.
        self.mode = mode
        self.path = []
        if mode != "first":
            self.active_station = None
        self._clamp_pitch()

    def place_at(self, key, face=True):
        """Ustawia postać przy stanowisku, zawsze w wolnym miejscu."""
        if key == "torpedoes_aft" and not getattr(self.game_data, "back_torpedo_launchers", 0):
            self._say("TEN OKRĘT NIE MA WYRZUTNI RUFOWYCH.", 4.0)
            return
        station = layout.STATION_BY_KEY[key]
        self.level = station.level
        x, z = layout.nearest_free(*station.stand, station.level)
        self.position = [x, layout.eye_y(self.level), z]
        self.path = []
        self.active_station = None
        self.move_velocity = [0.0, 0.0]
        self.is_moving = False
        self.is_running = False
        if face:
            self.yaw = math.atan2(station.z - z, station.x - x)
            self.pitch = 0.0

    # --- kamera ------------------------------------------------------------
    def reset_camera(self):
        self.yaw = 0.0
        self.pitch = 0.0
        self.distance = 25.0
        self._clamp_pitch()

    def _clamp_pitch(self):
        # Przekrój dodaje 0.55 rad; suma musi zostać poniżej pionu (pi/2).
        low, high = (-1.25, 1.25) if self.mode in ("first", "deck") else (0.12, 0.95)
        self.pitch = max(low, min(high, self.pitch))

    def _rotate_camera(self, dx, dy):
        # W pierwszej osobie ruch myszy w prawo obraca wzrok w prawo;
        # w przekroju kamera krąży wokół modelu.
        if self.mode == "first":
            self.yaw = (self.yaw + dx * 0.004 + math.pi) % math.tau - math.pi
            self.pitch += dy * 0.004
        elif self.mode == "deck":
            # Na pokładzie odwrócone osie myszy odpowiadają sterowaniu kamery zewnętrznej.
            self.yaw -= dx * 0.004
            self.pitch -= dy * 0.004
        else:
            self.yaw -= dx * 0.006
            self.pitch += dy * 0.005
        self._clamp_pitch()

    def on_mouse_motion(self, x, y, dx, dy):
        transitioning = (self.ladder_transition is not None or self.hatch_exit_pending
                         or self.hatch_exit_remaining > 0.0 or self.hatch_entry_pending
                         or self.hatch_entry_remaining > 0.0)
        if not transitioning:
            self._rotate_camera(dx, dy)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        transitioning = (self.ladder_transition is not None or self.hatch_exit_pending
                         or self.hatch_exit_remaining > 0.0 or self.hatch_entry_pending
                         or self.hatch_entry_remaining > 0.0)
        if not transitioning:
            self._rotate_camera(dx, dy)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.mode == "cutaway":
            self.distance = max(15.0, min(38.0, self.distance - scroll_y * 1.5))

    # --- stanowiska --------------------------------------------------------
    def _room_name(self):
        return layout.room_name(self.position[0], self.level)

    def nearby_station(self):
        """Stanowisko obsługiwane klawiszem F: to, na które patrzy gracz."""
        station = layout.station_in_reach(self.position[0], self.position[2], self.yaw, self.level)
        if station and station.key == "torpedoes_aft" and not getattr(self.game_data, "back_torpedo_launchers", 0):
            return None
        return station

    def project_station(self, key):
        """Rzutuje urządzenie 3D na ekran; zwraca piksele dla etykiet i klikanych paneli."""
        camera = self.camera_projection
        station = layout.STATION_BY_KEY.get(key)
        if camera is None or station is None:
            return None
        cp, forward, camera_up, aspect, fov, width, height = camera
        if key == "deck_gun":
            point = (station.x, 1.05, station.z)
        elif key in ("periscope", "combat_periscope"):
            point = (station.x, 3.15 if station.level == 1 else 0.45, station.z)
        else:
            point = (station.x, 0.30, station.z)
        return project_world_point(point, cp, forward, camera_up, aspect, fov, width, height)

    def select_station(self, index):
        if 0 <= index < len(self.stations):
            self.selected_station_index = index
            self._say(f"Wybrano: {self.stations[index].name}. Naciśnij F, aby użyć.", 3.0)

    def go_to(self, key):
        """Prowadzi postać do stanowiska korytarzem, przez przejścia w grodziach."""
        if self.ladder_transition is not None:
            return
        station = layout.STATION_BY_KEY[key]
        self.active_station = None
        self.move_velocity = [0.0, 0.0]
        if station.level != self.level:
            # Najpierw drabinka; dalszą drogę gracz wybiera po zmianie poziomu.
            station = layout.STATION_BY_KEY["ladder_up" if self.level == 0 else "ladder_down"]
        self.path = layout.path_to(self.position[0], self.position[2], station)
        self._path_yaw = math.atan2(station.z - station.stand[1], station.x - station.stand[0])
        if self.path:
            self._say(f"Idziesz do: {station.name}. WASD przerywa marsz.", 3.0)
        else:
            self.yaw = self._path_yaw

    def interact(self):
        """Obsługuje urządzenie w zasięgu; działania na okręcie idą przez ship_commands."""
        if (self.ladder_transition is not None or self.hatch_exit_pending
                or self.hatch_exit_remaining > 0.0 or self.hatch_entry_pending
                or self.hatch_entry_remaining > 0.0):
            return
        if self.active_station:
            self.leave_station()
            return
        station = (self.stations[self.selected_station_index] if self.mode == "cutaway"
                   else self.nearby_station())
        if station is None:
            self._say("Brak urządzenia w zasięgu. Podejdź i spójrz na stanowisko.", 3.0)
            return
        key = station.key
        self.path = []
        if key in ("ladder_up", "ladder_down"):
            self._climb(up=key == "ladder_up")
        elif key == "chart":
            self.request = "map"
        elif key == "weapons":
            self.inventory_open = True
        elif key == "deck_hatch":
            if self.game_data.depth > 1.0:
                self._say("WŁAZ ZABLOKOWANY: okręt jest pod wodą.", 4.0)
            else:
                self.hatch_target = math.pi / 2
                self.hatch_entry_start_y = self.position[1]
                self.hatch_entry_pending = True
                self._say("Otwierasz okrągły właz i przygotowujesz zejście do kiosku.", 4.0)
        elif key == "deck_gun":
            self.active_station = key
            self._say("DZIAŁO POKŁADOWE — SPACJA: strzał, F: odejdź.", 4.0)
        elif key == "hatch":
            if self.game_data.depth > 1.0:
                self._say("WŁAZ ZABLOKOWANY: okręt musi być wynurzony na powierzchnię.", 5.0)
            else:
                self.hatch_exit_pending = True
                self.hatch_target = math.pi / 2
                self.hatch_exit_start_y = self.position[1]
                self.hatch_exit_start_yaw = self.yaw
                self.is_moving = False
                self.is_running = False
                if self.game_data.speed_level > 0:
                    self._say("Otwierasz właz — wyjście na pokład podczas ruchu. Trzymaj się drabinki.", 5.0)
                else:
                    self._say("Otwierasz okrągły właz i zaczynasz wspinaczkę.", 4.0)
        elif key == "mines":
            self._say(ship_commands.execute(self.game_data, "mine_lay")[1], 5.0)
        elif key in ("periscope", "combat_periscope"):
            self._say(ship_commands.execute(self.game_data, "periscope_toggle")[1], 5.0)
        elif self.mode == "cutaway":
            command = {"engines": "engine_toggle", "radio": "radio_toggle", "torpedoes": "tubes_arm"}.get(key)
            if command:
                self._say(ship_commands.execute(self.game_data, command)[1])
            else:
                self._say("To stanowisko obsłużysz tylko w widoku pierwszoosobowym.")
        else:
            self.active_station = key
            self._say(f"{station.name}: przejęto stanowisko.", 2.5)

    def _begin_ladder_transition(self, mode, level, destination, duration=1.35,
                                 request=None, close_hatch=False, kind="ladder",
                                 handoff_position=None):
        """Płynne przejście w bieżącym modelu z osobnym punktem po zmianie poziomu."""
        start = tuple(float(value) for value in self.position)
        end = tuple(float(value) for value in destination)
        handoff = tuple(float(value) for value in handoff_position) if handoff_position else None
        self.path = []
        self.active_station = None
        self.move_velocity = [0.0, 0.0]
        self.is_moving = True
        self.is_running = False
        self.ladder_transition = {
            "mode": mode,
            "level": int(level),
            "start": start,
            "end": end,
            "handoff_position": handoff,
            "start_yaw": float(self.yaw),
            "start_pitch": float(self.pitch),
            "duration": max(0.35, float(duration)),
            "elapsed": 0.0,
            "request": request,
            "close_hatch": bool(close_hatch),
            "kind": kind,
            "progress": 0.0,
        }

    def _climb(self, up):
        if up:
            station = layout.STATION_BY_KEY["ladder_down"]
            destination = (station.stand[0], layout.eye_y(1), station.stand[1])
            self._begin_ladder_transition("first", 1, destination, duration=1.40, kind="climb_up")
            self._say("Wchodzisz po drabince do kiosku.", 3.0)
        else:
            # Po zejściu ustawiamy postać na osi wolnego korytarza.
            # Punkt przy drabince leży zbyt blisko kolumny peryskopu.
            destination = (layout.SPAWN[0], layout.eye_y(0), layout.SPAWN[1])
            self._begin_ladder_transition("first", 0, destination, duration=1.40, kind="climb_down")
            self._say("Schodzisz po drabince do centrali.", 3.0)

    # --- ruch --------------------------------------------------------------
    def update(self, delta_time, pressed_keys):
        if self.message_timer > 0:
            self.message_timer = max(0.0, self.message_timer - delta_time)
        self.deck_gun_recoil = max(0.0, self.deck_gun_recoil - delta_time * 2.8)
        self._update_crew_station_tasks(delta_time)
        reserved_crew = self._reserved_crew_walker_indices()
        advance_crew_walkers(
            self.crew_walkers, delta_time, -13.2, 13.2,
            blocked_x=self.position[0] if self.level == 0 else None,
            reserved_indices=reserved_crew,
        )
        if self.torpedo_reload_task is not None:
            task = self.torpedo_reload_task
            previous_phase = task["phase"]
            completed = advance_torpedo_reload_task(self.crew_walkers, task, delta_time)
            if task["phase"] != previous_phase:
                phase_messages = {
                    "pickup": f"{task['name']} pobiera torpedę z magazynu.",
                    "carry": f"{task['name']} przenosi torpedę do wyrzutni.",
                    "insert": f"{task['name']} umieszcza torpedę w wyrzutni.",
                }
                if task["phase"] in phase_messages:
                    self._say(phase_messages[task["phase"]], 30.0)
            scheduled_id = task.get("scheduler_task_id")
            if scheduled_id in self.crew_scheduler.tasks:
                scheduled = self.crew_scheduler.tasks[scheduled_id]
                scheduled["metadata"].update({
                    "side": task["side"], "storage_x": task["storage_x"],
                    "tube_x": task["tube_x"], "phase": task["phase"],
                    "timer": task["timer"], "speed": task["speed"],
                })
            if completed:
                side = task["side"]
                if scheduled_id:
                    self.crew_scheduler.complete(scheduled_id)
                self.torpedo_reload_task = None
                self._save_crew_scheduler()
                self.request = f"torpedo_reload_complete:{side}"
            elif scheduled_id:
                self._save_crew_scheduler()
        if self.mode == "deck":
            speed_factor = min(1.0, float(getattr(self.game_data, "speed_level", 0)) / 4.0)
            self.deck_roll_phase += delta_time * (1.3 + speed_factor * 2.0)

        # Pokrywa obraca się przed ruchem postaci.
        if self.hatch_angle < self.hatch_target:
            self.hatch_angle = min(self.hatch_target, self.hatch_angle + delta_time * 2.8)
        elif self.hatch_angle > self.hatch_target:
            self.hatch_angle = max(self.hatch_target, self.hatch_angle - delta_time * 2.2)
        if self.hatch_exit_pending and self.hatch_angle >= math.pi / 2 - 0.01:
            self.hatch_exit_pending = False
            self.hatch_exit_remaining = self.hatch_exit_duration
            # Wyjście kończy się przy włazie na pokładzie; bez skoku pozycji.
            # Kamera wspina się ponad właz w układzie wnętrza; po wyjściu
            # zmieniamy układ współrzędnych na model pokładu.
            self._begin_ladder_transition(
                "deck", 2, (0.60, 4.88, -0.62),
                duration=self.hatch_exit_duration, request="deck", kind="hatch_exit",
                handoff_position=(0.60, 2.65, -1.20),
            )
        if self.hatch_entry_pending and self.hatch_angle >= math.pi / 2 - 0.01:
            self.hatch_entry_pending = False
            self.hatch_entry_remaining = 1.55
            # Punkt docelowy jest wolnym miejscem po wewnętrznej stronie włazu.
            hatch = layout.STATION_BY_KEY["hatch"]
            # Na pokładzie kamera schodzi pod poziom pokładu; po przejściu
            # włazu trafia do osobnego układu współrzędnych kiosku.
            self._begin_ladder_transition(
                "first", 1, (0.60, 0.05, -1.20),
                duration=1.55, request="enter_submarine", close_hatch=True, kind="hatch_entry",
                handoff_position=(hatch.stand[0], layout.eye_y(1), hatch.stand[1]),
            )

        if self.ladder_transition is not None:
            transition = self.ladder_transition
            transition["elapsed"] = min(
                transition["duration"], transition["elapsed"] + max(0.0, delta_time)
            )
            progress = transition["elapsed"] / transition["duration"]
            eased = progress * progress * (3.0 - 2.0 * progress)
            step_phase = progress * math.tau * 4.0
            step_bob = abs(math.sin(step_phase)) * 0.035 * math.sin(math.pi * progress)
            lateral = math.sin(step_phase * 0.5) * 0.035 * math.sin(math.pi * progress)
            start, end = transition["start"], transition["end"]
            self.position = [
                start[0] + (end[0] - start[0]) * eased + lateral,
                start[1] + (end[1] - start[1]) * eased + step_bob,
                start[2] + (end[2] - start[2]) * eased,
            ]
            self.yaw = transition["start_yaw"] + math.sin(step_phase) * 0.018 * math.sin(math.pi * progress)
            self.pitch = transition["start_pitch"] + math.sin(step_phase + math.pi / 2) * 0.055 * math.sin(math.pi * progress)
            transition["progress"] = progress
            remaining = max(0.0, transition["duration"] - transition["elapsed"])
            if transition["kind"] == "hatch_exit":
                self.hatch_exit_remaining = remaining
            elif transition["kind"] == "hatch_entry":
                self.hatch_entry_remaining = remaining
            if progress >= 1.0:
                self.mode = transition["mode"]
                self.level = transition["level"]
                handoff = transition.get("handoff_position")
                self.position = list(handoff if handoff is not None else end)
                self.yaw = transition["start_yaw"]
                self.pitch = 0.0
                if transition["kind"] == "hatch_exit":
                    self.deck_entry_remaining = 0.45
                self.hatch_exit_remaining = 0.0
                self.hatch_entry_remaining = 0.0
                self.ladder_transition = None
                self.is_moving = False
                if transition["close_hatch"]:
                    self.hatch_target = 0.0
                if transition["request"]:
                    self.request = transition["request"]
            return

        if self.deck_entry_remaining > 0.0:
            self.deck_entry_remaining = max(0.0, self.deck_entry_remaining - delta_time)
            progress = 1.0 - self.deck_entry_remaining / 0.45
            eased = progress * progress * (3.0 - 2.0 * progress)
            self.position[1] = 2.65 - 0.70 * eased

        if self.mode == "deck" and math.dist((self.position[0], self.position[2]), (0.60, -1.38)) > 1.15:
            self.hatch_target = 0.0
        elif self.mode == "first" and self.level == 1 and math.dist(
                (self.position[0], self.position[2]), (0.60, -0.62)) > 1.15:
            self.hatch_target = 0.0

        if self.mode not in ("first", "deck") or self.active_station or self.inventory_open:
            self.move_velocity = [0.0, 0.0]
            self.is_moving = False
            self.is_running = False
            return

        forward = (math.cos(self.yaw), math.sin(self.yaw))
        ahead = sum(key in pressed_keys for key in (arcade.key.W, arcade.key.UP)) - sum(
            key in pressed_keys for key in (arcade.key.S, arcade.key.DOWN))
        aside = sum(key in pressed_keys for key in (arcade.key.D, arcade.key.RIGHT)) - sum(
            key in pressed_keys for key in (arcade.key.A, arcade.key.LEFT))
        dx = forward[0] * ahead - forward[1] * aside
        dz = forward[1] * ahead + forward[0] * aside
        input_length = math.hypot(dx, dz)
        following_path = input_length <= 1e-6 and bool(self.path)
        wants_run = arcade.key.LSHIFT in pressed_keys or arcade.key.RSHIFT in pressed_keys
        movement_speed = layout.RUN_SPEED if wants_run else layout.WALK_SPEED

        # Ruch ma przyspieszenie i bezwładność. Puszczenie klawisza nie zatrzymuje
        # postaci w jednej klatce, a zmiana kierunku nie powoduje natychmiastowego skoku.
        old_x, old_z = self.position[0], self.position[2]
        if input_length > 1e-6:
            self.path = []
            target_velocity = (dx / input_length * movement_speed,
                               dz / input_length * movement_speed)
            self.move_velocity = list(layout.approach_velocity(
                self.move_velocity, target_velocity, 80.0, delta_time
            ))
            self._move(self.move_velocity[0] * delta_time,
                       self.move_velocity[1] * delta_time)
        elif following_path:
            self.move_velocity = [0.0, 0.0]
            self._follow_path(movement_speed * delta_time)
        else:
            self.move_velocity = list(layout.approach_velocity(
                self.move_velocity, (0.0, 0.0), 55.0, delta_time
            ))
            self._move(self.move_velocity[0] * delta_time,
                       self.move_velocity[1] * delta_time)

        travelled = math.hypot(self.position[0] - old_x, self.position[2] - old_z)
        actual_speed = travelled / max(delta_time, 1e-6)
        self.is_moving = travelled > 0.001
        self.is_running = self.is_moving and actual_speed > (layout.WALK_SPEED + layout.RUN_SPEED) * 0.5
        if self.is_moving:
            # Jeden cykl kroku odpowiada około 1,65 m marszu. Animacja zależy
            # od realnego przesunięcia, więc nie chodzi się w miejscu przy ścianie.
            self.walk_phase = (self.walk_phase + travelled * math.tau / 2.50) % math.tau
        if following_path:
            # Automatyczne dojście kończy się dokładnie w punkcie stanowiska.
            self.move_velocity = [0.0, 0.0]
        elif travelled <= 1e-5 and input_length > 1e-6:
            # Nie kumuluj prędkości w ścianie; można od razu skręcić wzdłuż przeszkody.
            self.move_velocity = [0.0, 0.0]
        elif delta_time > 1e-6:
            self.move_velocity = [
                (self.position[0] - old_x) / delta_time,
                (self.position[2] - old_z) / delta_time,
            ]

    def _move(self, dx, dz):
        # Ten sam resolver kolizji działa w kadłubie, kiosku i na pokładzie.
        x, z = layout.move(self.position[0], self.position[2], dx, dz, self.level)
        self.position[0], self.position[2] = x, z

    def _follow_path(self, budget):
        while self.path and budget > 1e-6:
            dx, dz = self.path[0][0] - self.position[0], self.path[0][1] - self.position[2]
            distance = math.hypot(dx, dz)
            if distance < 0.02:
                self.path.pop(0)
                continue
            step = min(budget, distance)
            before = tuple(self.position)
            self._move(dx / distance * step, dz / distance * step)
            if math.dist(before, self.position) < step * 0.2:
                self.path = []
                self._say("Droga zablokowana — podejdź samodzielnie.", 3.0)
                return
            budget -= step
        if not self.path:
            self.yaw, self.pitch = self._path_yaw, 0.0
            station = self.nearby_station()
            if station:
                self._say(f"{station.name}: F — obsługa.", 3.0)

    def _render_hatch_cover(self, center, cache_key):
        step = max(0, min(6, round(self.hatch_angle / (math.pi / 2) * 6)))
        key = (cache_key, step)
        geometry = self.hatch_geometry_cache.get(key)
        if geometry is None:
            angle = step / 6 * (math.pi / 2)
            geometry = self._geometry(_hatch_cover_vertices(center, angle))
            self.hatch_geometry_cache[key] = geometry
        geometry.render(self.program)

    def _render_deck_gun(self):
        """Ruchoma lufa działa: obrót w poziomie i podniesienie są widoczne w 3D."""
        bearing = float(getattr(self.game_data, "gun_bearing_degrees", 0.0))
        elevation = float(getattr(self.game_data, "gun_elevation_degrees", 15.0))
        state = (round(bearing, 2), round(elevation, 2), round(self.deck_gun_recoil, 2))
        if self.deck_gun_geometry is None or state != self.deck_gun_state:
            mesh = Mesh()
            base_x, base_y, base_z = 8.70, 0.88, 0.0
            yaw = math.radians(bearing)
            pitch = math.radians(elevation)
            length = 1.75
            end = (
                base_x + math.cos(pitch) * math.cos(yaw) * length,
                base_y + math.sin(pitch) * length,
                base_z + math.cos(pitch) * math.sin(yaw) * length,
            )
            mesh.box(8.48, 8.92, 0.72, 0.98, -0.22, 0.22, DARK_STEEL, 0.04)
            mesh.cylinder((base_x, base_y, base_z), end, 0.14, STEEL, segments=20)
            muzzle = (
                end[0] + math.cos(pitch) * math.cos(yaw) * 0.08,
                end[1] + math.sin(pitch) * 0.08,
                end[2] + math.cos(pitch) * math.sin(yaw) * 0.08,
            )
            mesh.cylinder(end, muzzle, 0.16, DARK_STEEL, segments=20)
            if self.deck_gun_recoil > 0.02:
                flash_strength = min(1.0, self.deck_gun_recoil / 0.18)
                flash_length = 0.22 + 0.20 * flash_strength
                flash_end = (
                    muzzle[0] + math.cos(pitch) * math.cos(yaw) * flash_length,
                    muzzle[1] + math.sin(pitch) * flash_length,
                    muzzle[2] + math.cos(pitch) * math.sin(yaw) * flash_length,
                )
                mesh.cylinder(muzzle, flash_end, 0.07 + 0.05 * flash_strength,
                              (0.95, 0.66, 0.22), segments=16)
                mesh.cylinder(muzzle, flash_end, 0.035 + 0.025 * flash_strength,
                              (1.0, 0.91, 0.62), segments=12)
            self.deck_gun_geometry = self._geometry(mesh.data)
            self.deck_gun_state = state
        self.deck_gun_geometry.render(self.program)

    def draw(self):
        # Proporcje liczymy z rozmiaru framebuffer'a, także na ekranach HiDPI.
        width, height = self.ctx.screen.size
        if not width or not height:
            width, height = self.window.get_size()
        aspect = max(0.1, width / max(1, height))
        if self.mode in ("first", "deck"):
            bob = 0.0
            sway = 0.0
            if self.is_moving and self.ladder_transition is None:
                amplitude = 0.075 if self.is_running else 0.042
                bob = math.sin(self.walk_phase * 2.0) * amplitude
                sway = math.sin(self.walk_phase * 0.5) * (0.025 if self.is_running else 0.012)
            if self.mode == "deck":
                speed_factor = min(1.0, float(getattr(self.game_data, "speed_level", 0)) / 4.0)
                bob += math.sin(self.deck_roll_phase * 1.7) * (0.018 + speed_factor * 0.055)
                sway += math.sin(self.deck_roll_phase * 0.8) * speed_factor * 0.035
                deck_roll = math.sin(self.deck_roll_phase) * (0.012 + speed_factor * 0.035)
            else:
                deck_roll = 0.0
            cp = (self.position[0] + sway, self.position[1] + bob, self.position[2])
            if self.mode == "deck" and self.deck_gun_recoil > 0.0:
                kick = self.deck_gun_recoil * 0.28
                cp = (cp[0] - math.cos(self.yaw) * kick, cp[1] + kick * 0.22,
                      cp[2] - math.sin(self.yaw) * kick)
            direction = (
                math.cos(self.yaw) * math.cos(self.pitch),
                math.sin(self.pitch),
                math.sin(self.yaw) * math.cos(self.pitch),
            )
            fov, far = (82.0 if self.is_running else 74.0), 55.0 if self.mode == "deck" else 40.0
        else:
            target = (0.0, 0.0, 0.0)
            horizontal = math.cos(self.pitch + 0.55) * self.distance
            cp = (
                target[0] + math.sin(self.yaw + 0.35) * horizontal,
                target[1] + math.sin(self.pitch + 0.55) * self.distance,
                target[2] + math.cos(self.yaw + 0.35) * horizontal,
            )
            direction = tuple(target[i] - cp[i] for i in range(3))
            length = math.sqrt(sum(v * v for v in direction))
            direction = tuple(v / length for v in direction)
            fov, far = 58.0, 70.0
        camera_up = (0.0, 1.0, 0.0)
        if self.mode == "deck" and abs(deck_roll) > 1e-6:
            right = (-direction[2], 0.0, direction[0])
            right_len = math.sqrt(sum(value * value for value in right)) or 1.0
            right = tuple(value / right_len for value in right)
            base_up = (
                right[1] * direction[2] - right[2] * direction[1],
                right[2] * direction[0] - right[0] * direction[2],
                right[0] * direction[1] - right[1] * direction[0],
            )
            up_len = math.sqrt(sum(value * value for value in base_up)) or 1.0
            base_up = tuple(value / up_len for value in base_up)
            camera_up = tuple(base_up[i] * math.cos(deck_roll) + right[i] * math.sin(deck_roll)
                              for i in range(3))
        camera = arcade.camera.CameraData(
            position=cp, forward=direction, up=camera_up
        )
        projection = arcade.camera.PerspectiveProjectionData(
            aspect=aspect, fov=fov, near=0.05, far=far
        )
        projector = arcade.camera.PerspectiveProjector(
            window=self.window, view=camera, projection=projection
        )
        self.camera_projection = (cp, direction, camera_up, aspect, fov, width, height)
        scene = self._scene()
        self.program["eye"] = tuple(cp)
        # Jaśniejsze, chłodniejsze światło poprawia czytelność ciasnych przedziałów.
        self.program["ambient"] = 0.92 if self.mode == "deck" else (0.70 if self.mode == "first" else 0.80)
        self.ctx.screen.use()
        self.ctx.viewport = (0, 0, *self.ctx.screen.size)
        clear_color = (0.30, 0.47, 0.54, 1.0) if self.mode == "deck" else (0.018, 0.055, 0.075, 1.0)
        self.ctx.screen.clear(color_normalized=clear_color, depth=1.0)
        self.ctx.enable(self.ctx.DEPTH_TEST)
        try:
            with projector.activate():
                self.program["offset"] = 0.0, 0.0, 0.0
                scene.render(self.program)
                if self.mode == "deck":
                    self._render_hatch_cover((0.60, 0.49, -1.38), "deck")
                    self._render_deck_gun()
                elif self.mode == "first" and self.level == 1:
                    self._render_hatch_cover((0.60, 4.14, -0.62), "tower")
                if self.crew_geometries and self.level in (0, 1, 2):
                    for walker in self.crew_walkers:
                        transition = walker.get("transition")
                        if transition:
                            from_level = int(transition["from_level"])
                            to_level = int(transition["to_level"])
                            if self.level not in (from_level, to_level):
                                continue
                            progress = max(0.0, min(1.0, float(transition["progress"])))
                            floor_by_level = {
                                0: layout.FLOOR_Y,
                                1: layout.TOWER_FLOOR_Y,
                                2: 0.31,
                            }
                            crew_floor = (
                                floor_by_level[from_level]
                                + (floor_by_level[to_level] - floor_by_level[from_level]) * progress
                            )
                        else:
                            if int(walker.get("level", 0)) != self.level:
                                continue
                            crew_floor = {
                                0: layout.FLOOR_Y,
                                1: layout.TOWER_FLOOR_Y,
                                2: 0.31,
                            }[self.level]
                        # Marynarz mijany w korytarzu nie może zasłonić całego obrazu.
                        if self.mode == "first" and math.hypot(
                                walker["x"] - self.position[0], walker["z"] - self.position[2]) < 0.55:
                            continue
                        phase = int((walker["walk_phase"] / (math.pi / 2)) % 4)
                        facing = 1 if walker["direction"] >= 0 else -1
                        bob = abs(math.sin(walker["walk_phase"])) * 0.035
                        self.program["offset"] = walker["x"], crew_floor + bob, walker["z"]
                        self.crew_geometries[(facing, phase)].render(self.program)
                        if walker.get("carrying_torpedo") and self.torpedo_geometry is not None:
                            self.program["offset"] = walker["x"], crew_floor + 0.94 + bob, walker["z"]
                            self.torpedo_geometry.render(self.program)
        finally:
            self.ctx.disable(self.ctx.DEPTH_TEST)
