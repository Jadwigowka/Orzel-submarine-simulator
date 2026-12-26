"""Pure camera projection helpers shared by rendering and headless tests."""


def project_world_point(camera, point, viewport_size):
    """Project a world-space point to pixels, or return None outside the view."""
    if camera is None:
        return None
    eye, forward, right, up, tan_x, tan_y = camera
    delta = tuple(point[i] - eye[i] for i in range(3))
    depth = sum(a * b for a, b in zip(delta, forward))
    if depth <= 0.5 or tan_x <= 0 or tan_y <= 0:
        return None
    sx = sum(a * b for a, b in zip(delta, right)) / depth / tan_x
    sy = sum(a * b for a, b in zip(delta, up)) / depth / tan_y
    if abs(sx) > 1.0 or abs(sy) > 1.0:
        return None
    width, height = viewport_size
    if width <= 0 or height <= 0:
        return None
    return (sx + 1.0) * 0.5 * width, (sy + 1.0) * 0.5 * height
