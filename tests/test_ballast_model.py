import math
import unittest

from ballast_model import (adjust_tank, adjust_tank_target, advance_tanks, end_depths,
                            mean_ballast, mean_target_ballast, target_depth,
                            target_trim_degrees, trim_degrees)
from game_core import GameData


class BallastModelTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")

    def test_reset_tanks_clears_actual_levels_and_targets(self):
        self.data.ballast_forward = 20.0
        self.data.ballast_aft = 60.0
        self.data.ballast_forward_target = 30.0
        self.data.ballast_aft_target = 70.0
        self.data.compressed_air_percent = 15.0
        self.data.ballast_fast_dive = True
        self.data.ballast_emergency_blow = False
        from ballast_model import reset_tanks
        reset_tanks(self.data)
        self.assertEqual(self.data.ballast_forward, 0.0)
        self.assertEqual(self.data.ballast_aft, 0.0)
        self.assertEqual(self.data.ballast_forward_target, 0.0)
        self.assertEqual(self.data.ballast_aft_target, 0.0)
        self.assertEqual(self.data.compressed_air_percent, 100.0)
        self.assertFalse(self.data.ballast_fast_dive)
        self.assertFalse(self.data.ballast_emergency_blow)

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

    def test_target_changes_before_actual_level(self):
        adjust_tank_target(self.data, "forward", 40)
        self.assertEqual(self.data.ballast_forward_target, 40.0)
        self.assertEqual(self.data.ballast_forward, 0.0)

    def test_tanks_fill_gradually_without_overshooting(self):
        adjust_tank_target(self.data, "forward", 40)
        advance_tanks(self.data, 20)
        self.assertEqual(self.data.ballast_forward, 10.0)
        advance_tanks(self.data, 1000)
        self.assertEqual(self.data.ballast_forward, 40.0)

    def test_tanks_drain_gradually(self):
        self.data.ballast_aft = 60.0
        self.data.ballast_aft_target = 0.0
        advance_tanks(self.data, 20)
        self.assertEqual(self.data.ballast_aft, 50.0)

    def test_quick_dive_uses_separate_faster_fill_rate(self):
        self.data.ballast_forward_target = 100.0
        self.data.ballast_aft_target = 100.0
        self.data.ballast_fast_dive = True
        advance_tanks(self.data, 10.0)
        self.assertEqual(self.data.ballast_forward, 20.0)
        self.assertEqual(self.data.ballast_aft, 20.0)
        self.assertTrue(self.data.ballast_fast_dive)
        advance_tanks(self.data, 40.0)
        self.assertEqual(self.data.ballast_forward, 100.0)
        self.assertEqual(self.data.ballast_aft, 100.0)
        self.assertFalse(self.data.ballast_fast_dive)

    def test_emergency_blow_drains_both_tanks_and_consumes_air(self):
        self.data.ballast_forward = 50.0
        self.data.ballast_aft = 25.0
        self.data.ballast_emergency_blow = True
        advance_tanks(self.data, 5.0)
        self.assertEqual(self.data.ballast_forward, 30.0)
        self.assertEqual(self.data.ballast_aft, 5.0)
        self.assertEqual(self.data.compressed_air_percent, 90.0)
        self.assertTrue(self.data.ballast_emergency_blow)

    def test_emergency_blow_stops_when_air_reserve_is_empty(self):
        self.data.ballast_forward = 50.0
        self.data.ballast_aft = 50.0
        self.data.compressed_air_percent = 1.0
        self.data.ballast_emergency_blow = True
        advance_tanks(self.data, 10.0)
        self.assertEqual(self.data.ballast_forward, 48.0)
        self.assertEqual(self.data.ballast_aft, 48.0)
        self.assertEqual(self.data.compressed_air_percent, 0.0)
        self.assertFalse(self.data.ballast_emergency_blow)
        self.assertEqual(self.data.ballast_forward_target, self.data.ballast_forward)
        self.assertEqual(self.data.ballast_aft_target, self.data.ballast_aft)

    def test_target_trim_is_separate_from_actual_trim(self):
        self.data.ballast_forward_target = 80.0
        self.data.ballast_aft_target = 30.0
        self.assertEqual(trim_degrees(self.data), 0.0)
        self.assertEqual(target_trim_degrees(self.data), -4.0)
        self.assertEqual(mean_target_ballast(self.data), 55.0)

    def test_invalid_tank_is_rejected(self):
        with self.assertRaises(ValueError):
            adjust_tank(self.data, "center", 1)

    def test_non_finite_values_are_rejected(self):
        with self.assertRaises(ValueError):
            adjust_tank(self.data, "forward", math.inf)
        with self.assertRaises(ValueError):
            advance_tanks(self.data, math.nan)

    def test_trim_end_depths_are_bounded(self):
        self.data.depth = 30.0
        self.data.ballast_forward = 100.0
        self.data.ballast_aft = 0.0
        bow, stern = end_depths(self.data)
        self.assertEqual((bow, stern), (34.0, 26.0))


if __name__ == "__main__":
    unittest.main()
