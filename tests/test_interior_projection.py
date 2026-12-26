import unittest

from interior_projection import project_world_point


class WorldProjectionTests(unittest.TestCase):
    def setUp(self):
        self.camera_position = (0.0, 0.0, 0.0)
        self.forward = (1.0, 0.0, 0.0)
        self.up = (0.0, 1.0, 0.0)
        self.aspect = 16.0 / 9.0
        self.fov = 90.0
        self.width = 1280
        self.height = 720

    def project(self, point):
        return project_world_point(
            point, self.camera_position, self.forward, self.up,
            self.aspect, self.fov, self.width, self.height,
        )

    def test_point_ahead_projects_to_screen_center(self):
        self.assertAlmostEqual(self.project((10.0, 0.0, 0.0))[0], 640.0)
        self.assertAlmostEqual(self.project((10.0, 0.0, 0.0))[1], 360.0)

    def test_point_to_the_right_projects_to_the_right(self):
        x, _y = self.project((10.0, 0.0, 2.0))
        self.assertGreater(x, self.width / 2)

    def test_point_behind_camera_is_not_projected(self):
        self.assertIsNone(self.project((-1.0, 0.0, 0.0)))

    def test_degenerate_camera_basis_is_rejected(self):
        self.assertIsNone(project_world_point(
            (10.0, 0.0, 0.0), self.camera_position,
            self.forward, self.forward, self.aspect, self.fov,
            self.width, self.height,
        ))


if __name__ == "__main__":
    unittest.main()
