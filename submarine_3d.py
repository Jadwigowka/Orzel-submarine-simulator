"""Renderer 3D sceny zewnętrznej (Arcade 3.3.x): morze, niebo, port i jednostki."""
from array import array
import math

import arcade
from arcade import gl

import ship_models
from periscope import periscope_direction

# Model Orła ma 8.85 jednostki przy 84 m; ta sama skala obowiązuje dla ruchu.
UNITS_PER_NM = 1852.0 / ship_models.METERS_PER_UNIT
BUOY_TILE = 80.0
FOV = 58.0
VISIBLE_UNITS = 1400.0

COMMON = """
uniform vec3 eye;
uniform float underwater;
uniform float weather_mode;
uniform float daylight;
uniform float visibility_nm;
const vec3 SUN = vec3(0.45, 0.62, 0.64);
vec3 sky_color(vec3 ray) {
    if (underwater > 0.5) {
        return vec3(0.008, 0.075, 0.12) + max(ray.y, 0.0) * vec3(0.025, 0.12, 0.17);
    }
    vec3 clear_sky = mix(vec3(0.68, 0.75, 0.79), vec3(0.18, 0.39, 0.61), smoothstep(-0.08, 0.62, ray.y));
    vec3 night_sky = mix(vec3(0.012, 0.025, 0.055), vec3(0.025, 0.075, 0.13), smoothstep(-0.1, 0.55, ray.y));
    vec3 color = mix(night_sky, clear_sky, clamp(daylight, 0.0, 1.0));
    float overcast = clamp(weather_mode * 0.17, 0.0, 0.68);
    color = mix(color, vec3(0.31, 0.36, 0.40), overcast);
    float sun_strength = clamp(daylight * (1.0 - weather_mode * 0.18), 0.0, 1.0);
    return color + vec3(1.0, 0.82, 0.58) * pow(max(dot(ray, normalize(SUN)), 0.0), 350.0) * sun_strength;
}
vec3 with_fog(vec3 color, vec3 world) {
    float fog_range = underwater > 0.5 ? 42.0 : max(260.0, visibility_nm * 195.0 * 1.20);
    float d = distance(eye, world) / fog_range;
    vec3 ray = normalize(world - eye);
    vec3 fog_color = sky_color(vec3(ray.x, max(ray.y, 0.0), ray.z) * 0.999);
    return mix(fog_color, color, exp(-d * d * 0.85));
}
"""

MODEL_VERTEX = """#version 330
uniform WindowBlock { mat4 projection; mat4 view; } window;
uniform vec3 offset;
uniform vec3 size;
uniform vec2 rotation;
in vec3 in_position;
in vec3 in_color;
in vec3 in_normal;
out vec3 color;
out vec3 normal;
out vec3 world;
vec3 turn(vec3 p) {
    float c = cos(rotation.y), s = sin(rotation.y);
    p = vec3(p.x * c - p.y * s, p.x * s + p.y * c, p.z);
    c = cos(rotation.x); s = sin(rotation.x);
    return vec3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c);
}
void main() {
    world = offset + turn(in_position * size);
    normal = turn(in_normal / size);
    color = in_color;
    gl_Position = window.projection * window.view * vec4(world, 1.0);
}
"""

MODEL_FRAGMENT = """#version 330
in vec3 color;
in vec3 normal;
in vec3 world;
out vec4 fragColor;
uniform vec4 tint;
""" + COMMON + """
void main() {
    vec3 n = normalize(normal);
    vec3 to_eye = normalize(eye - world);
    if (dot(n, to_eye) < 0.0) n = -n;
    vec3 sun = normalize(SUN);
    float light = 0.42 + 0.18 * n.y + 0.62 * max(dot(n, sun), 0.0);
    float shine = pow(max(dot(n, normalize(sun + to_eye)), 0.0), 40.0) * 0.18;
    fragColor = vec4(with_fog(color * tint.rgb * light + shine, world), tint.a);
}
"""

SEA_VERTEX = """#version 330
uniform WindowBlock { mat4 projection; mat4 view; } window;
uniform vec2 center;
in vec2 in_position;
out vec3 world;
void main() {
    world = vec3(in_position.x + center.x, 0.0, in_position.y + center.y);
    gl_Position = window.projection * window.view * vec4(world, 1.0);
}
"""

SEA_FRAGMENT = """#version 330
in vec3 world;
out vec4 fragColor;
uniform float time;
uniform float sea_state;
""" + COMMON + """
void main() {
    vec2 p = world.xz;
    float d = distance(eye, world);
    vec2 slope = vec2(0.0);
    vec2 dir = vec2(1.0, 0.0);
    float k = 0.28;
    float wave_scale = 0.055 + sea_state * 0.018 + weather_mode * 0.012;
    for (int i = 0; i < 6; i++) {
        float fade = exp(-d * k * 0.012);
        float phase = dot(dir, p) * k + time * sqrt(k) * (1.15 + sea_state * 0.10) + float(i) * 1.7;
        slope += dir * cos(phase) * wave_scale * fade;
        dir = mat2(0.36, 0.93, -0.93, 0.36) * dir;
        k *= 1.58;
    }
    vec3 n = normalize(vec3(-slope.x, 1.0, -slope.y));
    vec3 to_eye = normalize(eye - world);
    if (underwater > 0.5) {
        vec3 underwater_color = vec3(0.045, 0.22, 0.29) + slope.x * 0.28;
        fragColor = vec4(with_fog(underwater_color, world), 0.82);
        return;
    }
    vec3 mirror = reflect(-to_eye, n);
    mirror.y = abs(mirror.y);
    float fresnel = 0.035 + (0.60 + sea_state * 0.025) * pow(1.0 - max(dot(n, to_eye), 0.0), 4.0);
    float roughness = clamp(weather_mode * 0.12 + sea_state * 0.055, 0.0, 0.72);
    vec3 water = vec3(0.018, 0.105, 0.15) + max(slope.x + slope.y, 0.0) * vec3(0.11, 0.20, 0.22);
    water = mix(water, vec3(0.20, 0.25, 0.28), roughness * 0.48);
    vec3 color = mix(water, sky_color(mirror), fresnel * (1.0 - roughness * 0.38));
    fragColor = vec4(with_fog(color, world), 0.94);
}
"""

SKY_VERTEX = """#version 330
in vec2 in_position;
uniform vec3 forward;
uniform vec3 right;
uniform vec3 up;
out vec3 ray;
void main() {
    ray = forward + right * in_position.x + up * in_position.y;
    gl_Position = vec4(in_position, 0.0, 1.0);
}
"""

SKY_FRAGMENT = """#version 330
in vec3 ray;
out vec4 fragColor;
""" + COMMON + """
void main() { fragColor = vec4(sky_color(normalize(ray)), 1.0); }
"""

EFFECTS = {  # czas trwania [s], wysokość, barwa
    "SHELL": (2.0, 3.0, (0.85, 0.92, 0.95)),
    "DEPTH_CHARGE": (3.5, 7.0, (0.80, 0.90, 0.94)),
    "TORPEDO_HIT": (4.0, 9.0, (1.0, 0.62, 0.25)),
    "GUN_HIT": (2.0, 4.0, (1.0, 0.70, 0.35)),
    "MINE_HIT": (4.0, 10.0, (0.95, 0.80, 0.55)),
    "AIR_ATTACK": (3.0, 6.0, (0.85, 0.90, 0.92)),
}


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class Submarine3DRenderer:
    """Kamera orbitująca wokół okrętu oraz wszystkie obiekty na morzu."""

    def __init__(self, window, boat_type="Orzeł", port_name="Gdynia"):
        self.window = window
        self.boat_type = boat_type
        self.ctx = window.ctx
        self.program = self.ctx.program(vertex_shader=MODEL_VERTEX, fragment_shader=MODEL_FRAGMENT)
        self.sea_program = self.ctx.program(vertex_shader=SEA_VERTEX, fragment_shader=SEA_FRAGMENT)
        self.sky_program = self.ctx.program(vertex_shader=SKY_VERTEX, fragment_shader=SKY_FRAGMENT)
        self.models = {
            name: self._geometry(data, "3f 3f 3f", ["in_position", "in_color", "in_normal"])
            for name, data in (
                ("boat", ship_models.submarine(boat_type)),
                ("deck_gun_base", ship_models.deck_gun_base()),
                ("deck_gun_barrel", ship_models.deck_gun_barrel()),
                ("deck_gun_flash", ship_models.deck_gun_flash()),
                ("AIRCRAFT", ship_models.aircraft()),
                ("MERCHANT", ship_models.merchant()),
                ("ESCORT", ship_models.escort()), ("torpedo", ship_models.torpedo()),
                ("wake", ship_models.wake()), ("buoy", ship_models.buoy()),
                ("splash", ship_models.splash()), ("puff", ship_models.puff()),
                ("port", ship_models.port(port_name)),
            )
        }
        e = 5000.0
        self.sea = self._geometry([-e, -e, e, -e, e, e, -e, -e, e, e, -e, e], "2f", ["in_position"])
        self.sky = self._geometry([-1, -1, 1, -1, 1, 1, -1, -1, 1, 1, -1, 1], "2f", ["in_position"])
        self.effects = []
        self.time = 0.0
        self.camera = None
        self.reset_camera()

    def _geometry(self, values, layout, names):
        buffer = self.ctx.buffer(data=array("f", values).tobytes())
        return self.ctx.geometry([gl.BufferDescription(buffer, layout, names)], mode=self.ctx.TRIANGLES)

    def reset_camera(self):
        self.yaw = math.radians(-125)
        self.pitch = math.radians(20)
        self.distance = 12.5

    def _rotate_camera(self, dx, dy):
        self.yaw -= dx * 0.008
        self.pitch = max(math.radians(4), min(math.radians(78), self.pitch + dy * 0.006))

    def on_mouse_motion(self, x, y, dx, dy):
        self._rotate_camera(dx, dy)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self._rotate_camera(dx, dy)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        self.distance = max(6.5, min(60.0, self.distance - scroll_y * 1.2))

    @staticmethod
    def to_scene(x_nm, y_nm):
        """Mapa: +Y to północ; scena: +Z to południe."""
        return x_nm * UNITS_PER_NM, -y_nm * UNITS_PER_NM

    def add_effect(self, kind, x_nm, y_nm):
        # Nieznane zdarzenie nie może przerwać gry; po prostu nie ma efektu.
        if kind not in EFFECTS:
            return
        self.effects.append([kind, 0.0, *self.to_scene(x_nm, y_nm)])

    def update(self, delta_time):
        self.time += delta_time
        for effect in self.effects:
            effect[1] += delta_time
        self.effects = [e for e in self.effects if e[1] < EFFECTS[e[0]][0]]

    def project(self, x_nm, y_nm, height=0.0):
        """Położenie punktu na ekranie w pikselach okna albo None poza kadrem."""
        if self.camera is None:
            return None
        eye, forward, right, up, tan_x, tan_y = self.camera
        x, z = self.to_scene(x_nm, y_nm)
        d = (x - eye[0], height - eye[1], z - eye[2])
        depth = sum(a * b for a, b in zip(d, forward))
        if depth <= 0.5:
            return None
        sx = sum(a * b for a, b in zip(d, right)) / depth / tan_x
        sy = sum(a * b for a, b in zip(d, up)) / depth / tan_y
        if abs(sx) > 1 or abs(sy) > 1:
            return None
        width, height_px = self.window.get_size()
        return (sx + 1) / 2 * width, (sy + 1) / 2 * height_px

    def _model(self, name, x, y, z, heading=0.0, pitch=0.0, size=(1.0, 1.0, 1.0), tint=(1.0, 1.0, 1.0, 1.0)):
        self.program["offset"] = x, y, z
        self.program["rotation"] = heading, pitch
        self.program["size"] = size
        self.program["tint"] = tint
        self.models[name].render(self.program)

    def _draw_contact(self, contact, boat):
        x, z = self.to_scene(contact["x_nm"], contact["y_nm"])
        if math.hypot(x - boat[0], z - boat[1]) > VISIBLE_UNITS:
            return
        # Nie renderuj statku ani sześciu cząstek dymu, jeśli cały obiekt
        # znajduje się poza kadrem kamery (także za jej plecami).
        if self.project(contact["x_nm"], contact["y_nm"], height=1.5) is None:
            return
        heading = -math.radians(contact["course"])
        sunk = contact.get("sunk_seconds", 0.0) if contact.get("sunk") else 0.0
        if sunk > 90.0:
            return
        pitch = -min(0.55, sunk * 0.010)
        y = -sunk * 0.035 + math.sin(self.time * 0.9 + x) * 0.03
        self._model(contact["kind"], x, y, z, heading, pitch)
        if not contact.get("sunk"):
            self._model("wake", x, 0.0, z, heading, size=(1.3, 1.0, 1.5))
        # Dym z komina, a po trafieniu gęsty, czarny.
        shade, radius = (0.10, 0.55) if contact.get("sunk") else (0.42, 0.22)
        for i in range(6):
            age = (self.time * 0.25 + i / 6) % 1.0
            back = age * 5.0
            self._model("puff", x - math.cos(heading) * back, max(0.3, 2.3 + y) + age * 3.0, z + math.sin(heading) * back,
                        size=(radius + age * radius * 2,) * 3, tint=(shade, shade, shade, 0.45 * (1 - age)))

    def draw(self, depth_m=0.0, position=(0.0, 0.0), heading=0.0, contacts=(), torpedoes=(), moving=True,
             aircraft=(), periscope=False, periscope_yaw=0.0, periscope_pitch=0.0, periscope_fov=18.0,
             weather="clear", daylight=1.0, visibility_nm=18.0, sea_state=1, deck_camera=None,
             gun_bearing_degrees=0.0, gun_elevation_degrees=15.0, gun_flash=0.0):
        """position w Mm na mapie, heading w stopniach świata mapy."""
        x, z = self.to_scene(*position)
        angle = -math.radians(heading)
        boat_y = -min(max(float(depth_m), 0.0) / ship_models.METERS_PER_UNIT, 14.0)

        if periscope:
            # Głowica wystaje kilka metrów nad wodę, niezależnie od zanurzenia do 12 m.
            forward = periscope_direction(heading, periscope_yaw, periscope_pitch)
            eye = [x, 0.55, z]
        elif deck_camera is not None:
            # Kamera pierwszoosobowa jest osadzona na modelu zewnętrznym okrętu.
            # Wnętrze ma długość ok. 29.6 jednostki, model zewnętrzny ok. 8.85.
            model_length = ship_models.BOAT_LENGTH_M.get(
                str(getattr(self, "boat_type", "Orzeł")), 84.0
            ) / ship_models.METERS_PER_UNIT
            deck_scale = model_length / 29.6
            local_position = deck_camera.get("position", (0.0, 1.95, 0.0))
            local_x_position = float(local_position[0])
            local_y_position = float(local_position[1])
            local_z_position = float(local_position[2])
            gun_recoil = max(0.0, min(0.24, float(deck_camera.get("gun_recoil", 0.0))))
            if gun_recoil > 0.0:
                kick = gun_recoil * 1.6
                local_x_position -= math.cos(float(deck_camera.get("yaw", 0.0))) * kick
                local_z_position -= math.sin(float(deck_camera.get("yaw", 0.0))) * kick
                local_y_position += gun_recoil * 0.45
            local_x = local_x_position * deck_scale
            local_z = local_z_position * deck_scale
            cosine, sine = math.cos(angle), math.sin(angle)
            eye = [
                x + local_x * cosine + local_z * sine,
                boat_y + local_y_position * deck_scale,
                z - local_x * sine + local_z * cosine,
            ]
            yaw = float(deck_camera.get("yaw", 0.0))
            pitch = max(-1.25, min(1.25, float(deck_camera.get("pitch", 0.0))))
            local_forward = (
                math.cos(yaw) * math.cos(pitch),
                math.sin(pitch),
                math.sin(yaw) * math.cos(pitch),
            )
            forward = (
                local_forward[0] * cosine + local_forward[2] * sine,
                local_forward[1],
                -local_forward[0] * sine + local_forward[2] * cosine,
            )
        else:
            target = (x, boat_y + 0.35, z)
            camera_yaw = self.yaw + angle
            horizontal = math.cos(self.pitch) * self.distance
            eye = [target[0] + math.sin(camera_yaw) * horizontal,
                   target[1] + math.sin(self.pitch) * self.distance,
                   target[2] + math.cos(camera_yaw) * horizontal]
            # Kamera nie może tkwić dokładnie w tafli wody.
            if abs(eye[1]) < 0.4:
                eye[1] = 0.4 if eye[1] >= 0 else -0.4
            delta = tuple(target[i] - eye[i] for i in range(3))
            length = math.sqrt(sum(c * c for c in delta))
            forward = tuple(c / length for c in delta)
        right = _cross(forward, (0.0, 1.0, 0.0))
        norm = math.sqrt(sum(c * c for c in right))
        right = tuple(c / norm for c in right)
        up = _cross(right, forward)

        width, height = self.ctx.screen.size
        if not width or not height:
            width, height = self.window.get_size()
        aspect = max(0.1, width / max(1, height))
        active_fov = (
            max(6.0, min(28.0, float(periscope_fov))) if periscope else
            (82.0 if deck_camera is not None and deck_camera.get("running", False) else
             74.0 if deck_camera is not None else FOV)
        )
        tan_y = math.tan(math.radians(active_fov) / 2)
        self.camera = (eye, forward, right, up, tan_y * aspect, tan_y)
        projector = arcade.camera.PerspectiveProjector(
            window=self.window,
            view=arcade.camera.CameraData(position=tuple(eye), forward=forward, up=(0.0, 1.0, 0.0)),
            projection=arcade.camera.PerspectiveProjectionData(aspect=aspect, fov=active_fov, near=0.3, far=6000.0),
        )

        under = 1.0 if eye[1] < 0 else 0.0
        weather_codes = {"clear": 0.0, "cloudy": 1.0, "rain": 2.0, "fog": 3.0, "storm": 4.0}
        weather_mode = weather_codes.get(str(weather).lower(), 0.0)
        daylight = 0.12 + 0.88 * max(0.0, min(1.0, float(daylight)))
        visibility_nm = max(0.5, min(30.0, float(visibility_nm)))
        for program in (self.program, self.sea_program, self.sky_program):
            program["underwater"] = under
            program["weather_mode"] = weather_mode
            program["daylight"] = daylight
        # The sky shader has no world-distance fog and therefore optimizes
        # visibility_nm out; bind it only to programs that actually use it.
        self.program["visibility_nm"] = visibility_nm
        self.sea_program["visibility_nm"] = visibility_nm
        self.sea_program["sea_state"] = max(1.0, min(5.0, float(sea_state)))
        self.program["eye"] = self.sea_program["eye"] = tuple(eye)
        self.sky_program["forward"] = forward
        self.sky_program["right"] = tuple(c * tan_y * aspect for c in right)
        self.sky_program["up"] = tuple(c * tan_y for c in up)
        self.sea_program["center"] = x, z
        self.sea_program["time"] = self.time

        self.ctx.screen.use()
        self.ctx.viewport = (0, 0, *self.ctx.screen.size)
        self.ctx.screen.clear(color_normalized=(0.12, 0.28, 0.38, 1.0), depth=1.0)
        self.sky.render(self.sky_program)
        self.ctx.enable(self.ctx.DEPTH_TEST)
        try:
            with projector.activate():
                if math.hypot(x, z) < VISIBLE_UNITS:
                    self._model("port", 0.0, 0.0, 0.0)
                if not periscope:
                    bob = math.sin(self.time * 0.8) * 0.02 if depth_m <= 1 else 0.0
                    self._model("boat", x, boat_y + bob, z, angle, math.sin(self.time * 0.6) * 0.006)
                    # Działo jest osobnym modelem: jego obrót i elewacja odpowiadają
                    # rzeczywistemu stanowi mechanizmu, również z kamery pokładowej.
                    boat_length_m = ship_models.BOAT_LENGTH_M.get(
                        str(getattr(self, "boat_type", "Orzeł")), 84.0
                    )
                    boat_scale = boat_length_m / 84.0
                    deck_scale = (boat_length_m / ship_models.METERS_PER_UNIT) / 29.6
                    # Oś deck-model x=8.70 odpowiada temu punktowi na zewnętrznym kadłubie.
                    local_gun_x = 8.70 * deck_scale
                    gun_x = x + local_gun_x * math.cos(angle)
                    gun_z = z - local_gun_x * math.sin(angle)
                    gun_y = boat_y + 0.305 * boat_scale + bob
                    gun_heading = angle - math.radians(float(gun_bearing_degrees))
                    gun_pitch = math.radians(max(0.0, min(45.0, float(gun_elevation_degrees))))
                    gun_size = (boat_scale, boat_scale, boat_scale)
                    # Cokół pozostaje pionowy; osobno obracamy i podnosimy lufę.
                    self._model("deck_gun_base", gun_x, gun_y, gun_z, angle, 0.0,
                                size=gun_size)
                    barrel_y = gun_y + 0.171 * boat_scale
                    self._model("deck_gun_barrel", gun_x, barrel_y, gun_z,
                                gun_heading, gun_pitch, size=gun_size)
                    flash = max(0.0, min(0.24, float(gun_flash)))
                    if flash > 0.01:
                        intensity = min(1.0, flash / 0.18)
                        flash_scale = boat_scale * (0.50 + 0.65 * intensity)
                        self._model(
                            "deck_gun_flash", gun_x, barrel_y, gun_z,
                            gun_heading, gun_pitch,
                            size=(flash_scale, flash_scale, flash_scale),
                            tint=(1.0, 0.72 + 0.24 * intensity, 0.42 + 0.38 * intensity, 1.0),
                        )
                self._draw_buoys(x, z)
                # Woda jest półprzezroczysta, więc rysujemy ją po obiektach stałych.
                self.sea.render(self.sea_program)
                if depth_m < 2 and moving and not periscope:
                    self._model("wake", x, 0.0, z, angle)
                for contact in contacts:
                    if not (contact.get("detected") or contact.get("friendly")
                            or str(contact.get("faction", "")).upper() in {"ALLIED", "FRIENDLY"}):
                        continue
                    self._draw_contact(contact, (x, z))
                if not periscope or eye[1] >= 0.0:
                    for plane in aircraft:
                        ax, az = self.to_scene(plane.get("x_nm", 0.0), plane.get("y_nm", 0.0))
                        altitude = max(3.0, min(18.0, float(plane.get("altitude", 8.0))))
                        if self.project(plane.get("x_nm", 0.0), plane.get("y_nm", 0.0), altitude) is None:
                            continue
                        course = -math.radians(float(plane.get("course", 0.0)))
                        self._model("AIRCRAFT", ax, altitude, az, course, size=(0.96, 0.92, 0.96))
                for torpedo in torpedoes:
                    if self.project(torpedo["x_nm"], torpedo["y_nm"], 0.35) is None:
                        continue
                    tx, tz = self.to_scene(torpedo["x_nm"], torpedo["y_nm"])
                    self._model("torpedo", tx, 0.0, tz, -math.radians(torpedo["course"]))
                for kind, age, ex, ez in self.effects:
                    duration, tall, color = EFFECTS[kind]
                    phase = age / duration
                    rise = math.sin(min(1.0, phase * 1.15) * math.pi) * tall
                    wide = tall * (0.35 + phase * 0.5)
                    self._model("splash", ex, 0.0, ez, size=(wide, max(0.05, rise), wide),
                                tint=(*color, 0.85 * (1 - phase)))
        finally:
            self.ctx.disable(self.ctx.DEPTH_TEST)

    def _draw_buoys(self, x, z):
        tile_x, tile_z = round(x / BUOY_TILE), round(z / BUOY_TILE)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for bx, bz in ((15.0, 9.0), (-22.0, -16.0), (34.0, -28.0)):
                    wx, wz = bx + (tile_x + i) * BUOY_TILE, bz + (tile_z + j) * BUOY_TILE
                    # Bez boi na lądzie i przy pirsie.
                    if wx < 20.0 and wx > -120.0 and abs(wz) < 130.0:
                        continue
                    self._model("buoy", wx, math.sin(self.time * 1.1 + wx) * 0.05, wz)
