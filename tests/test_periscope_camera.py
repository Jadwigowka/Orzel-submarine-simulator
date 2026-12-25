import math
import unittest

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
        x, y, z = periscope_direction(90, 0, 0)
        self.assertAlmostEqual(x, 0.0, places=7)
        self.assertAlmostEqual(y, 0.0)
        self.assertAlmostEqual(z, -1.0)


if __name__ == "__main__":
    unittest.main()
