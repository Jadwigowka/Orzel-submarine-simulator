import math
import unittest
from unittest.mock import patch

from combat_ai import advance_enemies, detection_range, is_hunted, log_combat_event, mission_status, service_in_port
from game_core import (GameData, autopilot_goal, advance_navigation, advance_sonar, advance_systems, advance_torpedoes,
                       current_max_speed, fire_deck_gun, fire_torpedo, initialize_sonar_contacts, set_engine_state)
from mine_warfare import advance_minefields
from save_system import from_dict, to_dict
from world_map import PORTS, advance_position, ensure_world_position, is_sea, keep_contacts_at_sea, local_to_world
from torpedo_tdc import record_observation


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

    def test_scapa_flow_safe_zone_protects_after_departing_gdynia(self):
        self.data.position_x_nm = 20.0
        self.data.position_y_nm = 20.0
        self.data.world_latitude, self.data.world_longitude = advance_position(
            *PORTS["Scapa Flow"][:2], 90.0, 1.0
        )
        self.assertEqual(detection_range(self.data), 0.0)

    def test_torpedo_leads_moving_target(self):
        target = self.data.sonar_contacts[0]
        target.update(x_nm=13.0, y_nm=0.0, course=90.0, speed=10.0, detected=True, confidence=100.0)
        self.data.active_ping_timer = 8.0
        # Dwie rzeczywiste obserwacje pozwalają wyestymować ruch bez odczytu
        # ukrytego kursu i prędkości celu przez TDC.
        advance_sonar(self.data, 1.0)
        advance_sonar(self.data, 1.0)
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

    def test_reverse_gear_moves_the_submarine_astern(self):
        self.data.world_latitude = 0.0
        self.data.world_longitude = 0.0
        self.data.position_x_nm = 10.0
        self.data.position_y_nm = 0.0
        self.data.heading_degrees = 0.0
        set_engine_state(self.data, True)
        self.data.speed_level = 2
        self.data.reverse_gear = True
        before = self.data.position_x_nm
        advance_navigation(self.data, 60.0, throttle_input=1)
        self.assertLess(self.data.position_x_nm, before)

    def test_shore_collision_stops_the_player_before_crossing_land(self):
        self.data.world_latitude = 0.0
        self.data.world_longitude = 0.0
        self.data.position_x_nm = 10.0
        set_engine_state(self.data, True)
        self.data.speed_level = 2
        before = (self.data.position_x_nm, self.data.position_y_nm)
        with patch("game_core.is_sea", return_value=False):
            advance_navigation(self.data, 10.0, throttle_input=1)
        self.assertEqual((self.data.position_x_nm, self.data.position_y_nm), before)
        self.assertEqual(self.data.speed_level, 0)
        self.assertIn("BRZEGOWA", self.data.last_system_warning)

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

    def test_torpedo_hits_the_side_of_a_long_hull(self):
        target = self.data.sonar_contacts[0]
        self.data.sonar_contacts[1:] = []
        # Rufa 50 m od toru torpedy, ale kadłub (110 m) go przecina.
        target.update(x_nm=11.0, y_nm=50 / 1852, course=90.0, speed=0.0, detected=True)
        self.data.active_torpedoes = [self.torpedo()]
        advance_torpedoes(self.data, 200)
        self.assertTrue(target["sunk"])

    def torpedo(self):
        return {"x_nm": 10.0, "y_nm": 0.0, "course": 0.0, "speed": 30.0, "remaining_seconds": 400.0,
                "target_id": "C-03", "launcher": "DZIOBOWA"}

    def test_torpedo_hits_the_first_ship_in_its_way_even_if_not_selected(self):
        first, second = self.data.sonar_contacts[0], self.data.sonar_contacts[2]
        self.data.sonar_contacts[:] = [second, first]
        first.update(x_nm=11.0, y_nm=0.0, course=90.0, speed=0.0)
        second.update(x_nm=11.5, y_nm=0.0, course=90.0, speed=0.0)
        self.data.active_torpedoes = [self.torpedo()]
        advance_torpedoes(self.data, 200)
        self.assertTrue(first["sunk"])
        self.assertFalse(second["sunk"])
        self.assertEqual(self.data.active_torpedoes, [])

    def test_every_weapon_gives_the_same_reward_and_clears_the_target(self):
        def gun(target):
            target.update(x_nm=11.0, y_nm=0.0, detected=True)
            for _ in range(4):
                self.data.gun_cooldown = 0
                self.assertTrue(fire_deck_gun(self.data))

        def mine(target):
            self.data.campaign_state["minefields"] = [
                {"x_nm": 20.0, "y_nm": 0.0, "armed": True, "triggered": False, "age_seconds": 9.0}]
            target.update(x_nm=20.0, y_nm=0.1)
            advance_minefields(self.data, 1.0)

        self.data.gun_ammo = 30
        for weapon, index in ((gun, 0), (mine, 2)):
            with self.subTest(weapon=weapon.__name__):
                target, money = self.data.sonar_contacts[index], self.data.money
                self.data.selected_target_id = target["id"]
                weapon(target)
                self.assertTrue(target["sunk"])
                self.assertEqual(self.data.money, money + 1500)
                self.assertIsNone(self.data.selected_target_id)
                self.assertTrue(self.data.combat_events[-1]["sunk"])

    def test_combat_log_names_the_ship_and_the_result(self):
        log_combat_event(self.data, {"kind": "TORPEDO_HIT", "target_id": "C-01", "sunk": True})
        log_combat_event(self.data, {"kind": "GUN_HIT", "target_id": "C-03", "sunk": False})
        text = str(self.data.campaign_state)
        self.assertIn("Torpeda: C-01 zatopiony.", text)
        self.assertIn("Działo pokładowe: C-03 trafiony.", text)

    def test_ships_start_at_sea_and_stay_there_in_every_port(self):
        for port in PORTS:
            with self.subTest(port=port):
                data = GameData()
                data.set_boat("orzel")
                data.current_port = port
                ensure_world_position(data)
                initialize_sonar_contacts(data)
                keep_contacts_at_sea(data)
                self.assert_at_sea(data)
                for _ in range(1800):
                    advance_sonar(data, 2.0)
                    advance_enemies(data, 2.0)
                self.assert_at_sea(data)

    def assert_at_sea(self, data):
        for contact in data.sonar_contacts:
            position = local_to_world(data, contact["x_nm"], contact["y_nm"])
            self.assertTrue(is_sea(*position), (contact["id"], position))


if __name__ == "__main__":
    unittest.main()
