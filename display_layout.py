"""Logical 16:9 canvas for the 1920x1080 game window.

All existing UI coordinates remain in the original 1280x720 design space.
The camera and UI render surfaces scale that design space to a centred 16:9
viewport, including pointer hit-testing and Arcade GUI widgets.

Arcade imports are deferred until a real window is created. This keeps the
pure simulation tests compatible with their headless Arcade test stub.
"""
from __future__ import annotations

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


def _display_scale(window) -> float:
    return viewport_for_size(*window.get_size())[2] / LOGICAL_WIDTH


def _lbwh(left, bottom, width, height):
    from arcade.types import LBWH
    return LBWH(left, bottom, width, height)


def _configure_camera(camera, window) -> None:
    camera.viewport = _lbwh(*viewport_for_size(*window.get_size()))
    camera.projection = _lbwh(0, 0, LOGICAL_WIDTH, LOGICAL_HEIGHT)
    camera.position = (LOGICAL_WIDTH / 2, LOGICAL_HEIGHT / 2)


def ScaledUIManager(window=None):
    """Create a UIManager with logical-size surfaces and Full HD scaling."""
    import arcade

    class _ScaledUIManager(arcade.gui.UIManager):
        def __init__(self, window=None):
            super().__init__(window=window)
            self._fit_display()

        def _get_surface(self, layer: int):
            if layer not in self._surfaces:
                surface = arcade.gui.Surface(
                    size=(LOGICAL_WIDTH, LOGICAL_HEIGHT),
                    pixel_ratio=_display_scale(self.window) * self.window.get_pixel_ratio(),
                )
                surface._pixelated = self._pixelated
                self._surfaces[layer] = surface
            return self._surfaces[layer]

        def _fit_display(self) -> None:
            _configure_camera(self.camera, self.window)
            ratio = _display_scale(self.window) * self.window.get_pixel_ratio()
            for surface in self._surfaces.values():
                surface.resize(size=(LOGICAL_WIDTH, LOGICAL_HEIGHT), pixel_ratio=ratio)

        def on_resize(self, width, height):
            super().on_resize(width, height)
            self._fit_display()

    return _ScaledUIManager(window=window)


def configure_ui_manager(manager) -> None:
    """Refresh the scaled UI camera and render surfaces for the current window."""
    fit_display = getattr(manager, "_fit_display", None)
    if fit_display is not None:
        fit_display()
    else:
        _configure_camera(manager.camera, manager.window)


def logical_camera(window):
    """Get the cached 2D camera used by the game's logical UI canvas."""
    import arcade

    camera = getattr(window, "_orzel_logical_camera", None)
    if camera is None:
        camera = arcade.Camera2D(
            viewport=_lbwh(*viewport_for_size(*window.get_size())),
            position=(LOGICAL_WIDTH / 2, LOGICAL_HEIGHT / 2),
            projection=_lbwh(0, 0, LOGICAL_WIDTH, LOGICAL_HEIGHT),
            window=window,
        )
        window._orzel_logical_camera = camera
    else:
        _configure_camera(camera, window)
    return camera


def use_logical_canvas(window) -> None:
    """Activate the logical canvas before drawing 2D game graphics."""
    logical_camera(window).use()


def logical_point(window, x: float, y: float) -> tuple[float, float]:
    """Convert a window mouse position into the 1280x720 UI coordinate space."""
    point = logical_camera(window).unproject((x, y))
    return float(point[0]), float(point[1])


def logical_delta(window, dx: float, dy: float) -> tuple[float, float]:
    """Convert mouse motion measured in window pixels into logical UI units."""
    _left, _bottom, viewport_width, viewport_height = viewport_for_size(*window.get_size())
    return dx * LOGICAL_WIDTH / viewport_width, dy * LOGICAL_HEIGHT / viewport_height
