"""Czysta geometria symboli mapy taktycznej, bez zależności od Arcade."""
import math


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


def visible_chart_contacts(contacts):
    """Filtruj ruch na mapie: własne/przyjazne oraz wykryte, bez zatopionych."""
    visible = []
    for contact in contacts if isinstance(contacts, (list, tuple)) else ():
        if not isinstance(contact, dict) or contact.get("sunk"):
            continue
        faction = str(contact.get("faction", "")).upper()
        friendly = bool(contact.get("friendly")) or faction in {"ALLIED", "FRIENDLY"}
        if friendly or bool(contact.get("detected")):
            visible.append(contact)
    return tuple(visible)

