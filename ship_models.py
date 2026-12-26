"""Proceduralne modele 3D: okręty, statki, port i torpeda (bez OpenGL).

Wierzchołek to 9 liczb: pozycja, kolor, normalna. Linia wodna ma y = 0,
dziób wskazuje +X, a 1 jednostka to około 9.5 m.
"""
from __future__ import annotations

import math

METERS_PER_UNIT = 84.0 / 8.85
BOAT_LENGTH_M = {"Orzeł": 84.0, "Wilk": 78.5, "U": 58.0, "S-1": 64.3}

GREY, DARK, LIGHT = (0.42, 0.47, 0.49), (0.13, 0.17, 0.19), (0.62, 0.66, 0.66)
RED, WHITE, WOOD, BLACK = (0.55, 0.13, 0.10), (0.88, 0.87, 0.82), (0.45, 0.34, 0.22), (0.07, 0.08, 0.09)


def _unit(v):
    length = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / length for c in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


class Mesh:
    def __init__(self):
        self.data = []

    def tri(self, a, b, c, color, normals=None):
        if normals is None:
            normals = (_unit(_cross(_sub(b, a), _sub(c, a))),) * 3
        for point, normal in zip((a, b, c), normals):
            self.data.extend((*point, *color, *normal))

    def quad(self, a, b, c, d, color, normals=None):
        first = second = None
        if normals:
            first, second = normals[:3], (normals[0], normals[2], normals[3])
        self.tri(a, b, c, color, first)
        self.tri(a, c, d, color, second)

    def box(self, x0, x1, y0, y1, z0, z1, color, taper=0.0):
        """Prostopadłościan; taper zwęża górę."""
        low = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]
        t = taper
        high = [(x0 + t, y1, z0 + t), (x1 - t, y1, z0 + t), (x1 - t, y1, z1 - t), (x0 + t, y1, z1 - t)]
        for i in range(4):
            j = (i + 1) % 4
            self.quad(low[i], low[j], high[j], high[i], color)
        self.quad(*high, color)
        self.quad(*low, color)

    def loft(self, rings, colors, closed=True):
        """Gładka powłoka rozpięta na kolejnych przekrojach."""
        count = len(rings[0])

        def normal(i, j):
            left = (j - 1) % count if closed else max(0, j - 1)
            right = (j + 1) % count if closed else min(count - 1, j + 1)
            along = _sub(rings[min(i + 1, len(rings) - 1)][j], rings[max(i - 1, 0)][j])
            return _unit(_cross(along, _sub(rings[i][right], rings[i][left])))

        for i in range(len(rings) - 1):
            for j in range(count if closed else count - 1):
                k = (j + 1) % count
                self.quad(rings[i][j], rings[i + 1][j], rings[i + 1][k], rings[i][k],
                          colors(rings[i][j], rings[i][k]) if callable(colors) else colors,
                          (normal(i, j), normal(i + 1, j), normal(i + 1, k), normal(i, k)))

    def cylinder(self, a, b, radius, color, radius_b=None, segments=12):
        radius_b = radius if radius_b is None else radius_b
        axis = _unit(_sub(b, a))
        side = _unit(_cross(axis, (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0)))
        up = _cross(axis, side)

        def ring(center, r):
            return [tuple(center[n] + r * (math.cos(t) * side[n] + math.sin(t) * up[n]) for n in range(3))
                    for t in (2 * math.pi * s / segments for s in range(segments))]
        first, last = ring(a, radius), ring(b, radius_b)
        self.loft([first, last], color)
        for center, points in ((a, first), (b, last)):
            for s in range(segments):
                self.tri(center, points[s], points[(s + 1) % segments], color)

    def gun(self, x, y, z=0.0, size=1.0, forward=1):
        self.cylinder((x, y, z), (x, y + 0.12 * size, z), 0.11 * size, GREY)
        self.box(x - 0.10 * size, x + 0.12 * size, y + 0.10 * size, y + 0.26 * size,
                 z - 0.10 * size, z + 0.10 * size, GREY, 0.02 * size)
        self.cylinder((x, y + 0.20 * size, z), (x + forward * 0.55 * size, y + 0.26 * size, z), 0.025 * size, DARK, segments=8)

    def rail(self, x0, x1, y, z, color=LIGHT, step=0.3):
        height = 0.10
        self.cylinder((x0, y + height, z), (x1, y + height, z), 0.006, color, segments=4)
        for i in range(int((x1 - x0) / step) + 1):
            self.cylinder((x0 + i * step, y, z), (x0 + i * step, y + height, z), 0.006, color, segments=4)


def _pressure_hull(mesh):
    rings = []
    for x, ry, rz in ((-4.45, .03, .03), (-4.2, .10, .10), (-3.7, .19, .20), (-2.9, .28, .30), (-1.8, .34, .37),
                      (-0.5, .36, .40), (1.0, .36, .40), (2.3, .33, .36), (3.2, .27, .27), (3.9, .22, .16),
                      (4.3, .18, .06), (4.40, .15, .01)):
        rings.append([(x, -0.12 + math.sin(t) * ry, math.cos(t) * rz)
                      for t in (2 * math.pi * s / 28 for s in range(28))])
    mesh.loft(rings, lambda a, b: RED if max(a[1], b[1]) < -0.12 else (0.27, 0.32, 0.34))


def submarine(boat_type="Orzeł"):
    """Okręt gracza: kadłub, pokład, kiosk, działo, peryskopy, stery i śruby."""
    m = Mesh()
    _pressure_hull(m)
    # Pokład lekki z drewnianym poszyciem.
    outline = ((-4.3, .03), (-3.6, .12), (-2.2, .19), (0.0, .22), (2.2, .19), (3.5, .12), (4.42, .015))
    top, deck = 0.30, (0.24, 0.25, 0.24)
    for (x0, w0), (x1, w1) in zip(outline, outline[1:]):
        rise0, rise1 = (max(0.0, x - 2.5) * 0.05 for x in (x0, x1))
        m.quad((x0, top + rise0, -w0), (x1, top + rise1, -w1), (x1, top + rise1, w1), (x0, top + rise0, w0), deck)
        for side in (-1, 1):
            m.quad((x0, top + rise0, side * w0), (x1, top + rise1, side * w1),
                   (x1, 0.02, side * w1 * 1.25), (x0, 0.02, side * w0 * 1.25), (0.30, 0.35, 0.37))
    # Wzmocnione panele pokładu i antypoślizgowe pasy komunikacyjne.
    for x in (-3.35, -2.95, -2.55, -2.15, -1.75, -1.35):
        for side in (-1, 1):
            m.box(x, x + 0.035, 0.305, 0.316, side * 0.115 - 0.012, side * 0.115 + 0.012, (0.12, 0.15, 0.15))
    # Pokrywy włazów i ich zawiasy.
    for x, half_width in ((-3.15, 0.105), (-2.35, 0.12), (2.75, 0.10)):
        m.box(x - 0.22, x + 0.22, 0.305, 0.326, -half_width, half_width, (0.19, 0.22, 0.22))
        m.box(x - 0.16, x + 0.16, 0.326, 0.331, -half_width + 0.018, half_width - 0.018, (0.29, 0.31, 0.29))
        m.cylinder((x - 0.17, 0.332, -half_width + 0.02), (x - 0.17, 0.35, -half_width + 0.02), 0.012, LIGHT, segments=6)
    # Nitowane mocowania i drobne elementy pokładowe.
    for x in (-3.7, -3.1, -2.5, -1.9, -1.3, -0.7, 0.8, 1.5, 2.2, 2.9, 3.5):
        for side in (-1, 1):
            m.cylinder((x, 0.315, side * 0.19), (x, 0.329, side * 0.19), 0.012, LIGHT, segments=6)
    # Kratki wentylacyjne maszynowni.
    for i in range(5):
        x = -3.75 + i * 0.12
        m.box(x, x + 0.045, 0.305, 0.32, -0.085, 0.085, BLACK)
    # Szczeliny odwadniające.
    for i in range(22):
        x = -2.9 + i * 0.27
        for side in (-1, 1):
            m.box(x, x + 0.10, 0.17, 0.205, side * 0.222 - 0.012, side * 0.222 + 0.012, BLACK)
    # Kiosk o opływowym przekroju.
    size = 0.85 if boat_type in ("U", "S-1") else 1.0
    def sail(y, length, width):
        return [(0.1 + math.cos(t) * length, y, math.sin(t) * width) for t in (2 * math.pi * s / 24 for s in range(24))]
    m.loft([sail(0.28, .95 * size, .20), sail(0.62, .85 * size, .185), sail(0.88, .74 * size, .175)], (0.33, 0.38, 0.40))
    rim = sail(0.88, .74 * size, .175)
    for j in range(24):
        m.tri((0.1, 0.84, 0), rim[j], rim[(j + 1) % 24], WOOD)
    m.loft([sail(0.88, .62 * size, .175), sail(0.97, .64 * size, .185)], (0.36, 0.41, 0.43))
    m.cylinder((0.18, .84, 0), (0.18, 1.30, 0), .045, GREY)
    m.cylinder((0.18, 1.30, 0), (0.18, 1.72, 0), .018, LIGHT)
    m.cylinder((-0.08, .84, 0), (-0.08, 1.52, 0), .018, LIGHT)
    m.box(0.16, 0.24, 1.70, 1.76, -.025, .025, DARK)
    # Stopnie drabinki i uchwyty po bokach kiosku.
    for side in (-1, 1):
        m.cylinder((-0.57 * size, 0.42, side * 0.17), (-0.57 * size, 0.82, side * 0.17), 0.012, LIGHT, segments=6)
        for rung in range(5):
            y = 0.45 + rung * 0.075
            m.cylinder((-0.59 * size, y, side * 0.17), (-0.45 * size, y, side * 0.17), 0.010, LIGHT, segments=6)
    # Małe okna obserwacyjne i osłona mostka.
    for side in (-1, 1):
        m.box(0.63, 0.76, 0.70, 0.76, side * 0.17 - 0.012, side * 0.17 + 0.012, BLACK)
        m.box(0.32, 0.38, 0.89, 0.93, side * 0.17 - 0.008, side * 0.17 + 0.008, DARK)
    # Bandera na rufie kiosku.
    m.cylinder((-0.62 * size, .84, 0), (-0.68 * size, 1.32, 0), .008, LIGHT, segments=6)
    fx = -0.68 * size
    m.quad((fx, 1.22, 0), (fx - .30, 1.22, .02), (fx - .30, 1.31, .02), (fx, 1.31, 0), WHITE)
    m.quad((fx, 1.13, 0), (fx - .30, 1.13, .02), (fx - .30, 1.22, .02), (fx, 1.22, 0), (0.80, 0.08, 0.12))
    # Działo pokładowe jest osobnym modelem, aby lufa mogła obracać się i podnosić.
    # Lina antenowa, relingi i pachoły.
    m.cylinder((4.2, .40, 0), (0.55, .95, 0), .006, BLACK, segments=4)
    m.cylinder((-3.9, .32, 0), (-0.5, .95, 0), .006, BLACK, segments=4)
    for side in (-1, 1):
        m.rail(-2.6, -1.0, top, side * .16)
        # Stery głębokości, wały i śruby.
        m.box(3.35, 3.75, .02, .05, side * .12 if side > 0 else -.62, .62 if side > 0 else -.12, GREY)
        m.box(-4.15, -3.75, -.16, -.13, .05 if side > 0 else -.55, .55 if side > 0 else -.05, GREY)
        m.cylinder((-3.3, -.24, side * .22), (-4.12, -.24, side * .24), .022, LIGHT, segments=8)
        for blade in range(3):
            t = blade * 2 * math.pi / 3
            m.tri((-4.12, -.24, side * .24), (-4.10, -.24 + math.sin(t) * .15, side * .24 + math.cos(t) * .15),
                  (-4.15, -.24 + math.sin(t + .6) * .15, side * .24 + math.cos(t + .6) * .15), (0.72, .55, .25))
    m.box(-4.55, -4.2, -.42, .10, -.015, .015, GREY)
    if boat_type in ("Orzeł", "Wilk"):
        m.cylinder((-1.1, top, 0), (-1.1, .50, 0), .04, GREY)
        m.cylinder((-1.1, .50, 0), (-1.42, .58, 0), .014, DARK, segments=6)
    scale = BOAT_LENGTH_M.get(boat_type, 84.0) / 84.0
    for i in range(0, len(m.data), 9):
        for n in range(3):
            m.data[i + n] *= scale
    return m.data


def deck_gun_base():
    """Nieruchomy cokół działa pokładowego."""
    mesh = Mesh()
    mesh.cylinder((0.0, 0.0, 0.0), (0.0, 0.123, 0.0), 0.156, GREY, segments=18)
    mesh.cylinder((0.0, 0.123, 0.0), (0.0, 0.171, 0.0), 0.102, DARK, segments=18)
    mesh.box(-0.055, 0.065, 0.13, 0.21, -0.10, 0.10, GREY, 0.015)
    return mesh.data


def deck_gun_barrel():
    """Obracana i podnoszona lufa działa; początek geometrii to oś łożyska."""
    mesh = Mesh()
    mesh.box(-0.075, 0.10, -0.055, 0.055, -0.09, 0.09, GREY, 0.015)
    mesh.cylinder((0.0, 0.0, 0.0), (0.523, 0.0, 0.0), 0.042, DARK, segments=12)
    mesh.cylinder((0.505, 0.0, 0.0), (0.535, 0.0, 0.0), 0.048, LIGHT, segments=14)
    return mesh.data


def deck_gun():
    """Pełna geometria dla testów i narzędzi; renderer używa oddzielnych części."""
    return deck_gun_base() + deck_gun_barrel()


def deck_gun_flash():
    """Krótki, przestrzenny błysk wylotowy działa."""
    mesh = Mesh()
    mesh.cylinder((0.53, 0.0, 0.0), (0.70, 0.0, 0.0), 0.040,
                  (0.95, 0.66, 0.22), segments=16)
    mesh.cylinder((0.53, 0.0, 0.0), (0.62, 0.0, 0.0), 0.023,
                  (1.0, 0.91, 0.62), segments=16)
    return mesh.data


def _ship_hull(mesh, length, beam, draught, freeboard, color):
    """Kadłub nawodny z wychyloną dziobnicą; zwraca wysokość pokładu."""
    rings = []
    half = length / 2
    for f, width in ((-1.0, .62), (-.92, .80), (-.7, .96), (-.3, 1.0), (.3, 1.0), (.6, .82), (.8, .52), (.93, .20), (1.0, .01)):
        rise = freeboard * (1.0 + max(0.0, f - .3) * .7 + max(0.0, -f - .7) * .25)
        w, x = beam / 2 * width, f * half
        flare = max(0.0, f - .4) * half * .10
        rings.append([(x + flare, rise, -w), (x + flare * .4, 0.0, -w * .93), (x, -draught * .7, -w * .75),
                      (x - flare, -draught, 0.0),
                      (x, -draught * .7, w * .75), (x + flare * .4, 0.0, w * .93), (x + flare, rise, w)])
    mesh.loft(rings, lambda a, b: color if max(a[1], b[1]) > 0.01 else RED, closed=False)
    stern = rings[0]
    for i in range(1, len(stern) - 1):
        mesh.tri(stern[0], stern[i], stern[i + 1], color)
    for a, b in zip(rings, rings[1:]):
        mesh.quad(a[0], b[0], b[-1], a[-1], (0.36, 0.30, 0.24))



def aircraft():
    """Dwusilnikowy samolot patrolowy; dziób wskazuje +X, skrzydła biegną w osi Z."""
    m = Mesh()
    body = (0.30, 0.34, 0.34)
    wing = (0.38, 0.42, 0.39)
    dark = (0.12, 0.15, 0.16)
    canopy = (0.10, 0.17, 0.20)

    # Kadłub z wydłużonym nosem i wyraźnym ogonem.
    m.box(-0.88, 0.82, -0.07, 0.10, -0.13, 0.13, body, 0.045)
    m.box(0.29, 0.55, 0.095, 0.205, -0.078, 0.078, canopy, 0.025)
    m.box(0.59, 0.78, 0.005, 0.075, -0.045, 0.045, body, 0.018)

    # Duże skrzydło główne, usterzenie poziome i pionowy statecznik.
    m.box(-0.34, 0.25, -0.015, 0.055, -1.82, 1.82, wing, 0.03)
    m.box(-0.80, -0.48, 0.015, 0.075, -0.57, 0.57, wing, 0.025)
    m.box(-0.82, -0.49, 0.035, 0.42, -0.065, 0.065, body, 0.018)

    # Dwie gondole silnikowe i widoczne śmigła pod skrzydłami.
    for side in (-1, 1):
        z = side * 0.72
        m.cylinder((-0.25, 0.025, z), (0.19, 0.025, z), 0.095, dark, segments=12)
        m.cylinder((0.19, 0.025, z), (0.25, 0.025, z), 0.060, body, segments=10)
        m.box(0.255, 0.285, -0.16, 0.16, z - 0.018, z + 0.018, dark, 0.004)
        m.box(0.255, 0.285, -0.018, 0.018, z - 0.16, z + 0.16, dark, 0.004)
        m.box(-0.04, 0.05, -0.12, -0.035, z - 0.12, z + 0.12, body, 0.012)

    # Antena grzbietowa i osłona dziobowa.
    m.cylinder((-0.52, 0.10, 0.0), (-0.68, 0.34, 0.0), 0.009, dark, segments=5)
    m.cylinder((0.74, 0.025, 0.0), (0.82, 0.025, 0.0), 0.045, dark, segments=10)
    return m.data

def merchant():
    """Parowiec handlowy, ok. 115 m."""
    m = Mesh()
    _ship_hull(m, 12.1, 1.65, .60, .55, (0.16, 0.17, 0.19))
    m.box(4.0, 5.6, .55, .82, -.42, .42, (0.16, 0.17, 0.19), .05)
    m.box(-5.7, -4.3, .50, .85, -.55, .55, WHITE, .02)
    # Nadbudówka z mostkiem i oknami.
    m.box(-1.3, 1.1, .55, .95, -.72, .72, WHITE)
    m.box(-.9, 1.0, .95, 1.30, -.60, .60, WHITE)
    m.box(.25, .95, 1.30, 1.62, -.78, .78, WHITE)
    m.box(.20, 1.0, 1.62, 1.67, -.80, .80, WOOD)
    for i in range(7):
        m.box(.94, .965, 1.42, 1.55, -.66 + i * .19, -.54 + i * .19, BLACK)
    for side in (-1, 1):
        for i in range(8):
            m.box(-.8 + i * .22, -.72 + i * .22, 1.08, 1.17, side * .60 - .01, side * .60 + .01, BLACK)
        # Szalupy.
        for x in (-.75, -.1):
            m.box(x, x + .5, 1.34, 1.47, side * .62 - .09, side * .62 + .09, (0.75, .60, .35), .03)
        m.rail(-4.2, -1.4, .55, side * .78)
        m.rail(1.2, 3.9, .55, side * .74)
    m.cylinder((-.35, 1.30, 0), (-.42, 2.25, 0), .23, BLACK, .21, 18)
    m.cylinder((-.375, 1.72, 0), (-.40, 1.98, 0), .235, RED, .228, 18)
    # Ładownie, maszty i bomy.
    for x in (-3.4, -2.2, 1.7, 3.0):
        m.box(x, x + .85, .55, .68, -.40, .40, (0.30, .34, .30), .03)
    for x in (-2.4, 2.75):
        m.cylinder((x, .55, 0), (x, 2.6, 0), .045, WOOD, .03)
        for direction in (-1, 1):
            m.cylinder((x, .95, 0), (x + direction * 1.05, 1.75, .12), .02, WOOD, segments=6)
    return m.data


def escort():
    """Niszczyciel eskortowy, ok. 98 m."""
    m = Mesh()
    _ship_hull(m, 10.3, 1.02, .38, .40, (0.46, 0.51, 0.54))
    m.box(1.4, 4.0, .40, .62, -.34, .34, (0.46, 0.51, 0.54), .04)
    m.box(.7, 2.0, .60, .92, -.34, .34, LIGHT, .02)
    m.box(.95, 1.8, .92, 1.22, -.30, .30, LIGHT, .02)
    m.box(1.0, 1.85, 1.22, 1.30, -.38, .38, GREY)
    for i in range(5):
        m.box(1.77, 1.80, 1.05, 1.15, -.23 + i * .10, -.17 + i * .10, BLACK)
    for x in (.25, -.95):
        m.cylinder((x, .42, 0), (x - .10, 1.28, 0), .19, GREY, .17, 16)
        m.cylinder((x - .09, 1.20, 0), (x - .11, 1.34, 0), .175, BLACK, .17, 16)
    m.cylinder((.75, .9, 0), (.62, 2.35, 0), .035, GREY, .02)
    m.cylinder((.68, 1.8, -.42), (.68, 1.8, .42), .014, GREY, segments=6)
    m.cylinder((-2.2, .42, 0), (-2.25, 1.5, 0), .025, GREY)
    m.gun(3.3, .62, size=1.15)
    m.gun(2.45, .80, size=1.15)
    m.box(2.3, 2.7, .60, .80, -.22, .22, GREY)
    m.gun(-2.9, .42, size=1.15, forward=-1)
    m.gun(-3.8, .42, size=1.15, forward=-1)
    # Aparat torpedowy oraz zrzutnie bomb głębinowych.
    for z in (-.12, 0, .12):
        m.cylinder((-1.95, .60, z), (-1.25, .60, z), .05, DARK, segments=10)
    for side in (-1, 1):
        for i in range(5):
            m.cylinder((-4.9 + i * .13, .54, side * .22 - .09), (-4.9 + i * .13, .54, side * .22 + .09), .055, DARK, segments=10)
        m.rail(-4.6, .4, .40, side * .47)
        m.box(-.55, -.10, .62, .74, side * .42 - .07, side * .42 + .07, WHITE, .02)
    return m.data


def torpedo():
    m = Mesh()
    m.cylinder((-.35, -.05, 0), (.30, -.05, 0), .035, (0.55, .58, .55))
    m.cylinder((.30, -.05, 0), (.42, -.05, 0), .035, RED, .012)
    m.quad((-.4, .01, -.05), (-.4, .01, .05), (-5.0, .01, .16), (-5.0, .01, -.16), (0.80, .90, .92))
    return m.data


def wake():
    m = Mesh()
    for z, spread, color in ((.10, .85, (.40, .62, .68)), (.05, .40, (.74, .86, .88))):
        y = .012 if spread > .5 else .02
        m.quad((-3.6, y, -z), (-3.6, y, z), (-13.0, y, spread), (-13.0, y, -spread), color)
    for side in (-1, 1):
        m.quad((4.0, .015, side * .05), (3.6, .015, side * .10), (-3.5, .015, side * 1.5), (-3.5, .015, side * 1.25), (.55, .73, .77))
    return m.data


def buoy():
    m = Mesh()
    m.cylinder((0, -.15, 0), (0, .10, 0), .22, BLACK)
    m.cylinder((0, .10, 0), (0, .75, 0), .14, WHITE, .06)
    m.cylinder((0, .75, 0), (0, .92, 0), .09, RED)
    return m.data


def splash():
    """Słup wody lub ognia o wysokości 1; skaluje go renderer."""
    m = Mesh()
    for angle in range(0, 360, 45):
        t = math.radians(angle)
        m.cylinder((math.cos(t) * .10, 0, math.sin(t) * .10), (math.cos(t) * .42, .75, math.sin(t) * .42), .15, (1, 1, 1), .02, 8)
    m.cylinder((0, 0, 0), (0, 1.0, 0), .26, (1, 1, 1), .06, 10)
    return m.data


def puff():
    m = Mesh()
    rings = [[(math.cos(p) * math.cos(t), math.sin(p), math.cos(p) * math.sin(t))
              for t in (2 * math.pi * s / 12 for s in range(12))]
             for p in (-math.pi / 2 + math.pi * r / 7 for r in range(8))]
    m.loft(rings, (1, 1, 1))
    return m.data


def port(name="Gdynia"):
    """Port za rufą okrętu: nabrzeże, pirs, magazyny i znak rozpoznawczy."""
    m = Mesh()
    stone = (0.70, .60, .44) if name == "Malta" else (0.48, .48, .46)
    walls = (0.80, .68, .48) if name == "Malta" else (0.56, .30, .23)
    roof = (0.62, .52, .40) if name == "Malta" else (0.27, .25, .25)
    land = (0.55, .49, .32) if name == "Malta" else (0.25, .36, .20)
    m.box(-34, -14, -2, .55, -115, 115, stone)
    m.box(-105, -34, -2, .75, -115, 115, land)
    # Pirs na palach, równoległy do okrętu.
    m.box(-14, 14, .38, .55, 3.6, 6.6, WOOD)
    for x in range(-13, 15, 3):
        for z in (3.7, 6.5):
            m.cylinder((x, -2, z), (x, .85, z), .12, BLACK, segments=8)
    for x in range(-12, 14, 6):
        m.cylinder((x, .55, 6.3), (x, 2.0, 6.3), .03, DARK, segments=6)
        m.box(x - .12, x + .12, 1.95, 2.08, 5.9, 6.4, (0.95, .85, .55))
    # Magazyny z dwuspadowym dachem.
    for z, depth, height in ((-92, 14, 3.2), (-70, 12, 2.6), (-48, 14, 3.4), (-27, 11, 2.8), (13, 14, 3.4), (36, 12, 2.8), (58, 14, 3.2), (84, 13, 2.6)):
        x0, x1, mid = -31, -21, -26
        m.box(x0, x1, .55, height, z, z + depth, walls)
        for x in (x0 - .4, x1 + .4):
            m.quad((x, height, z - .4), (x, height, z + depth + .4), (mid, height + 1.7, z + depth + .4), (mid, height + 1.7, z - .4), roof)
        for end in (z, z + depth):
            m.tri((x0, height, end), (x1, height, end), (mid, height + 1.7, end), walls)
        for i in range(4):
            wz = z + 1.2 + i * (depth - 2) / 4
            m.box(x1 - .02, x1 + .04, 1.5, 2.2, wz, wz + .8, (0.75, .80, .70))
    # Wzgórza w tle.
    for x, z, radius, height in ((-85, -75, 34, 13), (-95, -15, 40, 17), (-88, 45, 36, 12), (-92, 95, 30, 15)):
        rings = [[(x + math.cos(t) * radius * r, .7 + height * h * (1 + .12 * math.sin(3 * t)), z + math.sin(t) * radius * r)
                  for t in (2 * math.pi * s / 20 for s in range(20))]
                 for r, h in ((1, 0), (.75, .35), (.45, .75), (.18, .97), (.01, 1))]
        m.loft(rings, land)
    if name in ("Gdynia", "Rosyth"):
        for z in (-14, 27, 50) if name == "Gdynia" else (-14, -36, 27, 50):
            for px in (-18.5, -15.5):
                for pz in (z - 1.3, z + 1.3):
                    m.cylinder((px, .55, pz), (px, 5.5, pz), .13, (0.75, .55, .12), segments=6)
            m.box(-19, -15, 5.5, 6.9, z - 1.5, z + 1.5, (0.75, .55, .12))
            m.cylinder((-16, 6.4, z), (-9, 11.5, z), .18, (0.75, .55, .12), .08, 8)
            m.cylinder((-9, 11.5, z), (-9, 4.5, z), .025, BLACK, segments=4)
    if name == "Malta":
        # Bastion z blankami.
        m.box(-62, -40, .7, 7, -14, 22, (0.78, .66, .46), 1.0)
        for i in range(12):
            m.box(-41.6, -40.8, 7, 8, -12.5 + i * 2.8, -11 + i * 2.8, (0.78, .66, .46))
    # Latarnia na głowicy nabrzeża; najwyższa na Helu.
    height = 15.0 if name == "Hel" else 8.0
    for i in range(5):
        y0, y1 = .55 + i * height / 5, .55 + (i + 1) * height / 5
        m.cylinder((-17, y0, -20), (-17, y1, -20), 1.1 - i * .1, RED if i % 2 else WHITE, 1.0 - i * .1, 18)
    m.cylinder((-17, .55 + height, -20), (-17, 1.75 + height, -20), .5, (1.0, .92, .55), segments=12)
    m.cylinder((-17, 1.75 + height, -20), (-17, 2.6 + height, -20), .75, RED, .05, 12)
    return m.data
