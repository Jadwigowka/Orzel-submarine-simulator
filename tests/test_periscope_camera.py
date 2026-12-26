import math
import unittest
from unittest.mock import patch

from periscope import periscope_direction


class PeriscopeCameraTests(unittest.TestCase):
    def test_zero_heading_looks_along_submarine_forward_axis(self):
        x, y, z = periscope_direction(0, 0, 0)
        self.assertAlmostEqual(x, 1.0)
        self.assertAlmostEqual(y, 0.0)
        self.assertAlmostEqual(z, 0.0)

    def test_relative_yaw_rotates_optics(self):
        x, y, z = periscope_direction(0, 90, 0)
        self.assertAlmostEqual(x, 0.0, places=7)
        self.assertAlmostEqual(y, 0.0)
        self.assertAlmostEqual(z, 1.0)

    def test_pitch_changes_vertical_direction(self):
        x, y, z = periscope_direction(0, 0, 30)
        self.assertGreater(y, 0.0)
        self.assertAlmostEqual(math.sqrt(x*x + y*y + z*z), 1.0)

    def test_heading_rotates_camera_with_submarine(self):
        # Scena ma +Z na południe, a kurs świata 90 stopni to też południe.
        x, y, z = periscope_direction(90, 0, 0)
        self.assertAlmostEqual(x, 0.0, places=7)
        self.assertAlmostEqual(y, 0.0)
        self.assertAlmostEqual(z, 1.0)

    def test_optics_point_where_the_submarine_sails(self):
        from game_core import GameData, advance_navigation, set_engine_state
        for heading in (0, 45, 90, 200, 300):
            with self.subTest(heading=heading):
                data = GameData()
                data.set_boat("orzel")
                set_engine_state(data, True)
                data.speed_level, data.heading_degrees = 4, float(heading)
                with patch("game_core.is_sea", return_value=True):
                    advance_navigation(data, 360, 1)
                length = math.hypot(data.position_x_nm, data.position_y_nm)
                x, _, z = periscope_direction(heading, 0, 0)
                self.assertAlmostEqual(x, data.position_x_nm / length)
                self.assertAlmostEqual(z, -data.position_y_nm / length)


if __name__ == "__main__":
    unittest.main()
