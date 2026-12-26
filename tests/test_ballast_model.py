import math
import unittest

from ballast_model import adjust_tank, end_depths, mean_ballast, target_depth, trim_degrees
from game_core import GameData


class BallastModelTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")

    def test_equal_tanks_have_zero_trim(self):
        self.data.ballast_forward = 35.0
        self.data.ballast_aft = 35.0
        self.assertEqual(trim_degrees(self.data), 0.0)

    def test_aft_tank_increases_stern_down_trim(self):
        self.data.ballast_forward = 20.0
        self.data.ballast_aft = 70.0
        self.assertEqual(trim_degrees(self.data), 4.0)

    def test_forward_tank_increases_bow_down_trim(self):
        self.data.ballast_forward = 80.0
        self.data.ballast_aft = 30.0
        self.assertEqual(trim_degrees(self.data), -4.0)

    def test_mean_ballast_controls_target_depth(self):
        self.data.ballast_forward = 20.0
        self.data.ballast_aft = 60.0
        self.assertEqual(mean_ballast(self.data), 40.0)
        self.assertEqual(target_depth(self.data), 80.0)

    def test_tank_adjustment_is_independent_and_clamped(self):
        adjust_tank(self.data, "forward", 120)
        adjust_tank(self.data, "aft", 25)
        self.assertEqual(self.data.ballast_forward, 100.0)
        self.assertEqual(self.data.ballast_aft, 25.0)

    def test_invalid_tank_is_rejected(self):
        with self.assertRaises(ValueError):
            adjust_tank(self.data, "center", 1)

    def test_non_finite_values_are_rejected(self):
        with self.assertRaises(ValueError):
            adjust_tank(self.data, "forward", math.inf)

    def test_trim_end_depths_are_bounded(self):
        self.data.depth = 30.0
        self.data.ballast_forward = 100.0
        self.data.ballast_aft = 0.0
        bow, stern = end_depths(self.data)
        self.assertEqual((bow, stern), (34.0, 26.0))


if __name__ == "__main__":
    unittest.main()
