"""Logical 16:9 canvas for the 1920x1080 game window.

All existing UI coordinates remain in the original 1280x720 design space.
The camera scales that design space to the largest centred 16:9 viewport.
"""
from __future__ import annotations

import arcade
from arcade.types import LBWH

LOGICAL_WIDTH = 1280
LOGICAL_HEIGHT = 720
WINDOW_WIDTH = 1920
WINDOW_HEIGHT = 1080


def viewport_for_size(width: int, height: int) -> tuple[int, int, int, int]:
    """Return a centred 16:9 viewport in window coordinates."""
    if width <= 0 or height <= 0:
        raise ValueError("Rozmiar okna musi być dodatni.")
    scale = min(width / LOGICAL_WIDTH, height / LOGICAL_HEIGHT)
    viewport_width = max(1, min(width, round(LOGICAL_WIDTH * scale)))
    viewport_height = max(1, min(height, round(LOGICAL_HEIGHT * scale)))
    left = (width - viewport_width) // 2
    bottom = (height - viewport_height) // 2
    return left, bottom, viewport_width, viewport_height


def _configure_camera(camera, window) -> None:
    viewport = LBWH(*viewport_for_size(*window.get_size()))
    camera.viewport = viewport
    camera.projection = LBWH(0, 0, LOGICAL_WIDTH, LOGICAL_HEIGHT)
    camera.position = (LOGICAL_WIDTH / 2, LOGICAL_HEIGHT / 2)


def logical_camera(window):
    """Get the cached 2D camera used by the game's logical UI canvas."""
    camera = getattr(window, "_orzel_logical_camera", None)
    if camera is None:
        camera = arcade.Camera2D(
            viewport=LBWH(*viewport_for_size(*window.get_size())),
            position=(LOGICAL_WIDTH / 2, LOGICAL_HEIGHT / 2),
            projection=LBWH(0, 0, LOGICAL_WIDTH, LOGICAL_HEIGHT),
            window=window,
        )
        window._orzel_logical_camera = camera
    else:
        _configure_camera(camera, window)
    return camera


def use_logical_canvas(window) -> None:
    """Activate the logical canvas before drawing 2D game graphics."""
    logical_camera(window).use()


def configure_ui_manager(manager) -> None:
    """Scale Arcade UIManager widgets and their pointer hit-testing together."""
    _configure_camera(manager.camera, manager.window)


def logical_point(window, x: float, y: float) -> tuple[float, float]:
    """Convert a window mouse position into the 1280x720 UI coordinate space."""
    point = logical_camera(window).unproject((x, y))
    return float(point[0]), float(point[1])


def logical_delta(window, dx: float, dy: float) -> tuple[float, float]:
    """Convert mouse motion measured in window pixels into logical UI units."""
    _left, _bottom, viewport_width, viewport_height = viewport_for_size(*window.get_size())
    return dx * LOGICAL_WIDTH / viewport_width, dy * LOGICAL_HEIGHT / viewport_height
