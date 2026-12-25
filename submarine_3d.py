"""Lekki renderer 3D dla symulatora Orzeł (Arcade 3.3.x).

Model i środowisko są generowane proceduralnie; nie wymagają zewnętrznych assetów.
"""
from array import array
import math

import arcade
from arcade import gl


# Model ma 8.85 jednostki, a ORP Orzeł 84 m; ta sama skala obowiązuje dla ruchu.
UNITS_PER_NM = 1852.0 / (84.0 / 8.85)
BUOY_TILE = 80.0

VERTEX_SHADER = """#version 330
uniform WindowBlock {
    mat4 projection;
    mat4 view;
} window;

in vec3 in_position;
in vec3 in_color;
out vec3 vertex_color;

void main() {
    gl_Position = window.projection * window.view * vec4(in_position, 1.0);
    vertex_color = in_color;
}
"""

FRAGMENT_SHADER = """#version 330
in vec3 vertex_color;
out vec4 fragColor;

void main() {
    fragColor = vec4(vertex_color, 1.0);
}
"""


def _triangle(target, a, b, c, color):
    for point in (a, b, c):
        target.extend((*point, *color))


def _quad(target, a, b, c, d, color):
    _triangle(target, a, b, c, color)
    _triangle(target, a, c, d, color)


def _box(target, minimum, maximum, color):
    x0, y0, z0 = minimum
    x1, y1, z1 = maximum
    p000 = (x0, y0, z0)
    p001 = (x0, y0, z1)
    p010 = (x0, y1, z0)
    p011 = (x0, y1, z1)
    p100 = (x1, y0, z0)
    p101 = (x1, y0, z1)
    p110 = (x1, y1, z0)
    p111 = (x1, y1, z1)
    _quad(target, p000, p100, p110, p010, color)
    _quad(target, p101, p001, p011, p111, color)
    _quad(target, p001, p000, p010, p011, color)
    _quad(target, p100, p101, p111, p110, color)
    _quad(target, p010, p110, p111, p011, color)
    _quad(target, p001, p101, p100, p000, color)


def _make_hull():
    vertices = []
    rings = [
        (-4.5, 0.10, 0.12),
        (-4.0, 0.48, 0.42),
        (-3.0, 0.68, 0.58),
        (-1.5, 0.76, 0.64),
        (0.5, 0.76, 0.64),
        (2.5, 0.68, 0.58),
        (3.7, 0.48, 0.42),
        (4.35, 0.12, 0.14),
    ]
    segments = 20
    center_y = -0.10
    for ring_index in range(len(rings) - 1):
        x0, ry0, rz0 = rings[ring_index]
        x1, ry1, rz1 = rings[ring_index + 1]
        for segment in range(segments):
            a0 = 2 * math.pi * segment / segments
            a1 = 2 * math.pi * (segment + 1) / segments

            def point(x, ry, rz, angle):
                return (x, center_y + math.sin(angle) * ry, math.cos(angle) * rz)

            p0 = point(x0, ry0, rz0, a0)
            p1 = point(x1, ry1, rz1, a0)
            p2 = point(x1, ry1, rz1, a1)
            p3 = point(x0, ry0, rz0, a1)
            shade = 0.88 if math.cos((a0 + a1) * 0.5) > 0 else 0.68
            color = (0.13 * shade, 0.25 * shade, 0.30 * shade)
            _quad(vertices, p0, p1, p2, p3, color)
    return vertices


def _make_superstructure():
    vertices = []
    # Kiosk zintegrowany z kadłubem.
    _box(vertices, (-0.95, 0.52, -0.27), (0.85, 1.48, 0.27), (0.28, 0.34, 0.35))
    # Mostek i osłona peryskopu.
    _box(vertices, (-0.55, 1.43, -0.22), (0.48, 1.62, 0.22), (0.42, 0.47, 0.46))
    # Peryskop i antena.
    _box(vertices, (-0.08, 1.60, -0.035), (0.00, 2.20, 0.035), (0.58, 0.61, 0.56))
    _box(vertices, (0.40, 1.60, -0.025), (0.46, 1.98, 0.025), (0.65, 0.67, 0.62))
    # Ster dziobowy i rufowy.
    _box(vertices, (3.55, -0.28, -0.75), (3.85, 0.16, 0.75), (0.16, 0.22, 0.26))
    _box(vertices, (-4.05, -0.28, -0.62), (-3.75, 0.16, 0.62), (0.16, 0.22, 0.26))
    # Śruba i wał.
    _box(vertices, (-4.75, -0.12, -0.08), (-4.35, -0.06, 0.08), (0.50, 0.52, 0.47))
    return vertices




def _make_navigation_buoys(tile_x=0, tile_z=0):
    """Stałe punkty odniesienia; wzór powtarza się na polach wokół okrętu."""
    vertices = []
    positions = (
        (15.0, 5.0), (-15.0, 8.0), (8.0, -18.0),
        (-22.0, -16.0), (27.0, 21.0), (-30.0, 25.0),
        (2.0, 32.0), (34.0, -28.0),
    )
    placed = [
        (x + (tile_x + i) * BUOY_TILE, z + (tile_z + j) * BUOY_TILE)
        for i in (-1, 0, 1) for j in (-1, 0, 1) for x, z in positions
    ]
    for x, z in placed:
        _box(vertices, (x - 0.32, -0.72, z - 0.32),
             (x + 0.32, -0.35, z + 0.32), (0.12, 0.20, 0.23))
        _box(vertices, (x - 0.12, -0.35, z - 0.12),
             (x + 0.12, 0.28, z + 0.12), (0.88, 0.82, 0.68))
        _box(vertices, (x - 0.17, 0.28, z - 0.17),
             (x + 0.17, 0.48, z + 0.17), (0.72, 0.12, 0.10))
        _box(vertices, (x - 0.10, 0.48, z - 0.10),
             (x + 0.10, 0.68, z + 0.10), (0.92, 0.88, 0.72))
    return vertices


def _make_wake():
    vertices = []
    # Kilwatera znajduje się za rufą (+X to dziób).
    _quad(vertices,
          (-4.2, -0.685, -0.18), (-4.2, -0.685, 0.18),
          (-8.2, -0.685, 0.72), (-8.2, -0.685, -0.72),
          (0.48, 0.76, 0.82))
    _quad(vertices,
          (-4.5, -0.68, -0.12), (-4.5, -0.68, 0.12),
          (-7.0, -0.68, 0.35), (-7.0, -0.68, -0.35),
          (0.72, 0.86, 0.88))
    return vertices


def _make_sea():
    vertices = []
    extent = 120.0
    y = -0.72
    color = (0.045, 0.27, 0.36)
    _quad(
        vertices,
        (-extent, y, -extent),
        (extent, y, -extent),
        (extent, y, extent),
        (-extent, y, extent),
        color,
    )
    return vertices


class Submarine3DRenderer:
    """Kamera perspektywiczna, proceduralny model okrętu i płaszczyzna morza."""

    def __init__(self, window):
        self.window = window
        self.ctx = window.ctx
        self.program = self.ctx.program(
            vertex_shader=VERTEX_SHADER,
            fragment_shader=FRAGMENT_SHADER,
        )

        self.hull_base = _make_hull()
        self.superstructure_base = _make_superstructure()
        self.hull_buffer = self._make_geometry(self.hull_base)
        self.superstructure = self._make_geometry(self.superstructure_base)
        self.sea_base = _make_sea()
        self.sea = self._make_geometry(self.sea_base)
        self.buoys = self._make_geometry(_make_navigation_buoys())
        self.buoy_tile = (0, 0)
        self.wake = self._make_geometry(_make_wake())
        self.current_transform = None

        self.yaw = math.radians(-145)
        self.pitch = math.radians(24)
        self.distance = 12.5
        self.dragging = False
        self.last_mouse = (0, 0)
        self.current_depth_offset = None

    def _make_geometry(self, values):
        data = array("f", values).tobytes()
        buffer = self.ctx.buffer(data=data)
        geometry = self.ctx.geometry(
            [
                gl.BufferDescription(
                    buffer,
                    "3f 3f",
                    ["in_position", "in_color"],
                )
            ],
            mode=self.ctx.TRIANGLES,
        )
        return buffer, geometry

    @staticmethod
    def _transform_vertices(vertices, offset_y, world_x, world_z, heading):
        transformed = vertices.copy()
        cosine = math.cos(heading)
        sine = math.sin(heading)
        for index in range(0, len(vertices), 6):
            local_x = vertices[index]
            local_z = vertices[index + 2]
            transformed[index] = world_x + local_x * cosine + local_z * sine
            transformed[index + 1] = vertices[index + 1] + offset_y
            transformed[index + 2] = world_z - local_x * sine + local_z * cosine
        return transformed

    def update_depth(self, depth_m, world_x=0.0, world_z=0.0, heading=0.0):
        offset = -min(max(float(depth_m), 0.0) * 0.10, 12.0)
        transform = (
            round(offset, 3), round(world_x, 3),
            round(world_z, 3), round(heading, 3)
        )
        if transform == self.current_transform:
            return

        hull = self._transform_vertices(
            self.hull_base, offset, world_x, world_z, heading
        )
        superstructure = self._transform_vertices(
            self.superstructure_base, offset, world_x, world_z, heading
        )
        wake = self._transform_vertices(
            _make_wake(), offset, world_x, world_z, heading
        )
        self.hull_buffer[0].write(array("f", hull).tobytes())
        self.superstructure[0].write(array("f", superstructure).tobytes())
        self.wake[0].write(array("f", wake).tobytes())

        # Płaszczyzna wody podąża za okrętem, więc nie da się wypłynąć poza mapę morza.
        sea = self.sea_base.copy()
        for index in range(0, len(sea), 6):
            sea[index] += world_x
            sea[index + 2] += world_z
        self.sea[0].write(array("f", sea).tobytes())

        # Boje stoją w miejscu; dokładamy kolejne pola, gdy okręt płynie dalej.
        tile = (round(world_x / BUOY_TILE), round(world_z / BUOY_TILE))
        if tile != self.buoy_tile:
            self.buoys[0].write(array("f", _make_navigation_buoys(*tile)).tobytes())
            self.buoy_tile = tile
        self.current_transform = transform

    def reset_camera(self):
        self.yaw = math.radians(-145)
        self.pitch = math.radians(24)
        self.distance = 12.5

    def _rotate_camera(self, dx, dy):
        self.yaw -= dx * 0.008
        self.pitch = max(math.radians(8), min(math.radians(78), self.pitch + dy * 0.006))

    def on_mouse_motion(self, x, y, dx, dy):
        self._rotate_camera(dx, dy)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self._rotate_camera(dx, dy)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        self.distance = max(6.5, min(34.0, self.distance - scroll_y * 1.2))

    def draw(self, depth_m=0.0, position=(0.0, 0.0), heading=0.0):
        world_x, world_z = position
        self.update_depth(depth_m, world_x, world_z, heading)

        target = (world_x, -0.05 - min(max(float(depth_m), 0.0) * 0.10, 12.0), world_z)
        horizontal = math.cos(self.pitch) * self.distance
        # Kamera pozostaje za okrętem, zachowując ręcznie ustawiony kąt orbitowania.
        camera_yaw = self.yaw + heading
        camera_position = (
            target[0] + math.sin(camera_yaw) * horizontal,
            target[1] + math.sin(self.pitch) * self.distance,
            target[2] + math.cos(camera_yaw) * horizontal,
        )
        direction = tuple(target[i] - camera_position[i] for i in range(3))
        length = math.sqrt(sum(component * component for component in direction))
        forward = tuple(component / length for component in direction)

        # Proporcje liczymy z rozmiaru framebuffer'a, także na ekranach HiDPI.
        width, height = self.ctx.screen.size
        if not width or not height:
            width, height = self.window.get_size()
        aspect = max(0.1, width / max(1, height))
        camera_data = arcade.camera.CameraData(
            position=camera_position,
            forward=forward,
            up=(0.0, 1.0, 0.0),
        )
        projection = arcade.camera.PerspectiveProjectionData(
            aspect=aspect,
            fov=58.0,
            near=0.1,
            far=300.0,
        )
        projector = arcade.camera.PerspectiveProjector(
            window=self.window,
            view=camera_data,
            projection=projection,
        )

        self.ctx.screen.use()
        self.ctx.viewport = (0, 0, *self.ctx.screen.size)
        # Jawne czyszczenie koloru usuwa pozostałości poprzedniej klatki.
        self.ctx.screen.clear(color_normalized=(0.12, 0.28, 0.38, 1.0), depth=1.0)
        self.ctx.enable(self.ctx.DEPTH_TEST)
        try:
            with projector.activate():
                self.sea[1].render(self.program)
                self.buoys[1].render(self.program)
                if depth_m < 2:
                    self.wake[1].render(self.program)
                self.hull_buffer[1].render(self.program)
                self.superstructure[1].render(self.program)
        finally:
            self.ctx.disable(self.ctx.DEPTH_TEST)
