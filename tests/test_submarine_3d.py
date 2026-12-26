import unittest
from types import SimpleNamespace

from submarine_3d import Submarine3DRenderer


class Submarine3DProjectionTests(unittest.TestCase):
    def setUp(self):
        self.renderer = Submarine3DRenderer.__new__(Submarine3DRenderer)
        self.renderer.window = SimpleNamespace(get_size=lambda: (1280, 720))
        # Kamera patrzy wzdłuż dodatniej osi X; prawa strona ekranu to +Z.
        self.renderer.camera = (
            (0.0, 0.0, 0.0),
            (1.0, 0.0, 0.0),
            (0.0, 0.0, 1.0),
            (0.0, 1.0, 0.0),
            1.0,
            1.0,
        )

    def test_point_in_front_of_camera_projects_to_screen_center(self):
        point = self.renderer.project(1.0, 0.0, height=0.0)
        self.assertIsNotNone(point)
        self.assertAlmostEqual(point[0], 640.0)
        self.assertAlmostEqual(point[1], 360.0)

    def test_point_behind_camera_is_not_visible(self):
        self.assertIsNone(self.renderer.project(-1.0, 0.0))

    def test_point_far_outside_horizontal_field_of_view_is_not_visible(self):
        self.assertIsNone(self.renderer.project(1.0, 1.0))

    def test_projection_preserves_vertical_position(self):
        point = self.renderer.project(1.0, 0.0, height=0.5)
        self.assertIsNotNone(point)
        self.assertLess(point[1], 360.0)


if __name__ == "__main__":
    unittest.main()
