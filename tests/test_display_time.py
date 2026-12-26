import unittest

from display_layout import LOGICAL_HEIGHT, LOGICAL_WIDTH, viewport_for_size
from time_control import (
    MAX_SIMULATION_SECONDS_PER_FRAME,
    TIME_SCALES,
    next_time_scale,
    simulation_budget,
)


class DisplayLayoutTests(unittest.TestCase):
    def test_full_hd_uses_the_entire_window(self):
        self.assertEqual(viewport_for_size(1920, 1080), (0, 0, 1920, 1080))

    def test_smaller_16_by_9_window_keeps_the_same_canvas_ratio(self):
        self.assertEqual(viewport_for_size(1280, 720), (0, 0, 1280, 720))
        left, bottom, width, height = viewport_for_size(1366, 800)
        self.assertEqual((left, bottom), (0, 16))
        self.assertLessEqual(abs(width / height - LOGICAL_WIDTH / LOGICAL_HEIGHT), 0.002)

    def test_invalid_window_size_is_rejected(self):
        with self.assertRaises(ValueError):
            viewport_for_size(0, 720)


class TimeControlTests(unittest.TestCase):
    def test_acceleration_cycles_through_all_multipliers(self):
        current = 1
        values = []
        for _ in TIME_SCALES:
            current = next_time_scale(current)
            values.append(current)
        self.assertEqual(values, [5, 20, 60, 120, 240, 360, 720, 1440, 1])

    def test_unknown_multiplier_resets_to_real_time(self):
        self.assertEqual(next_time_scale(999), 1)

    def test_simulation_budget_caps_catch_up_without_discarding_backlog(self):
        self.assertEqual(simulation_budget(20.0), 20.0)
        self.assertEqual(simulation_budget(1000.0), MAX_SIMULATION_SECONDS_PER_FRAME)
        self.assertEqual(simulation_budget(-1.0), 0.0)


if __name__ == "__main__":
    unittest.main()
