"""Projekcja elementów wnętrza 3D na współrzędne interfejsu 2D.

Moduł nie importuje Arcade, dzięki czemu geometrię projekcji testuje się
w zwykłych testach jednostkowych bez kontekstu graficznego.
"""
import math


def project_world_point(point, camera_position, forward, camera_up, aspect, fov, width, height):
    """Rzutuje punkt 3D na piksele ekranu według parametrów kamery perspektywicznej."""
    if width <= 0 or height <= 0 or aspect <= 0 or not 0.0 < fov < 180.0:
        return None
    relative = tuple(point[i] - camera_position[i] for i in range(3))
    depth = sum(relative[i] * forward[i] for i in range(3))
    if depth <= 0.05:
        return None

    right = (
        forward[1] * camera_up[2] - forward[2] * camera_up[1],
        forward[2] * camera_up[0] - forward[0] * camera_up[2],
        forward[0] * camera_up[1] - forward[1] * camera_up[0],
    )
    right_length = math.sqrt(sum(value * value for value in right))
    if right_length <= 1e-9:
        return None
    right = tuple(value / right_length for value in right)
    up = (
        right[1] * forward[2] - right[2] * forward[1],
        right[2] * forward[0] - right[0] * forward[2],
        right[0] * forward[1] - right[1] * forward[0],
    )
    tan_half = math.tan(math.radians(fov) / 2.0)
    nx = sum(relative[i] * right[i] for i in range(3)) / (depth * tan_half * aspect)
    ny = sum(relative[i] * up[i] for i in range(3)) / (depth * tan_half)
    if abs(nx) > 1.35 or abs(ny) > 1.35:
        return None
    return ((nx + 1.0) * 0.5 * width, (ny + 1.0) * 0.5 * height)
