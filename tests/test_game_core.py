import unittest

from game_core import GameData, SHIPS, advance_navigation, set_engine_state


class ShipDataTests(unittest.TestCase):
    def test_all_selectable_ships_have_valid_stats(self):
        for key, spec in SHIPS.items():
            with self.subTest(ship=key):
                data = GameData()
                data.set_boat(key)
                self.assertEqual(data.boat, spec.name)
                self.assertEqual(data.torpedo_launchers, data.front_torpedo_launchers + data.back_torpedo_launchers)
                self.assertEqual(data.torpedo_launchers, spec.total_launchers)
                self.assertEqual(data.max_torpedo_in_magazine, spec.torpedo_capacity)
                self.assertEqual(len(data.speed), 4)
                self.assertTrue(all(value > 0 for value in data.speed))

    def test_unknown_ship_is_rejected(self):
        with self.assertRaises(ValueError):
            GameData().set_boat("unknown")

    def test_selecting_new_ship_resets_incompatible_historical_commander(self):
        data = GameData()
        data.captain = "Jan Grudziński"
        data.set_boat("wilk")
        self.assertIsNone(data.captain)

    def test_selecting_same_ship_keeps_compatible_commander(self):
        data = GameData()
        data.captain = "Jan Grudziński"
        data.set_boat("orzel")
        self.assertEqual(data.captain, "Jan Grudziński")


class NavigationTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")

    def test_engines_start_with_safe_low_speed(self):
        set_engine_state(self.data, True)
        self.assertEqual(self.data.interior_systems["engines"], "PRACUJĄ")
        self.assertEqual(self.data.speed_level, 1)

    def test_engines_stop_and_reset_throttle(self):
        self.data.speed_level = 4
        set_engine_state(self.data, False)
        self.assertEqual(self.data.interior_systems["engines"], "ZATRZYMANE")
        self.assertEqual(self.data.speed_level, 0)

    def test_movement_requires_running_engines(self):
        advance_navigation(self.data, 10, throttle_input=1)
        self.assertEqual((self.data.position_x_nm, self.data.position_y_nm), (0.0, 0.0))

    def test_forward_movement_changes_position(self):
        set_engine_state(self.data, True)
        self.data.speed_level = 4
        advance_navigation(self.data, 60, throttle_input=1)
        self.assertAlmostEqual(self.data.position_x_nm, 20 / 60)
        self.assertAlmostEqual(self.data.position_y_nm, 0.0)

    def test_turn_changes_heading(self):
        set_engine_state(self.data, True)
        advance_navigation(self.data, 1, turn_input=1)
        self.assertGreater(self.data.heading_degrees, 0)

    def test_new_campaign_has_no_waypoint_or_autopilot(self):
        self.assertIsNone(self.data.waypoint_x_nm)
        self.assertIsNone(self.data.waypoint_y_nm)
        self.assertFalse(self.data.autopilot)

    def test_invalid_time_is_rejected(self):
        with self.assertRaises(ValueError):
            advance_navigation(self.data, -1)

    def test_invalid_input_is_rejected(self):
        with self.assertRaises(ValueError):
            advance_navigation(self.data, 1, throttle_input=2)


if __name__ == "__main__":
    unittest.main()
