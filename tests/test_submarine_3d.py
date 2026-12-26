import unittest

from camera_projection import project_world_point


class CameraProjectionTests(unittest.TestCase):
    def setUp(self):
        # Camera faces +X; screen-right is +Z and screen-up is +Y.
        self.camera = (
            (0.0, 0.0, 0.0),
            (1.0, 0.0, 0.0),
            (0.0, 0.0, 1.0),
            (0.0, 1.0, 0.0),
            1.0,
            1.0,
        )
        self.viewport = (1280, 720)

    def test_point_in_front_of_camera_projects_to_screen_center(self):
        point = project_world_point(self.camera, (100.0, 0.0, 0.0), self.viewport)
        self.assertIsNotNone(point)
        self.assertAlmostEqual(point[0], 640.0)
        self.assertAlmostEqual(point[1], 360.0)

    def test_point_behind_camera_is_not_visible(self):
        self.assertIsNone(project_world_point(self.camera, (-100.0, 0.0, 0.0), self.viewport))

    def test_point_outside_horizontal_field_of_view_is_not_visible(self):
        self.assertIsNone(project_world_point(self.camera, (100.0, 0.0, 200.0), self.viewport))

    def test_projection_preserves_vertical_position(self):
        point = project_world_point(self.camera, (100.0, 10.0, 0.0), self.viewport)
        self.assertIsNotNone(point)
        self.assertGreater(point[1], 360.0)

    def test_invalid_viewport_is_rejected(self):
        self.assertIsNone(project_world_point(self.camera, (100.0, 0.0, 0.0), (0, 720)))


if __name__ == "__main__":
    unittest.main()
