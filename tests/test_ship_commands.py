import unittest

from campaign_management import ensure_campaign_data
from game_core import GameData, initialize_sonar_contacts
from torpedo_tdc import record_observation
from ship_commands import COMMANDS, STATION_COMMANDS, execute


class ShipCommandTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        self.data.captain = "Jan Grudziński"
        ensure_campaign_data(self.data)
        initialize_sonar_contacts(self.data)

    def test_station_commands_exist(self):
        for station, commands in STATION_COMMANDS.items():
            self.assertLessEqual(commands, set(COMMANDS), station)

    def test_unknown_command_is_rejected(self):
        with self.assertRaises(ValueError):
            execute(self.data, "self_destruct")

    def test_telegraph_requires_engines_and_is_limited(self):
        self.assertFalse(execute(self.data, "telegraph", 3)[0])
        self.assertEqual(self.data.speed_level, 0)
        execute(self.data, "engine_toggle")
        for _ in range(9):
            execute(self.data, "telegraph_step", 1)
        self.assertEqual(self.data.speed_level, 4)
        execute(self.data, "engine_toggle")
        self.assertEqual(self.data.speed_level, 0)

    def test_torpedo_needs_armed_tubes(self):
        target = self.data.sonar_contacts[0]
        target.update(x_nm=3.0, y_nm=0.0, detected=True, confidence=100.0)
        record_observation(self.data, target)
        execute(self.data, "target_next")
        success, message = execute(self.data, "torpedo_fire")
        self.assertFalse(success)
        self.assertIn("ZABEZPIECZONE", message)
        self.assertEqual(self.data.torpedos_in_magazine, 20)
        success, message = execute(self.data, "tubes_arm")
        self.assertFalse(success)
        self.assertIn("zalej", message.lower())
        execute(self.data, "tubes_flood_forward")
        execute(self.data, "tubes_arm")
        self.assertTrue(execute(self.data, "torpedo_fire")[0])
        self.assertEqual(self.data.torpedos_in_magazine, 19)

    def test_forward_station_can_fire_without_selected_target(self):
        self.data.selected_target_id = None
        for contact in self.data.sonar_contacts:
            contact["detected"] = False
        execute(self.data, "tubes_flood_forward")
        execute(self.data, "tubes_arm")
        success, message = execute(self.data, "torpedo_fire_forward")
        self.assertTrue(success, message)
        torpedo = self.data.active_torpedoes[-1]
        self.assertEqual(torpedo["launcher"], "DZIÓB")
        self.assertIsNone(torpedo["target_id"])
        self.assertEqual(self.data.torpedos_in_magazine, 19)

    def test_aft_launcher_fires_only_into_rear_sector(self):
        target = self.data.sonar_contacts[0]
        target.update(x_nm=-3.0, y_nm=0.0, detected=True, confidence=100.0)
        record_observation(self.data, target)
        self.data.selected_target_id = target["id"]
        execute(self.data, "tubes_flood_aft")
        execute(self.data, "tubes_arm")
        success, message = execute(self.data, "torpedo_fire_aft")
        self.assertTrue(success, message)
        self.assertEqual(self.data.active_torpedoes[-1]["launcher"], "RUFA")

    def test_aft_launcher_rejects_forward_target(self):
        target = self.data.sonar_contacts[0]
        target.update(x_nm=3.0, y_nm=0.0, detected=True, confidence=100.0)
        record_observation(self.data, target)
        self.data.selected_target_id = target["id"]
        execute(self.data, "tubes_flood_aft")
        execute(self.data, "tubes_arm")
        success, message = execute(self.data, "torpedo_fire_aft")
        self.assertFalse(success)
        self.assertIn("RUFOWYCH", message)

    def test_empty_magazine_cannot_be_armed(self):
        self.data.torpedos_in_magazine = 0
        self.assertFalse(execute(self.data, "tubes_arm")[0])

    def test_depth_order_stays_in_range(self):
        for _ in range(200):
            execute(self.data, "depth_step", 1)
        self.assertEqual(self.data.ballast_level, 100.0)
        for _ in range(200):
            execute(self.data, "depth_step", -1)
        self.assertEqual(self.data.ballast_level, 0.0)

    def test_forward_and_aft_ballast_are_independent(self):
        execute(self.data, "ballast_forward_step", 20)
        execute(self.data, "ballast_aft_step", 5)
        self.assertEqual(self.data.ballast_forward_target, 20.0)
        self.assertEqual(self.data.ballast_aft_target, 5.0)
        self.assertLess(self.data.target_trim_degrees, 0.0)
        self.assertEqual(self.data.ballast_forward, 0.0)
        self.assertEqual(self.data.ballast_aft, 0.0)

    def test_legacy_depth_step_preserves_trim(self):
        self.data.ballast_forward = 30.0
        self.data.ballast_aft = 10.0
        self.data.ballast_forward_target = 30.0
        self.data.ballast_aft_target = 10.0
        old_trim = self.data.target_trim_degrees
        execute(self.data, "depth_step", 1)
        self.assertEqual(self.data.ballast_forward_target, 30.5)
        self.assertEqual(self.data.ballast_aft_target, 10.5)
        self.assertEqual(self.data.target_trim_degrees, old_trim)
        self.assertEqual(self.data.trim_degrees, -1.6)

    def test_independent_ballast_is_clamped(self):
        execute(self.data, "ballast_forward_step", 200)
        execute(self.data, "ballast_aft_step", -200)
        self.assertEqual(self.data.ballast_forward_target, 100.0)
        self.assertEqual(self.data.ballast_aft_target, 0.0)

    def test_ballast_hold_stops_both_tanks_at_current_levels(self):
        self.data.ballast_forward = 18.0
        self.data.ballast_aft = 42.0
        self.data.ballast_forward_target = 30.0
        self.data.ballast_aft_target = 60.0
        execute(self.data, "ballast_hold")
        self.assertEqual(self.data.ballast_forward_target, 18.0)
        self.assertEqual(self.data.ballast_aft_target, 42.0)

    def test_both_ballast_targets_move_together(self):
        execute(self.data, "ballast_forward_step", 20)
        execute(self.data, "ballast_aft_step", 5)
        execute(self.data, "ballast_both_step", 2)
        self.assertEqual(self.data.ballast_forward_target, 22.0)
        self.assertEqual(self.data.ballast_aft_target, 7.0)

    def test_ballast_hydraulics_need_battery_or_surface_diesel_power(self):
        self.data.battery_percent = 0.0
        self.assertFalse(execute(self.data, "ballast_forward_step", 2)[0])
        self.data.interior_systems["engines"] = "PRACUJĄ"
        self.assertTrue(execute(self.data, "ballast_forward_step", 2)[0])
        self.data.depth = 20.0
        self.assertFalse(execute(self.data, "ballast_aft_step", 2)[0])

    def test_hydraulic_failure_blocks_normal_controls_but_not_emergency_blow(self):
        self.data.campaign_state["maintenance"]["Hydraulika"] = 0.0
        self.assertFalse(execute(self.data, "ballast_forward_step", 2)[0])
        self.assertFalse(execute(self.data, "depth_step", 1)[0])
        self.assertFalse(execute(self.data, "ballast_quick_dive")[0])
        self.data.depth = 30.0
        self.data.ballast_forward = 30.0
        self.data.ballast_aft = 20.0
        self.assertTrue(execute(self.data, "ballast_emergency_blow")[0])

    def test_quick_dive_requires_surface_and_sets_fast_mode(self):
        self.assertTrue(execute(self.data, "ballast_quick_dive")[0])
        self.assertEqual(self.data.ballast_forward_target, 100.0)
        self.assertEqual(self.data.ballast_aft_target, 100.0)
        self.assertTrue(self.data.ballast_fast_dive)
        self.data.depth = 10.0
        self.assertFalse(execute(self.data, "ballast_quick_dive")[0])

    def test_emergency_blow_requires_submerged_boat_and_air(self):
        self.data.ballast_forward = 40.0
        self.data.ballast_aft = 20.0
        self.assertFalse(execute(self.data, "ballast_emergency_blow")[0])
        self.data.depth = 30.0
        self.assertTrue(execute(self.data, "ballast_emergency_blow")[0])
        self.assertTrue(self.data.ballast_emergency_blow)
        self.assertFalse(self.data.ballast_fast_dive)
        self.assertEqual(self.data.ballast_forward_target, 0.0)
        self.assertEqual(self.data.ballast_aft_target, 0.0)

    def test_emergency_blow_rejects_empty_air_reserve(self):
        self.data.depth = 30.0
        self.data.ballast_forward = 40.0
        self.data.compressed_air_percent = 0.0
        self.assertFalse(execute(self.data, "ballast_emergency_blow")[0])

    def test_ballast_hold_cancels_fast_operations(self):
        self.data.ballast_forward = 20.0
        self.data.ballast_aft = 30.0
        self.data.ballast_fast_dive = True
        self.data.ballast_emergency_blow = True
        execute(self.data, "ballast_hold")
        self.assertFalse(self.data.ballast_fast_dive)
        self.assertFalse(self.data.ballast_emergency_blow)
    def test_autopilot_requires_route_and_engines(self):
        self.assertFalse(execute(self.data, "autopilot_toggle")[0])
        self.data.campaign_state["navigation_route"] = [{"latitude": 55.0, "longitude": 19.0, "name": "A"}]
        self.assertFalse(execute(self.data, "autopilot_toggle")[0])
        execute(self.data, "engine_toggle")
        self.assertTrue(execute(self.data, "autopilot_toggle")[0])
        self.assertTrue(self.data.autopilot)


if __name__ == "__main__":
    unittest.main()
