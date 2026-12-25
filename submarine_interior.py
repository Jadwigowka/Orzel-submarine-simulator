"""Wczesny renderer 3D wnętrza polskiego okrętu podwodnego.

Wersja prototypowa: wspólna geometria przedziałów dla widoku pierwszoosobowego
i przekrojowego. Geometria jest proceduralna i nie wymaga dodatkowych assetów.
"""
from array import array
import math

import arcade
from arcade import gl

from ship_models import Mesh
from crew_movement import advance_crew_walkers
from ship_inventory import ensure_inventory, inventory_items


VERTEX_SHADER = """#version 330
uniform WindowBlock {
    mat4 projection;
    mat4 view;
} window;
in vec3 in_position;
in vec3 in_color;
in vec3 in_normal;
out vec3 vertex_color;
out vec3 normal;
out vec3 world;
void main() {
    world = in_position;
    normal = in_normal;
    gl_Position = window.projection * window.view * vec4(in_position, 1.0);
    vertex_color = in_color;
}
"""

FRAGMENT_SHADER = """#version 330
in vec3 vertex_color;
in vec3 normal;
in vec3 world;
out vec4 fragColor;
uniform vec3 eye;
uniform float ambient;
const float LAMPS[5] = float[5](-8.0, -4.3, -0.2, 3.8, 8.0);
void main() {
    vec3 n = normalize(normal);
    if (dot(n, eye - world) < 0.0) n = -n;
    vec3 light = vec3(ambient) * (0.8 + 0.2 * n.y);
    for (int i = 0; i < 5; i++) {
        vec3 to_lamp = vec3(LAMPS[i], 1.45, 0.0) - world;
        float d = length(to_lamp);
        float diffuse = max(dot(n, to_lamp / d), 0.0);
        light += vec3(1.0, 0.86, 0.62) * diffuse * 1.5 / (1.0 + 0.55 * d * d);
    }
    // Same klosze lamp świecą.
    if (world.y > 1.54 && world.y < 1.69 && abs(world.z) < 0.36) light = vec3(1.7);
    fragColor = vec4(vertex_color * light, 1.0);
}
"""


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


def _build_interior(cutaway=False, front_launchers=4, back_launchers=0):
    v = []
    round_parts = Mesh()
    # Główna przestrzeń kadłuba: podłoga i ściana zewnętrzna.
    _box(v, -10, -1.7, -2.0, 10, -1.48, 2.0, (0.25, 0.27, 0.25))
    if not cutaway:
        _box(v, -10, -1.48, 1.78, 10, 2.0, 2.0, (0.31, 0.34, 0.32))
        # Daleka burta i sufit zamykają scenę w widoku pierwszoosobowym.
        _box(v, -10, -1.48, -2.0, 10, 2.0, -1.82, (0.30, 0.33, 0.31))
        _box(v, -10, 1.82, -2.0, 10, 2.0, 2.0, (0.34, 0.35, 0.31))
    # Grodzie dzielące okręt na przedziały.
    for x in (-6.2, -2.4, 2.0, 6.0):
        # Trzy fragmenty grodzi pozostawiają rzeczywisty otwór przejściowy.
        _box(v, x - 0.12, -1.48, -1.82, x + 0.12, 1.82, -0.55, (0.38, 0.40, 0.36))
        _box(v, x - 0.12, -1.48, 0.55, x + 0.12, 1.82, 1.78, (0.38, 0.40, 0.36))
        _box(v, x - 0.12, 0.35, -0.55, x + 0.12, 1.82, 0.55, (0.38, 0.40, 0.36))
    # Wzmocnione ramy przejść przez grodzie, z progami i oznaczeniami.
    for x in (-6.2, -2.4, 2.0, 6.0):
        _box(v, x - 0.17, -1.48, -0.68, x + 0.17, 0.42, -0.55, (0.50, 0.49, 0.42))
        _box(v, x - 0.17, -1.48, 0.55, x + 0.17, 0.42, 0.68, (0.50, 0.49, 0.42))
        _box(v, x - 0.17, 0.28, -0.68, x + 0.17, 0.42, 0.68, (0.50, 0.49, 0.42))
        _box(v, x - 0.20, -1.48, -0.55, x + 0.20, -1.38, 0.55, (0.58, 0.48, 0.29))
        # Uchwyty i blokady grodziowe po obu stronach przejścia.
        round_parts.cylinder((x - 0.19, -0.32, -0.48), (x + 0.19, -0.32, -0.48),
                             0.055, (0.68, 0.58, 0.34), segments=12)
        round_parts.cylinder((x - 0.19, -0.32, 0.48), (x + 0.19, -0.32, 0.48),
                             0.055, (0.68, 0.58, 0.34), segments=12)
    # Antypoślizgowe pasy na podłodze i niskie poręcze przy przejściach.
    for x in (-8.8, -7.8, -5.0, -3.8, -1.2, 0.0, 2.8, 4.0, 5.2, 7.4, 8.6):
        _box(v, x, -1.465, -0.48, x + 0.10, -1.445, 0.48, (0.38, 0.40, 0.37))
    for z in (-1.62, 1.62):
        round_parts.cylinder((-9.4, -0.78, z), (9.4, -0.78, z),
                             0.045, (0.48, 0.50, 0.45), segments=10)
        round_parts.cylinder((-9.4, -0.68, z), (9.4, -0.68, z),
                             0.035, (0.60, 0.42, 0.25), segments=10)
    # Czerwony przewód awaryjny i zawory odcinające wzdłuż kadłuba.
    round_parts.cylinder((-9.5, 1.20, -1.48), (9.5, 1.20, -1.48),
                         0.055, (0.62, 0.16, 0.12), segments=10)
    for x in (-7.8, -3.8, 0.4, 4.4, 8.2):
        round_parts.cylinder((x, -0.95, -1.43), (x, -0.35, -1.43),
                             0.035, (0.70, 0.58, 0.30), segments=10)
        round_parts.cylinder((x - 0.22, -0.35, -1.43), (x + 0.22, -0.35, -1.43),
                             0.025, (0.70, 0.58, 0.30), segments=10)
        round_parts.cylinder((x, -0.35, -1.65), (x, -0.35, -1.21),
                             0.025, (0.70, 0.58, 0.30), segments=10)
    # Wyrzutnie dziobowe zależą od wybranego typu okrętu.
    tube_positions = (-1.25, -0.42, 0.42, 1.25)
    for z in tube_positions[:max(0, min(4, front_launchers))]:
        _launcher(round_parts, 9.0, 9.95, z)
    # Rufowe wyrzutnie są obecne tylko na jednostkach, które je posiadały.
    for z in tube_positions[:max(0, min(4, back_launchers))]:
        _launcher(round_parts, -9.0, -9.95, z)
    # Zapasowe torpedy na stelażach przy burtach.
    for z in (-1.45, 1.45):
        for y in (-1.15, -0.72):
            round_parts.cylinder((6.5, y, z), (8.3, y, z), 0.17, (0.40, 0.44, 0.42), segments=16)
            round_parts.cylinder((8.3, y, z), (8.62, y, z), 0.17, (0.62, 0.20, 0.14), 0.05, 16)
        for x in (6.8, 7.9):
            _box(v, x, -1.48, z - 0.24, x + 0.08, -0.5, z + 0.24, (0.24, 0.25, 0.24))
    # Stanowiska i aparatura w centrali.
    _box(v, -1.8, -1.45, -1.5, -0.6, -0.65, -0.9, (0.22, 0.29, 0.30))
    _box(v, -1.4, -0.65, -1.48, -1.0, -0.35, -1.0, (0.55, 0.48, 0.30))
    _box(v, -0.2, -1.45, -1.55, 0.9, -0.75, -0.95, (0.26, 0.31, 0.31))
    # Kolumna peryskopu, obudowa przekładni i pulpit sterowy.
    round_parts.cylinder((-0.40, -1.45, 0.57), (-0.40, 1.80, 0.57), 0.13, (0.60, 0.62, 0.58), segments=18)
    round_parts.cylinder((-0.40, -0.05, 0.57), (-0.40, 0.30, 0.57), 0.19, (0.20, 0.22, 0.22), segments=18)
    round_parts.cylinder((-0.40, 0.02, 0.20), (-0.40, 0.02, 0.94), 0.025, (0.12, 0.12, 0.12), segments=8)
    # Zegary na pulpitach i koło sterowe.
    for x in (-1.6, -1.3, -1.0, 0.0, 0.3, 0.6):
        round_parts.cylinder((x, 0.05, -1.82), (x, 0.05, -1.76), 0.12, (0.70, 0.58, 0.30), segments=16)
        round_parts.cylinder((x, 0.05, -1.76), (x, 0.05, -1.75), 0.10, (0.90, 0.89, 0.80), segments=16)
    round_parts.cylinder((0.75, -0.25, 1.70), (0.75, -0.25, 1.65), 0.24, (0.55, 0.40, 0.18), segments=20)
    round_parts.cylinder((0.75, -0.25, 1.78), (0.75, -0.25, 1.60), 0.05, (0.75, 0.62, 0.30), segments=10)
    _box(v, -0.85, 1.25, 0.30, -0.05, 1.48, 0.84, (0.62, 0.61, 0.52))
    _box(v, 0.25, -1.45, 0.75, 1.25, -0.85, 1.45, (0.24, 0.29, 0.30))
    _box(v, 0.48, -0.85, 0.86, 1.02, -0.58, 1.34, (0.62, 0.53, 0.36))
    # Dwie piętrowe koje załogi: stelaże, materace, poduszki i drabinki.
    for x in (-5.55, -4.15):
        for level, base_y in enumerate((-0.88, 0.02)):
            top_y = base_y + 0.16
            _box(v, x, base_y - 0.10, -1.66, x + 1.08, base_y, -0.68, (0.25, 0.29, 0.29))
            _box(v, x + 0.06, base_y, -1.58, x + 1.02, top_y, -0.78, (0.42, 0.38, 0.31))
            _box(v, x + 0.12, top_y, -1.54, x + 0.92, top_y + 0.07, -0.82, (0.67, 0.64, 0.55))
            _box(v, x + 0.14, top_y + 0.07, -1.48, x + 0.40, top_y + 0.13, -1.02, (0.78, 0.76, 0.68))
            # Ogranicznik zabezpieczający przed wypadnięciem z górnej koi.
            _box(v, x + 0.05, top_y + 0.08, -0.84, x + 1.03, top_y + 0.15, -0.76, (0.55, 0.57, 0.54))
        # Pionowe podpory i szczeble drabinki.
        for post_x in (x + 0.04, x + 1.02):
            _box(v, post_x, -1.02, -0.82, post_x + 0.06, 0.30, -0.76, (0.48, 0.49, 0.45))
        for rung_y in (-0.72, -0.35, 0.02, 0.30):
            _box(v, x + 0.88, rung_y, -0.86, x + 1.18, rung_y + 0.045, -0.72, (0.54, 0.55, 0.50))
    # Szafki osobiste pod kojami.
    for x in (-5.45, -4.05):
        _box(v, x, -1.42, -0.60, x + 0.92, -0.92, 0.05, (0.28, 0.31, 0.30))
        _box(v, x + 0.08, -1.18, 0.05, x + 0.84, -1.12, 0.10, (0.60, 0.52, 0.36))
    # Maszyny w maszynowni.
    for x in (3.0, 4.2, 5.0):
        _box(v, x, -1.45, -1.35, x + 0.65, 0.25, -0.55, (0.32, 0.36, 0.34))
        for i in range(3):
            round_parts.cylinder((x + 0.12 + i * 0.2, 0.25, -0.95), (x + 0.12 + i * 0.2, 0.45, -0.95),
                                 0.08, (0.68, 0.54, 0.28), segments=10)
        round_parts.cylinder((x + 0.32, -0.55, -0.55), (x + 0.32, -0.55, -0.47), 0.20, (0.62, 0.20, 0.14), segments=14)
    # Radiostacja i regały z wyposażeniem.
    _box(v, -3.35, -1.45, 0.65, -2.55, -0.55, 1.45, (0.20, 0.28, 0.31))
    _box(v, -3.28, -0.55, 0.72, -2.62, -0.28, 1.38, (0.52, 0.48, 0.34))
    for z in (-1.35, 1.15):
        _box(v, -5.8, -1.45, z - 0.18, -5.35, 0.15, z + 0.18, (0.34, 0.32, 0.27))
    # Rurociągi biegnące pod stropem przedziałów.
    for z in (-1.35, 1.35):
        for shift, radius, color in ((0.0, 0.07, (0.52, 0.52, 0.46)), (0.18, 0.045, (0.66, 0.40, 0.24)),
                                     (0.30, 0.035, (0.30, 0.42, 0.48))):
            side = z + (shift if z > 0 else -shift)
            round_parts.cylinder((-9.7, 1.42, side), (9.7, 1.42, side), radius, color, segments=10)
    # Właz kiosku i stalowa drabinka prowadząca na pokład.
    # Drabinka jest odsunięta od głównego przejścia, z uchwytami po obu stronach.
    for z in (-0.30, 0.30):
        round_parts.cylinder((1.45, -1.32, z), (1.45, 1.78, z),
                             0.045, (0.58, 0.58, 0.52), segments=10)
    for rung_y in (-1.12, -0.62, -0.12, 0.38, 0.88, 1.38, 1.68):
        round_parts.cylinder((1.45, rung_y, -0.30), (1.45, rung_y, 0.30),
                             0.035, (0.72, 0.68, 0.55), segments=10)
    _box(v, 1.12, 1.72, -0.46, 1.78, 1.84, 0.46, (0.36, 0.39, 0.36))
    _box(v, 1.22, 1.84, -0.34, 1.68, 1.91, 0.34, (0.18, 0.22, 0.22))
    # Szafa broni i zamykane schowki wyposażenia osobistego.
    _box(v, -7.55, -1.45, 0.92, -6.55, 0.72, 1.48, (0.25, 0.29, 0.28))
    for shelf_y in (-1.08, -0.35, 0.38):
        _box(v, -7.48, shelf_y, 0.94, -6.62, shelf_y + 0.07, 1.46, (0.53, 0.48, 0.36))
    for locker_x in (-7.35, -6.92, -6.62):
        _box(v, locker_x, -1.32, 1.49, locker_x + 0.035, 0.52, 1.54, (0.62, 0.57, 0.43))
    # Zestaw manometrów i tablica rozdzielcza w centrali.
    for gauge_x, gauge_y, gauge_z in ((-1.65, 0.42, -1.78), (-1.12, 0.42, -1.78),
                                      (0.18, 0.42, -1.78), (0.72, 0.42, -1.78)):
        round_parts.cylinder((gauge_x, gauge_y, gauge_z), (gauge_x, gauge_y, gauge_z + 0.07),
                             0.14, (0.68, 0.60, 0.40), segments=16)
        round_parts.cylinder((gauge_x, gauge_y, gauge_z + 0.07),
                             (gauge_x, gauge_y, gauge_z + 0.085),
                             0.105, (0.82, 0.82, 0.73), segments=16)
    _box(v, -2.05, 0.22, -1.80, 1.05, 0.31, -1.69, (0.23, 0.29, 0.29))
    # Skrzynki akumulatorowe i przewody w maszynowni.
    for battery_x in (2.65, 5.85):
        _box(v, battery_x, -1.43, 0.92, battery_x + 1.0, -0.28, 1.48, (0.22, 0.27, 0.28))
        for cap_x in (battery_x + 0.2, battery_x + 0.5, battery_x + 0.8):
            round_parts.cylinder((cap_x, -0.28, 1.18), (cap_x, -0.18, 1.18),
                                 0.07, (0.64, 0.60, 0.42), segments=10)
    # Lampy sufitowe wzdłuż osi kadłuba.
    for x in (-8.0, -4.3, -0.2, 3.8, 8.0):
        _box(v, x - 0.28, 1.55, -0.35, x + 0.28, 1.68, 0.35, (0.75, 0.65, 0.40))
    # Wręgi kadłuba co ok. metr oraz grodzie końcowe.
    if not cutaway:
        for i in range(20):
            x = -9.5 + i
            for z in (-1.80, 1.70):
                _box(v, x, -1.48, z, x + 0.07, 1.82, z + 0.10, (0.40, 0.43, 0.40))
    for x in (-10.0, 9.95):
        _box(v, x, -1.48, -2.0, x + 0.05, 2.0, 2.0, (0.36, 0.39, 0.37))
    v.extend(round_parts.data)
    return v


def _launcher(mesh, inner, outer, z):
    """Tylna część wyrzutni z mosiężną pokrywą i pokrętłem."""
    direction = 1 if outer > inner else -1
    mesh.cylinder((inner, -0.55, z), (outer, -0.55, z), 0.27, (0.45, 0.49, 0.48), segments=20)
    mesh.cylinder((inner - 0.08 * direction, -0.55, z), (inner, -0.55, z), 0.31, (0.70, 0.56, 0.28), segments=20)
    mesh.cylinder((inner - 0.18 * direction, -0.55, z), (inner - 0.08 * direction, -0.55, z), 0.06, (0.62, 0.20, 0.14), segments=10)


class SubmarineInteriorRenderer:
    """Dwa tryby kamery korzystające z jednej sceny 3D wnętrza."""

    def __init__(self, window, game_data=None):
        self.window = window
        self.game_data = game_data
        self.ctx = window.ctx
        self.program = self.ctx.program(
            vertex_shader=VERTEX_SHADER, fragment_shader=FRAGMENT_SHADER
        )
        self.geometries = {}
        front_launchers = getattr(game_data, "front_torpedo_launchers", 4) or 0
        back_launchers = getattr(game_data, "back_torpedo_launchers", 0) or 0
        for mode, cutaway in (("first", False), ("cutaway", True)):
            vertices = _build_interior(
                cutaway=cutaway,
                front_launchers=front_launchers,
                back_launchers=back_launchers,
            )
            buffer = self.ctx.buffer(data=array("f", vertices).tobytes())
            geometry = self.ctx.geometry(
                [gl.BufferDescription(buffer, "3f 3f 3f", ["in_position", "in_color", "in_normal"])],
                mode=self.ctx.TRIANGLES,
            )
            self.geometries[mode] = (buffer, geometry)
        self.mode = "first"
        # Kamera zaczyna na wysokości oczu, a nie przy samej podłodze.
        self.position = [-8.5, 0.12, 0.0]
        self.yaw = 0.0
        self.pitch = 0.0
        self.distance = 25.0
        self.message = "Wnętrze okrętu: podejdź do stanowiska i naciśnij F."
        self.message_timer = 8.0
        self.selected_station_index = 0
        self.stations = (
            ("CENTRALA NAWIGACYJNA", -1.2, -1.15, "navigation"),
            ("PERYSKOP", -0.4, 0.58, "periscope"),
            ("MASZYNOWNIA", 4.0, -0.95, "engines"),
            ("RADIOSTACJA", -2.9, 1.05, "radio"),
            ("PRZEDZIAŁ TORPEDOWY", 8.1, 0.0, "torpedoes"),
            ("MINY MORSKIE", 7.0, 0.9, "mines"),
            ("MAGAZYN BRONI", -7.0, 0.92, "weapons"),
            ("DRABINKA / WŁAZ", 1.45, 0.0, "hatch"),
        )
        self.helm_control = False
        self.move_target = None
        # Flagi muszą istnieć od razu: TAB i interakcja z włazem
        # odwołują się do nich zanim gracz otworzy ekwipunek lub podejdzie do wyjścia.
        self.inventory_open = False
        self.exit_requested = False
        if game_data is not None:
            ensure_inventory(game_data)
        self.crew_walkers = []
        crew = list(getattr(game_data, "crew", {}).values()) if game_data is not None else []
        crew = [member for member in crew if isinstance(member, dict)]
        for index, member in enumerate(crew[:8]):
            self.crew_walkers.append({
                "name": member.get("name", f"Marynarz {index + 1}"),
                "x": -8.2 + index * 2.3,
                "z": -0.20 if index % 2 else 0.20,
                "direction": 1 if index % 2 == 0 else -1,
                "speed": 0.42 + (index % 3) * 0.09,
                "walk_phase": index * 0.7,
            })
        crew_mesh = Mesh()
        uniform = (0.12, 0.20, 0.25)
        skin = (0.64, 0.48, 0.35)
        boots = (0.08, 0.09, 0.09)
        crew_mesh.box(-0.15, 0.15, 0.58, 1.20, -0.13, 0.13, uniform)
        crew_mesh.box(-0.31, -0.16, 0.62, 1.12, -0.09, 0.09, uniform)
        crew_mesh.box(0.16, 0.31, 0.62, 1.12, -0.09, 0.09, uniform)
        crew_mesh.box(-0.13, -0.015, 0.08, 0.62, -0.10, 0.10, uniform)
        crew_mesh.box(0.015, 0.13, 0.08, 0.62, -0.10, 0.10, uniform)
        crew_mesh.box(-0.14, -0.01, 0.0, 0.10, -0.13, 0.13, boots)
        crew_mesh.box(0.01, 0.14, 0.0, 0.10, -0.13, 0.13, boots)
        crew_mesh.cylinder((0.0, 1.19, 0.0), (0.0, 1.55, 0.0), 0.13, skin, segments=12)
        self.crew_base_vertices = crew_mesh.data
        self.crew_buffer = None
        self.crew_geometry = None
        if self.crew_walkers:
            initial_vertices = self._crew_vertex_data()
            self.crew_buffer = self.ctx.buffer(data=array("f", initial_vertices).tobytes())
            self.crew_geometry = self.ctx.geometry(
                [gl.BufferDescription(self.crew_buffer, "3f 3f 3f",
                                      ["in_position", "in_color", "in_normal"])],
                mode=self.ctx.TRIANGLES,
            )
        if self.game_data is not None and not hasattr(self.game_data, "interior_systems"):
            self.game_data.interior_systems = {
                "navigation": "GOTOWA",
                "periscope": "SCHOWANY",
                "engines": "ZATRZYMANE",
                "radio": "WYŁĄCZONE",
                "torpedoes": "ZABEZPIECZONE",
            }

    def _crew_vertex_data(self):
        values = []
        base = self.crew_base_vertices
        for walker in self.crew_walkers:
            x = float(walker["x"])
            z = float(walker["z"])
            bob = abs(math.sin(float(walker.get("walk_phase", 0.0)))) * 0.035
            for index in range(0, len(base), 9):
                values.extend((
                    base[index] + x,
                    base[index + 1] - 1.48 + bob,
                    base[index + 2] + z,
                    base[index + 3], base[index + 4], base[index + 5],
                    base[index + 6], base[index + 7], base[index + 8],
                ))
        return values

    def _update_crew_geometry(self):
        if self.crew_buffer is not None:
            self.crew_buffer.write(array("f", self._crew_vertex_data()).tobytes())

    def set_mode(self, mode):
        # Przełączenie kamery nie resetuje pozycji ani kierunku patrzenia.
        self.mode = mode
        if mode != "first":
            self.helm_control = False
        self._clamp_pitch()

    def reset_camera(self):
        self.yaw = 0.0
        self.pitch = 0.0
        self.distance = 25.0
        self._clamp_pitch()

    def _clamp_pitch(self):
        # Przekrój dodaje 0.55 rad; suma musi zostać poniżej pionu (pi/2).
        low, high = (-0.9, 0.9) if self.mode == "first" else (0.12, 0.95)
        self.pitch = max(low, min(high, self.pitch))

    def _rotate_camera(self, dx, dy):
        # W pierwszej osobie ruch myszy w prawo obraca wzrok w prawo;
        # w przekroju kamera krąży wokół modelu.
        self.yaw += dx * 0.006 if self.mode == "first" else -dx * 0.006
        self.pitch += dy * 0.005
        self._clamp_pitch()

    def on_mouse_motion(self, x, y, dx, dy):
        self._rotate_camera(dx, dy)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self._rotate_camera(dx, dy)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.mode == "cutaway":
            self.distance = max(15.0, min(38.0, self.distance - scroll_y * 1.5))

    def _room_name(self):
        x = self.position[0]
        if x > 6.0:
            return "PRZEDZIAŁ TORPEDOWY"
        if x > 2.0:
            return "MASZYNOWNIA"
        if x > -2.4:
            return "CENTRALA DOWODZENIA"
        if x > -6.2:
            return "POMIESZCZENIA ZAŁOGI"
        return "PRZEDZIAŁ RUFOWY"

    def _nearby_station(self):
        x, z = self.position[0], self.position[2]
        nearby = [
            (math.hypot(x - sx, z - sz), name, key)
            for name, sx, sz, key in self.stations
        ]
        distance, name, key = min(nearby)
        return (name, key) if distance < 0.95 else (None, None)

    def select_station(self, index):
        if 0 <= index < len(self.stations):
            self.selected_station_index = index
            self.message = f"Wybrano: {self.stations[index][0]}. Naciśnij F, aby użyć."
            self.message_timer = 3.0

    def click_station(self, index):
        if not 0 <= index < len(self.stations):
            return
        _, sx, sz, _ = self.stations[index]
        distance = math.hypot(self.position[0] - sx, self.position[2] - sz)
        if distance <= 1.05:
            self.selected_station_index = index
            self.interact_station(index)
            return
        # Podejście kończy się przed samym urządzeniem, bez wchodzenia w model.
        dx, dz = self.position[0] - sx, self.position[2] - sz
        length = max(0.001, math.hypot(dx, dz))
        self.move_target = (sx + dx / length * 0.78, sz + dz / length * 0.78)
        self.selected_station_index = index
        self.message = f"Podejście do stanowiska: {self.stations[index][0]}."
        self.message_timer = 2.5

    def walk_toward_screen_point(self, x, y, width, height):
        # Kliknięcie w lewą/prawą część obrazu wybiera najbliższe stanowisko
        # w tym kierunku; środek korytarza prowadzi do centrali.
        if x < width * 0.34:
            candidates = (0, 3, 4)
        elif x > width * 0.66:
            candidates = (2, 4)
        else:
            candidates = (1, 0, 2)
        index = min(candidates, key=lambda i: math.hypot(
            self.position[0] - self.stations[i][1],
            self.position[2] - self.stations[i][2]))
        self.click_station(index)

    def interact_station(self, index):
        self.selected_station_index = index
        if self.mode == "cutaway":
            self.interact()
            return
        name, key = self.stations[index][0], self.stations[index][3]
        if math.hypot(self.position[0] - self.stations[index][1],
                      self.position[2] - self.stations[index][2]) > 1.05:
            self.click_station(index)
            return
        self.interact()

    def interact(self):
        if self.mode == "cutaway":
            name, _, _, key = self.stations[self.selected_station_index]
        else:
            name, key = self._nearby_station()
        if key is None:
            self.message = "Brak urządzenia w zasięgu. Podejdź bliżej stanowiska."
            self.message_timer = 3.5
            return
        if key == "mines":
            from mine_warfare import deploy_minefield
            success, message = deploy_minefield(self.game_data)
            self.message = message
            self.message_timer = 5.0
            return
        if key == "weapons":
            self.inventory_open = True
            self.message = "MAGAZYN BRONI I WYPOSAŻENIA — TAB zamyka spis."
            self.message_timer = 4.0
            return
        if key == "hatch":
            if self.game_data.depth > 1.0 or self.game_data.speed_level > 0:
                self.message = "WŁAZ ZABLOKOWANY: zatrzymaj okręt i wynurz się na powierzchnię."
                self.message_timer = 5.0
                return
            self.exit_requested = True
            self.message = "Drabinka prowadzi do otwartego włazu kiosku."
            self.message_timer = 4.0
            return
        labels = {
            "navigation": ("GOTOWA", "WYŁĄCZONA"),
            "periscope": ("PODNIESIONY", "SCHOWANY"),
            "engines": ("PRACUJĄ", "ZATRZYMANE"),
            "radio": ("WŁĄCZONE", "WYŁĄCZONE"),
            "torpedoes": ("UZBROJONE", "ZABEZPIECZONE"),
        }
        if key == "navigation" and self.mode == "first":
            self.helm_control = not self.helm_control
            if self.helm_control:
                self.game_data.autopilot = False
            self.message = (
                "STEROWANIE OKRĘTEM: A/D — kurs, W/S — prędkość, Q/E — zanurzenie. F — wyjście."
                if self.helm_control else "Opuszczono stanowisko sterowe."
            )
            self.message_timer = 6.0
            return
        systems = self.game_data.interior_systems
        current = systems.get(key, labels[key][1])
        if key == "torpedoes" and current == labels[key][1]:
            if self.game_data.torpedos_in_magazine <= 0:
                self.message = "Magazyn torped jest pusty. Nie można uzbroić wyrzutni."
                self.message_timer = 4.0
                return
        systems[key] = labels[key][1] if current == labels[key][0] else labels[key][0]
        self.message = f"{name}: {systems[key]}."
        self.message_timer = 4.0

    def update(self, delta_time, pressed_keys):
        if self.message_timer > 0:
            self.message_timer = max(0.0, self.message_timer - delta_time)
        advance_crew_walkers(self.crew_walkers, delta_time)
        self._update_crew_geometry()
        if self.mode != "first" or self.helm_control:
            return
        if self.move_target is not None:
            tx, tz = self.move_target
            dx, dz = tx - self.position[0], tz - self.position[2]
            distance = math.hypot(dx, dz)
            if distance <= 0.12:
                self.position[0], self.position[2] = tx, tz
                self.move_target = None
            else:
                step = min(distance, 2.4 * delta_time)
                self.position[0] += dx / distance * step
                self.position[2] += dz / distance * step
            return
        forward = (math.cos(self.yaw), math.sin(self.yaw))
        right = (-forward[1], forward[0])
        dx = dy = 0.0
        if arcade.key.W in pressed_keys or arcade.key.UP in pressed_keys:
            dx += forward[0]
            dy += forward[1]
        if arcade.key.S in pressed_keys or arcade.key.DOWN in pressed_keys:
            dx -= forward[0]
            dy -= forward[1]
        if arcade.key.D in pressed_keys or arcade.key.RIGHT in pressed_keys:
            dx += right[0]
            dy += right[1]
        if arcade.key.A in pressed_keys or arcade.key.LEFT in pressed_keys:
            dx -= right[0]
            dy -= right[1]
        length = math.hypot(dx, dy)
        if length:
            step = 2.4 * delta_time / length
            old_x, old_z = self.position[0], self.position[2]
            new_x = max(-9.5, min(9.5, old_x + dx * step))
            new_z = max(-1.35, min(1.35, old_z + dy * step))
            # Grodzie mają przejście tylko w środkowej części korytarza.
            for wall_x in (-6.2, -2.4, 2.0, 6.0):
                crossed = (old_x < wall_x <= new_x) or (new_x <= wall_x < old_x)
                if crossed and abs(new_z) > 0.48:
                    new_x = old_x
                    break
            # Wyposażenie zajmuje przestrzeń: nie pozwalamy przechodzić przez
            # koje, radiostację, konsolę nawigacyjną ani duże maszyny.
            obstacles = (
                (-5.0, -1.12, 0.62),
                (-3.6, -1.12, 0.62),
                (-2.95, 1.05, 0.58),
                (-1.2, -1.15, 0.58),
                (3.32, -0.95, 0.55),
                (4.52, -0.95, 0.55),
                (5.32, -0.95, 0.55),
                (-0.4, 0.58, 0.42),
                (0.75, 1.10, 0.50),
            )
            # Sprawdzamy osie osobno, aby postać mogła ślizgać się wzdłuż przeszkód.
            if any(math.hypot(new_x - ox, old_z - oz) < radius
                   for ox, oz, radius in obstacles):
                new_x = old_x
            if any(math.hypot(new_x - ox, new_z - oz) < radius
                   for ox, oz, radius in obstacles):
                new_z = old_z
            self.position[0] = new_x
            self.position[2] = new_z

    def draw(self):
        # Proporcje liczymy z rozmiaru framebuffer'a, także na ekranach HiDPI.
        width, height = self.ctx.screen.size
        if not width or not height:
            width, height = self.window.get_size()
        aspect = max(0.1, width / max(1, height))
        if self.mode == "first":
            cp = tuple(self.position)
            direction = (
                math.cos(self.yaw) * math.cos(self.pitch),
                math.sin(self.pitch),
                math.sin(self.yaw) * math.cos(self.pitch),
            )
            fov, far = 78.0, 40.0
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
        camera = arcade.camera.CameraData(
            position=cp, forward=direction, up=(0.0, 1.0, 0.0)
        )
        projection = arcade.camera.PerspectiveProjectionData(
            aspect=aspect, fov=fov, near=0.1, far=far
        )
        projector = arcade.camera.PerspectiveProjector(
            window=self.window, view=camera, projection=projection
        )
        self.program["eye"] = tuple(cp)
        self.program["ambient"] = 0.55 if self.mode == "first" else 0.75
        self.ctx.screen.use()
        self.ctx.viewport = (0, 0, *self.ctx.screen.size)
        self.ctx.screen.clear(color_normalized=(0.018, 0.055, 0.075, 1.0), depth=1.0)
        self.ctx.enable(self.ctx.DEPTH_TEST)
        try:
            with projector.activate():
                self.geometries[self.mode][1].render(self.program)
                if self.mode == "first" and self.crew_geometry is not None:
                    self.crew_geometry.render(self.program)
        finally:
            self.ctx.disable(self.ctx.DEPTH_TEST)
