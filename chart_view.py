"""Mapa nawigacyjna: linia brzegowa, porty, trasa i kontakty w dowolnej skali."""
from array import array
import json
import math
import struct
import zlib

import arcade
from arcade import gl

from game_core import compass_degrees
from periscope import contact_type_known
from world_map import (MAP_DIR, PORTS, distance_and_bearing, inverse_mercator, is_sea, local_to_world, mercator,
                       naval_bases_for_campaign, sea_route)

LEFT, RIGHT, BOTTOM, TOP = 20, 1260, 104, 640
MIN_SCALE, MAX_SCALE = float(RIGHT - LEFT), 1_200_000.0
MAX_TARGETS = 16
FACTION_COLORS = {"ALLIED": (105, 205, 255, 255), "AXIS": (235, 125, 105, 255),
                  "SOVIET": (220, 150, 220, 255), "NEUTRAL": (190, 190, 175, 255)}
MAJOR = ("Gdynia", "Scapa Flow", "Kiel", "Wilhelmshaven", "Rosyth", "Brest", "Gibraltar", "Malta", "Aleksandria",
         "Narvik", "Bergen", "Plymouth", "Kronsztad", "Trondheim", "Bordeaux", "Konstanca", "Tallinn", "Tarent")
TEXT, MUTED, GOLD = (235, 246, 248, 255), (177, 204, 211, 255), (255, 220, 145, 255)


def aircraft_symbol_segments(x, y, course_degrees, size=10.0):
    """Zwraca trzy odcinki sylwetki samolotu; kurs 0° oznacza północ."""
    values = (float(x), float(y), float(course_degrees), float(size))
    if not all(math.isfinite(value) for value in values) or size <= 0:
        return ()
    x, y, course_degrees, size = values
    angle = math.radians(course_degrees % 360.0)
    forward = (math.sin(angle), math.cos(angle))
    lateral = (math.cos(angle), -math.sin(angle))

    nose = (x + forward[0] * size, y + forward[1] * size)
    tail = (x - forward[0] * size * 0.72, y - forward[1] * size * 0.72)
    wing_center = (x - forward[0] * size * 0.08, y - forward[1] * size * 0.08)
    wing_a = (wing_center[0] + lateral[0] * size * 0.86,
              wing_center[1] + lateral[1] * size * 0.86)
    wing_b = (wing_center[0] - lateral[0] * size * 0.86,
              wing_center[1] - lateral[1] * size * 0.86)
    tail_center = (x - forward[0] * size * 0.58, y - forward[1] * size * 0.58)
    tail_a = (tail_center[0] + lateral[0] * size * 0.30,
              tail_center[1] + lateral[1] * size * 0.30)
    tail_b = (tail_center[0] - lateral[0] * size * 0.30,
              tail_center[1] - lateral[1] * size * 0.30)
    return ((nose, tail), (wing_a, wing_b), (tail_a, tail_b))

VERTEX = """#version 330
uniform WindowBlock { mat4 projection; mat4 view; } window;
uniform vec2 center;
uniform vec2 origin;
uniform float scale;
in vec2 in_position;
void main() {
    gl_Position = window.projection * window.view * vec4((in_position - center) * scale + origin, 0.0, 1.0);
}
"""
FRAGMENT = """#version 330
uniform vec4 tint;
out vec4 fragColor;
void main() { fragColor = tint; }
"""


class ChartView:
    """Stan i rysowanie mapy; rozkazy i symulacja pozostają w GameView."""

    def __init__(self, window, data, labels):
        self.window, self.ctx, self.data, self.labels = window, window.ctx, data, labels
        self.scale = 6500.0
        self.center = (0.0, 0.0)
        self.center_on_ship()
        self.program = self.ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        raw = (MAP_DIR / "land.bin").read_bytes()
        counts = struct.unpack("<3I", raw[:12])
        points = array("f", zlib.decompress(raw[12:]))
        self.layers, start = [], 0
        modes = (self.ctx.TRIANGLES, self.ctx.TRIANGLES, self.ctx.LINES)
        for count, mode, tint in zip(counts, modes, ((0.36, 0.41, 0.36, 1), (0.047, 0.18, 0.25, 1), (0.62, 0.65, 0.54, 1))):
            buffer = self.ctx.buffer(data=points[start:start + count * 2].tobytes())
            geometry = self.ctx.geometry([gl.BufferDescription(buffer, "2f", ["in_position"])], mode=mode)
            self.layers.append((geometry, tint))
            start += count * 2

        # Granice państw z Natural Earth 1:110m. Dane są ograniczone do Europy,
        # aby warstwa była lekka i nie obciążała renderowania mapy świata.
        self.border_geometry = None
        border_path = MAP_DIR / "country_borders.json"
        if border_path.exists():
            border_data = json.loads(border_path.read_text(encoding="utf-8"))
            border_points = array("f")
            for lon1, lat1, lon2, lat2 in border_data.get("segments", []):
                for latitude, longitude in ((lat1, lon1), (lat2, lon2)):
                    bx, by = mercator(latitude, longitude)
                    border_points.extend((bx, by))
            if border_points:
                border_buffer = self.ctx.buffer(data=border_points.tobytes())
                self.border_geometry = self.ctx.geometry(
                    [gl.BufferDescription(border_buffer, "2f", ["in_position"])],
                    mode=self.ctx.LINES,
                )

    # --- układ współrzędnych ----------------------------------------------
    @property
    def origin(self):
        return (LEFT + RIGHT) / 2, (BOTTOM + TOP) / 2

    def to_screen(self, latitude, longitude):
        x, y = mercator(latitude, longitude)
        return (x - self.center[0]) * self.scale + self.origin[0], (y - self.center[1]) * self.scale + self.origin[1]

    def to_geo(self, x, y):
        return inverse_mercator((x - self.origin[0]) / self.scale + self.center[0],
                                (y - self.origin[1]) / self.scale + self.center[1])

    @staticmethod
    def contains(x, y, margin=0):
        return LEFT - margin <= x <= RIGHT + margin and BOTTOM - margin <= y <= TOP + margin

    def _clamp(self):
        self.scale = max(MIN_SCALE, min(MAX_SCALE, self.scale))
        half = (RIGHT - LEFT) / 2 / self.scale
        self.center = (max(half, min(1.0 - half, self.center[0])), max(0.12, min(0.95, self.center[1])))

    def center_on_ship(self):
        self.center = mercator(self.data.world_latitude, self.data.world_longitude)
        self._clamp()

    def pan(self, dx, dy):
        self.center = self.center[0] - dx / self.scale, self.center[1] - dy / self.scale
        self._clamp()

    def zoom(self, steps, x=None, y=None):
        """Skaluje mapę tak, by punkt pod kursorem pozostał na miejscu."""
        x, y = (x, y) if x is not None and self.contains(x, y) else self.origin
        before = (x - self.origin[0]) / self.scale + self.center[0], (y - self.origin[1]) / self.scale + self.center[1]
        self.scale = max(MIN_SCALE, min(MAX_SCALE, self.scale * 1.3 ** steps))
        self.center = before[0] - (x - self.origin[0]) / self.scale, before[1] - (y - self.origin[1]) / self.scale
        self._clamp()

    # --- trasa -------------------------------------------------------------
    @property
    def route(self):
        return self.data.campaign_state.setdefault("navigation_route", [])

    def _port_at(self, x, y):
        near = [(math.dist((x, y), self.to_screen(lat, lon)), name) for name, (lat, lon, _c) in PORTS.items()]
        distance, name = min(near)
        return name if distance <= 10 else None

    def add_waypoint(self, x, y):
        """Dodaje cel trasy; odcinek do niego omija ląd. Zwraca komunikat."""
        if sum(not point.get("via") for point in self.route) >= MAX_TARGETS:
            return f"Limit trasy: {MAX_TARGETS} celów. BACKSPACE usuwa ostatni."
        name = self._port_at(x, y)
        latitude, longitude = PORTS[name][:2] if name else self.to_geo(x, y)
        if not name and not is_sea(latitude, longitude):
            return "Ten punkt leży na lądzie. Wybierz morze albo port."
        last = self.route[-1] if self.route else None
        start = (last["latitude"], last["longitude"]) if last else (self.data.world_latitude, self.data.world_longitude)
        leg = sea_route(start, (latitude, longitude))
        if leg is None:
            return "Nie znaleziono drogi morskiej do tego punktu."
        for lat, lon in leg[:-1]:
            self.route.append({"latitude": lat, "longitude": lon, "name": "Punkt pośredni", "via": True})
        self.route.append({"latitude": latitude, "longitude": longitude, "name": name or "Punkt nawigacyjny"})
        self.data.world_waypoint_port = name
        self.data.autopilot = False
        label = name or format_position(latitude, longitude)
        return f"Trasa do: {label}, {self.remaining_nm():.0f} Mm. P — autopilot, BACKSPACE — cofnij."

    def remove_last_target(self):
        route = self.route
        if route:
            route.pop()
            while route and route[-1].get("via"):
                route.pop()
        state = self.data.campaign_state
        state["navigation_route_index"] = min(int(state.get("navigation_route_index", 0)), max(0, len(route) - 1))
        self.data.world_waypoint_port = None
        self.data.autopilot = False
        return f"Usunięto cel trasy. Pozostało: {sum(not point.get('via') for point in route)}."

    def remaining_nm(self):
        index = int(self.data.campaign_state.get("navigation_route_index", 0))
        position, total = (self.data.world_latitude, self.data.world_longitude), 0.0
        for point in self.route[index:]:
            following = point["latitude"], point["longitude"]
            total += distance_and_bearing(*position, *following)[0]
            position = following
        return total

    # --- rysowanie ---------------------------------------------------------
    def _label(self, name, x, y, color, size=10):
        """Podpis, o ile nie nachodzi na już umieszczone; ważniejsze dodajemy pierwsze."""
        width = len(name) * size * 0.68
        box = (x + 7, y - 4, x + 7 + width, y + size + 3)
        if box[2] > RIGHT or not self.contains(x, y) or box[3] > TOP or box[1] < BOTTOM:
            return
        if any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in self._boxes):
            return
        self._boxes.append(box)
        self.labels.add(name, x + 7, y, color, size, key=("map", name))

    def _points(self, points, color, size):
        points = [point for point in points if self.contains(*point, -3)]
        if points:
            arcade.draw_points(points, color, size)

    def draw(self):
        self._boxes = []
        arcade.draw_lrbt_rectangle_filled(LEFT, RIGHT, BOTTOM, TOP, (12, 46, 64, 255))
        ratio = self.ctx.screen.size[0] / self.window.width
        self.ctx.screen.scissor = tuple(int(v * ratio) for v in (LEFT, BOTTOM, RIGHT - LEFT, TOP - BOTTOM))
        try:
            self.program["center"], self.program["origin"], self.program["scale"] = self.center, self.origin, self.scale
            for geometry, tint in self.layers:
                self.program["tint"] = tint
                geometry.render(self.program)
            if self.border_geometry is not None:
                self.program["tint"] = (0.82, 0.87, 0.80, 0.72)
                self.border_geometry.render(self.program)
            self._draw_grid()
            self._draw_route()
            self._draw_ports()
            self._draw_traffic()
            self._draw_ship()
            self.labels.add("GRANICE PAŃSTW — WARSTWA WSPÓŁCZESNA", RIGHT - 14, TOP - 18,
                            (210, 220, 205, 220), 9, anchor_x="right", key="border-legend")
        finally:
            self.ctx.screen.scissor = None
        arcade.draw_lrbt_rectangle_outline(LEFT, RIGHT, BOTTOM, TOP, (160, 190, 177, 255), 2)

    def _draw_grid(self):
        degrees = (RIGHT - LEFT) / self.scale * 360.0
        step = next((s for s in (0.1, 0.25, 0.5, 1, 2, 5, 10, 20) if degrees / s <= 12), 30)
        south, west = self.to_geo(LEFT, BOTTOM)
        north, east = self.to_geo(RIGHT, TOP)
        lines = []
        for index in range(math.ceil(west / step), math.floor(east / step) + 1):
            x = self.to_screen(0, index * step)[0]
            lines += [(x, BOTTOM), (x, TOP)]
            self.labels.add(f"{abs(index * step):g}°{'E' if index >= 0 else 'W'}", x + 3, BOTTOM + 5, MUTED, 8, key=("lon", index))
        for index in range(math.ceil(south / step), math.floor(north / step) + 1):
            y = self.to_screen(index * step, 0)[1]
            lines += [(LEFT, y), (RIGHT, y)]
            self.labels.add(f"{abs(index * step):g}°{'N' if index >= 0 else 'S'}", LEFT + 4, y + 2, MUTED, 8, key=("lat", index))
        arcade.draw_lines(lines, (120, 150, 158, 45), 1)
        # Podziałka w milach morskich dla szerokości środka mapy.
        nm = self.scale / 21600.0 / math.cos(math.radians(self.to_geo(*self.origin)[0]))
        length = next((v for v in (1000, 500, 200, 100, 50, 20, 10, 5, 2) if v * nm <= 220), 1)
        arcade.draw_lines([(RIGHT - 20 - length * nm, BOTTOM + 22), (RIGHT - 20, BOTTOM + 22)], TEXT, 3)
        self.labels.add(f"{length} Mm", RIGHT - 20, BOTTOM + 28, TEXT, 10, anchor_x="right", key="map-scale")

    def _draw_route(self):
        index = int(self.data.campaign_state.get("navigation_route_index", 0))
        points = [self.to_screen(self.data.world_latitude, self.data.world_longitude)]
        remaining = self.route[index:]
        points += [self.to_screen(point["latitude"], point["longitude"]) for point in remaining]
        if len(points) < 2:
            return
        arcade.draw_line_strip(points, (244, 202, 117, 230), 2)
        self._points([p for p, item in zip(points[1:], remaining) if item.get("via")], (200, 170, 110, 255), 5)
        self._points([p for p, item in zip(points[1:], remaining) if not item.get("via")], (255, 210, 115, 255), 11)

    def _draw_ports(self):
        bases = naval_bases_for_campaign(self.data)
        close = self.scale > 9000
        order = sorted(PORTS, key=lambda name: (name != self.data.current_port, name not in MAJOR))
        groups = {}
        for name in order:
            latitude, longitude, _country = PORTS[name]
            x, y = self.to_screen(latitude, longitude)
            if not self.contains(x, y):
                continue
            color = FACTION_COLORS[bases[name][3]] if name in bases else (225, 232, 225, 255)
            groups.setdefault((color, 9 if name in bases else 6), []).append((x, y))
            if close or name in MAJOR or name == self.data.current_port:
                self._label(name, x, y, color)
        for (color, size), points in groups.items():
            self._points(points, color, size)

    def _place(self, item):
        return self.to_screen(*local_to_world(self.data, item["x_nm"], item["y_nm"]))

    def _draw_traffic(self):
        """Tylko to, co okręt wie: wykryte kontakty, własne torpedy, miny i meldunki."""
        data = self.data
        for contact in data.sonar_contacts:
            friendly = bool(contact.get("friendly")) or str(contact.get("faction", "")).upper() in {"ALLIED", "FRIENDLY"}
            if (not contact.get("detected") and not friendly) or contact.get("sunk"):
                continue
            x, y = self._place(contact)
            if not self.contains(x, y):
                continue
            color = (105, 205, 255, 255) if friendly else (235, 235, 235, 255)
            if not friendly and contact_type_known(contact):
                color = (255, 110, 90, 255) if contact["kind"] == "ESCORT" else (130, 235, 180, 255)
            course = math.radians(compass_degrees(contact["course"]))
            arcade.draw_lines([(x, y), (x + math.sin(course) * 20, y + math.cos(course) * 20)], color, 2)
            self._points([(x, y)], color, 9)
            if contact["id"] == data.selected_target_id:
                arcade.draw_circle_outline(x, y, 11, (255, 220, 125, 255), 2)
            self._label(contact["id"], x, y, color, 11)
        # Samoloty patrolowe są obiektami świata, a nie samym komunikatem alarmowym.
        # Pokazujemy je na mapie wraz z aktualnym kursem, także podczas nalotu.
        world = data.campaign_state.get("world", {})
        aircraft_color = (255, 190, 95, 255)
        for plane in world.get("aircraft_patrols", ()):
            if not isinstance(plane, dict):
                continue
            try:
                x, y = self._place(plane)
                course = compass_degrees(float(plane.get("course", 0.0)))
            except (KeyError, TypeError, ValueError):
                continue
            if not self.contains(x, y):
                continue
            for start, end in aircraft_symbol_segments(x, y, course, 10.0):
                arcade.draw_line(start[0], start[1], end[0], end[1], aircraft_color, 2.5)
            self._points([(x, y)], aircraft_color, 4)
            if self.scale > 9000:
                self._label(f"SAMOLOT {plane.get('id', 'PATROL')}", x, y, aircraft_color, 9)

        self._points([self._place(item) for item in data.active_torpedoes], (255, 235, 90, 255), 5)
        self._points([self._place(item) for item in data.campaign_state.get("minefields", [])
                      if not item.get("triggered")], (255, 160, 70, 255), 6)
        for report in data.campaign_state.get("intel_reports", [])[-1:]:
            x, y = self._place(report)
            if self.contains(x, y):
                arcade.draw_circle_outline(x, y, 9, (150, 210, 255, 220), 2)
                self._label("meldunek", x + 4, y, (150, 210, 255, 220), 9)

    def _draw_ship(self):
        x, y = self.to_screen(self.data.world_latitude, self.data.world_longitude)
        if not self.contains(x, y):
            return
        heading = math.radians(compass_degrees(self.data.heading_degrees))
        arcade.draw_lines([(x, y), (x + math.sin(heading) * 24, y + math.cos(heading) * 24)], (255, 235, 155, 255), 3)
        arcade.draw_circle_filled(x, y, 6, (255, 245, 190, 255))
        arcade.draw_circle_outline(x, y, 10, (20, 25, 30, 255), 2)


def format_position(latitude, longitude):
    return (f"{abs(latitude):.2f}°{'N' if latitude >= 0 else 'S'} "
            f"{abs(longitude):.2f}°{'E' if longitude >= 0 else 'W'}")
