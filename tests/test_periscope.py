import unittest

from game_core import GameData
from periscope import PeriscopeView, can_use_periscope


class PeriscopeTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        self.data.interior_systems["periscope"] = "PODNIESIONY"

    def test_periscope_requires_raised_column(self):
        self.data.interior_systems["periscope"] = "SCHOWANY"
        self.assertFalse(can_use_periscope(self.data))

    def test_periscope_is_available_at_surface_and_periscope_depth(self):
        self.data.depth = 0
        self.assertTrue(can_use_periscope(self.data))
        self.data.depth = 12
        self.assertTrue(can_use_periscope(self.data))

    def test_periscope_is_unavailable_below_operating_depth(self):
        self.data.depth = 12.01
        self.assertFalse(can_use_periscope(self.data))

    def test_periscope_rejects_invalid_depth(self):
        self.data.depth = float("nan")
        self.assertFalse(can_use_periscope(self.data))

    def test_mouse_rotation_wraps_yaw_and_clamps_pitch(self):
        view = PeriscopeView()
        view.rotate(5000, 1000)
        self.assertGreaterEqual(view.yaw_degrees, -180)
        self.assertLess(view.yaw_degrees, 180)
        self.assertEqual(view.pitch_degrees, 35)
        view.rotate(0, -1000)
        self.assertEqual(view.pitch_degrees, -20)

    def test_zoom_is_clamped(self):
        view = PeriscopeView()
        view.zoom(100)
        self.assertEqual(view.fov_degrees, 6)
        view.zoom(-100)
        self.assertEqual(view.fov_degrees, 28)

    def test_reset_restores_default_optics(self):
        view = PeriscopeView()
        view.rotate(50, 20)
        view.zoom(4)
        view.reset()
        self.assertEqual((view.yaw_degrees, view.pitch_degrees, view.fov_degrees), (0, 0, 18))


if __name__ == "__main__":
    unittest.main()
