import math
import unittest

from combat_ai import advance_enemies, detection_range, is_hunted, mission_status, service_in_port
from game_core import (GameData, autopilot_goal, advance_navigation, advance_sonar, advance_systems, advance_torpedoes,
                       current_max_speed, fire_torpedo, initialize_sonar_contacts, set_engine_state)
from save_system import from_dict, to_dict


class CombatTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        initialize_sonar_contacts(self.data)
        self.data.position_x_nm = 10.0
        self.escort = self.data.sonar_contacts[1]
        self.escort.update(x_nm=13.0, y_nm=0.0)

    def run_enemies(self, seconds, step=0.5):
        for _ in range(int(seconds / step)):
            advance_sonar(self.data, step)
            advance_enemies(self.data, step)

    def test_escort_hunts_and_damages_surfaced_boat(self):
        self.run_enemies(600)
        self.assertTrue(is_hunted(self.data))
        self.assertLess(self.data.hull_integrity, 100)
        self.assertTrue(self.data.combat_events)

    def test_quiet_submerged_boat_is_not_detected(self):
        self.data.depth = 40
        self.run_enemies(60)
        self.assertFalse(is_hunted(self.data))
        self.assertEqual(self.data.hull_integrity, 100)

    def test_depth_charges_hit_submerged_boat(self):
        self.data.depth = 40
        self.escort.update(x_nm=10.05)
        advance_enemies(self.data, 0.5)
        self.assertEqual(self.data.combat_events[0]["kind"], "DEPTH_CHARGE")
        self.assertLess(self.data.hull_integrity, 100)

    def test_port_is_safe(self):
        self.data.position_x_nm = 0.0
        self.assertEqual(detection_range(self.data), 0.0)

    def test_torpedo_leads_moving_target(self):
        target = self.data.sonar_contacts[0]
        target.update(x_nm=13.0, y_nm=0.0, course=90.0, speed=10.0, detected=True)
        self.data.selected_target_id = target["id"]
        self.assertTrue(fire_torpedo(self.data))
        money = self.data.money
        for _ in range(1200):
            advance_sonar(self.data, 0.5)
            advance_torpedoes(self.data, 0.5)
        self.assertTrue(target["sunk"])
        self.assertGreater(self.data.money, money)

    def test_mission_is_won_only_after_returning(self):
        self.assertEqual(mission_status(self.data), "ACTIVE")
        for contact in self.data.sonar_contacts:
            contact["sunk"] = contact["kind"] == "MERCHANT"
        self.assertEqual(mission_status(self.data), "ACTIVE")
        self.data.position_x_nm = 0.2
        self.assertEqual(mission_status(self.data), "WON")
        self.data.hull_integrity = 0
        self.assertEqual(mission_status(self.data), "LOST")

    def test_port_service_requires_port_and_charges_money(self):
        self.data.hull_integrity = 60
        self.data.torpedos_in_magazine = 15
        self.assertFalse(service_in_port(self.data))
        self.data.position_x_nm = 0.2
        self.assertTrue(service_in_port(self.data))
        self.assertEqual((self.data.hull_integrity, self.data.torpedos_in_magazine), (100, 20))
        self.assertEqual(self.data.money, 4000 - 40 * 10 - 5 * 100)

    def test_ballast_holds_depth(self):
        self.data.ballast_level = 20
        for _ in range(120):
            advance_systems(self.data, 1.0)
        self.assertAlmostEqual(self.data.depth, 40)
        self.assertEqual(self.data.hull_integrity, 100)
        self.assertEqual(current_max_speed(self.data), 9)

    def test_quay_stops_the_boat(self):
        self.data.position_x_nm = 0.0
        set_engine_state(self.data, True)
        for _ in range(600):
            advance_navigation(self.data, 1.0, throttle_input=-1)
        self.assertGreater(self.data.position_x_nm, -0.07)
        self.assertEqual(self.data.speed_level, 0)

    def test_autopilot_goes_around_the_port(self):
        self.data.position_x_nm, self.data.position_y_nm = -3.0, 0.1
        self.data.waypoint_x_nm, self.data.waypoint_y_nm = 0.1, 0.05
        self.data.speed_level = 4
        set_engine_state(self.data, True)
        self.data.speed_level = 4
        for _ in range(4000):
            goal_x, goal_y = autopilot_goal(self.data)
            desired = math.degrees(math.atan2(self.data.position_y_nm - goal_y, goal_x - self.data.position_x_nm))
            error = (desired - self.data.heading_degrees + 180) % 360 - 180
            advance_navigation(self.data, 0.25, 1, (error > 2) - (error < -2))
            if math.hypot(self.data.position_x_nm - 0.1, self.data.position_y_nm - 0.05) < 0.25:
                return
        self.fail("autopilot nie dotarł do portu")

    def test_enemy_state_survives_save(self):
        self.run_enemies(30)
        restored = from_dict(to_dict(self.data))
        self.assertEqual(restored.sonar_contacts[1]["alert_seconds"], self.escort["alert_seconds"])


if __name__ == "__main__":
    unittest.main()
