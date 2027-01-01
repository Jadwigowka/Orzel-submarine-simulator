import math
import unittest
from unittest.mock import patch

from game_core import GameData, SHIPS, advance_navigation, fire_deck_gun, set_engine_state, advance_systems, apply_damage, set_propulsion_mode, advance_sonar, set_sonar_mode, trigger_active_sonar, initialize_sonar_contacts, select_sonar_target, fire_torpedo, advance_torpedoes, current_max_speed, teleport_near_nearest_enemy, sink_contact
import ship_models


class EnemyTeleportCheatTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.position_x_nm = 0.0
        self.data.position_y_nm = 0.0
        self.data.speed_level = 3
        self.data.depth = 20.0
        self.data.sonar_contacts = [
            {"id": "FAR", "name": "Dalsza eskorta", "kind": "ESCORT",
             "x_nm": 8.0, "y_nm": 0.0, "course": 0.0, "sunk": False},
            {"id": "NEAR", "name": "Bliska eskorta", "kind": "ESCORT",
             "x_nm": 2.0, "y_nm": 0.0, "course": 90.0, "sunk": False},
            {"id": "MERCHANT", "kind": "MERCHANT",
             "x_nm": 0.1, "y_nm": 0.0, "sunk": False},
        ]

    def test_teleports_within_100_metres_of_nearest_active_escort(self):
        success, message = teleport_near_nearest_enemy(self.data)
        self.assertTrue(success)
        nearest = self.data.sonar_contacts[1]
        distance_m = math.hypot(
            self.data.position_x_nm - nearest["x_nm"],
            self.data.position_y_nm - nearest["y_nm"],
        ) * 1852.0
        self.assertAlmostEqual(distance_m, 75.0, places=5)
        self.assertEqual(self.data.selected_target_id, "NEAR")
        self.assertTrue(nearest["detected"])
        self.assertIn("Bliska eskorta", message)

    def test_ignores_sunk_escorts_and_fails_without_active_enemy(self):
        self.data.sonar_contacts = [
            {"id": "SUNK", "kind": "ESCORT", "x_nm": 1.0, "y_nm": 0.0, "sunk": True}
        ]
        success, message = teleport_near_nearest_enemy(self.data)
        self.assertFalse(success)
        self.assertIn("Brak aktywnych", message)

    def test_teleport_stops_boat_and_clears_navigation(self):
        self.data.campaign_state["navigation_route"] = [{"x": 1, "y": 2}]
        success, _ = teleport_near_nearest_enemy(self.data)
        self.assertTrue(success)
        self.assertEqual(self.data.speed_level, 0)
        self.assertEqual(self.data.depth, 0.0)
        self.assertEqual(self.data.ballast_forward, 0.0)
        self.assertEqual(self.data.ballast_aft, 0.0)
        self.assertEqual(self.data.ballast_forward_target, 0.0)
        self.assertEqual(self.data.ballast_aft_target, 0.0)
        self.assertFalse(self.data.autopilot)
        self.assertIsNone(self.data.waypoint_x_nm)
        self.assertEqual(self.data.campaign_state["navigation_route"], [])

    def test_rejects_distance_over_100_metres(self):
        with self.assertRaises(ValueError):
            teleport_near_nearest_enemy(self.data, 101.0)


class DeckGunModelTests(unittest.TestCase):
    def test_dynamic_gun_and_muzzle_flash_meshes_are_valid(self):
        for mesh in (
            ship_models.deck_gun_base(),
            ship_models.deck_gun_barrel(),
            ship_models.deck_gun_flash(),
        ):
            with self.subTest(vertices=len(mesh)):
                self.assertTrue(mesh)
                self.assertEqual(len(mesh) % 9, 0)
                self.assertTrue(all(math.isfinite(value) for value in mesh))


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


class CrewConditionTests(unittest.TestCase):
    def test_fatigue_reduces_specialist_effectiveness(self):
        data = GameData()
        data.set_boat("orzel")
        data.crew = {
            "mechanic-1": {
                "role": "Mechanik", "specialty": "mechanika",
                "skill": 90, "health": 100, "fatigue": 0,
            }
        }
        rested_speed = current_max_speed(data)
        data.crew["mechanic-1"]["fatigue"] = 100
        tired_speed = current_max_speed(data)
        self.assertLess(tired_speed, rested_speed)

    def test_injury_reduces_specialist_effectiveness(self):
        data = GameData()
        data.set_boat("orzel")
        data.crew = {
            "mechanic-1": {
                "role": "Mechanik", "specialty": "mechanika",
                "skill": 90, "health": 100, "fatigue": 0,
            }
        }
        healthy_speed = current_max_speed(data)
        data.crew["mechanic-1"]["health"] = 20
        injured_speed = current_max_speed(data)
        self.assertLess(injured_speed, healthy_speed)


class NavigationTests(unittest.TestCase):
    def test_fractional_turn_input_allows_proportional_autopilot_steering(self):
        set_engine_state(self.data, True)
        self.data.speed_level = 4
        self.data.heading_degrees = 0.0
        with (
            patch("game_core.current_max_speed", return_value=10.0),
            patch("game_core._crew_skill", return_value=50.0),
            patch("game_core.is_sea", return_value=True),
        ):
            advance_navigation(self.data, 2.0, throttle_input=1, turn_input=0.25)
        self.assertAlmostEqual(self.data.heading_degrees, 3.0, places=6)

    def test_large_time_step_stops_before_crossing_land(self):
        set_engine_state(self.data, True)
        self.data.speed_level = 4
        self.data.position_x_nm = 2.0
        self.data.position_y_nm = 2.0
        self.data.world_latitude = 54.5
        self.data.world_longitude = 18.5
        self.data.autopilot = True

        # Pierwsze dziewięć próbek jest wodą, dziesiąta trafia na ląd.
        with (
            patch("game_core.current_max_speed", return_value=0.5),
            patch("game_core.is_sea", side_effect=[True] * 9 + [False]) as sea_check,
        ):
            advance_navigation(self.data, 3600, throttle_input=1)

        self.assertEqual(sea_check.call_count, 10)
        self.assertGreater(self.data.position_x_nm, 2.0)
        self.assertLess(self.data.position_x_nm, 2.6)
        self.assertEqual(self.data.speed_level, 0)
        self.assertFalse(self.data.autopilot)
        self.assertIn("LINIA BRZEGOWA", self.data.last_system_warning)

    def test_world_position_advances_with_ship_motion(self):
        set_engine_state(self.data, True)
        self.data.speed_level = 4
        self.data.world_latitude = 54.5
        self.data.world_longitude = 18.5
        with patch("game_core.is_sea", return_value=True):
            advance_navigation(self.data, 60, throttle_input=1)
        self.assertNotEqual(self.data.world_longitude, 18.5)

    def test_deck_gun_damages_selected_detected_surface_target(self):
        self.data.sonar_contacts = [{
            "id": "M1", "kind": "MERCHANT", "detected": True, "sunk": False,
            "x_nm": 0.5, "y_nm": 0.0, "hull_percent": 100.0, "speed": 0.0,
        }]
        self.data.selected_target_id = "M1"
        self.assertTrue(fire_deck_gun(self.data))
        self.assertEqual(self.data.gun_ammo, 29)
        self.assertEqual(self.data.sonar_contacts[0]["hull_percent"], 70.0)

    def test_deck_gun_requires_traverse_alignment(self):
        self.data.sonar_contacts = [{
            "id": "M2", "kind": "MERCHANT", "detected": True, "sunk": False,
            "x_nm": 0.0, "y_nm": -0.5, "hull_percent": 100.0, "speed": 0.0,
        }]
        self.data.selected_target_id = "M2"
        self.assertFalse(fire_deck_gun(self.data))
        self.assertEqual(self.data.gun_ammo, 30)
        self.data.gun_bearing_degrees = 90.0
        self.assertTrue(fire_deck_gun(self.data))
        self.assertEqual(self.data.gun_ammo, 29)

    def test_deck_gun_rejects_non_finite_aim_settings(self):
        self.data.sonar_contacts = [{
            "id": "M4", "kind": "MERCHANT", "detected": True, "sunk": False,
            "x_nm": 0.5, "y_nm": 0.0, "hull_percent": 100.0, "speed": 0.0,
        }]
        self.data.selected_target_id = "M4"
        for field in ("gun_bearing_degrees", "gun_elevation_degrees"):
            for value in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(field=field, value=value):
                    setattr(self.data, field, value)
                    self.assertFalse(fire_deck_gun(self.data))
                    self.assertEqual(self.data.gun_ammo, 30)
                    self.assertEqual(self.data.sonar_contacts[0]["hull_percent"], 100.0)
                    setattr(self.data, field, 0.0 if field == "gun_bearing_degrees" else 15.0)

    def test_deck_gun_rejects_non_finite_target_coordinates(self):
        for field in ("x_nm", "y_nm"):
            for value in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(field=field, value=value):
                    self.data.sonar_contacts = [{
                        "id": "M5", "kind": "MERCHANT", "detected": True, "sunk": False,
                        "x_nm": 0.5, "y_nm": 0.0, "hull_percent": 100.0,
                    }]
                    self.data.sonar_contacts[0][field] = value
                    self.data.selected_target_id = "M5"
                    self.assertFalse(fire_deck_gun(self.data))
                    self.assertEqual(self.data.gun_ammo, 30)
                    self.assertEqual(self.data.sonar_contacts[0]["hull_percent"], 100.0)

    def test_deck_gun_rejects_elevation_outside_physical_limits(self):
        self.data.sonar_contacts = [{
            "id": "M6", "kind": "MERCHANT", "detected": True, "sunk": False,
            "x_nm": 0.5, "y_nm": 0.0, "hull_percent": 100.0,
        }]
        self.data.selected_target_id = "M6"
        for elevation in (-1.0, 46.0, 90.0):
            with self.subTest(elevation=elevation):
                self.data.gun_elevation_degrees = elevation
                self.assertFalse(fire_deck_gun(self.data))
                self.assertEqual(self.data.gun_ammo, 30)
                self.assertEqual(self.data.sonar_contacts[0]["hull_percent"], 100.0)
        self.data.gun_elevation_degrees = 15.0

    def test_deck_gun_cannot_fire_underwater(self):
        self.data.depth = 5
        self.assertFalse(fire_deck_gun(self.data))
        self.assertEqual(self.data.gun_ammo, 30)

    def test_gun_fire_command_sets_a_real_time_muzzle_flash(self):
        from ship_commands import execute
        self.data.sonar_contacts = [{
            "id": "M3", "kind": "MERCHANT", "detected": True, "sunk": False,
            "x_nm": 0.5, "y_nm": 0.0, "hull_percent": 100.0, "speed": 0.0,
        }]
        self.data.selected_target_id = "M3"
        self.assertTrue(execute(self.data, "gun_fire")[0])
        self.assertAlmostEqual(self.data.gun_flash, 0.24)

    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")

    def test_engines_start_with_safe_low_speed(self):
        set_engine_state(self.data, True)
        self.assertEqual(self.data.interior_systems["engines"], "PRACUJĄ")
        self.assertEqual(self.data.speed_level, 1)

    def test_engine_start_does_not_auto_throttle_in_reverse(self):
        self.data.reverse_gear = True
        set_engine_state(self.data, True)
        self.assertEqual(self.data.speed_level, 0)
        self.assertEqual(self.data.interior_systems["engines"], "PRACUJĄ")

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

    def test_reverse_gear_moves_astern(self):
        set_engine_state(self.data, True)
        self.data.reverse_gear = True
        self.data.heading_degrees = 0.0
        self.data.world_latitude = 50.0
        self.data.world_longitude = -20.0
        # Lokalny układ pozycji trzyma nas z dala od portowych przeszkód.
        self.data.position_x_nm = 2.0
        self.data.position_y_nm = 2.0
        self.data.speed_level = 4

        # Testuje wyłącznie kinematykę napędu. Osobne testy mapy sprawdzają
        # maskę lądu; tutaj nie pozwalamy jej blokować ruchu testowego.
        with patch("game_core.is_sea", return_value=True):
            advance_navigation(self.data, 60, throttle_input=1)

        self.assertLess(self.data.position_x_nm, 2.0)
        self.assertAlmostEqual(self.data.position_y_nm, 2.0)
        self.assertEqual(self.data.heading_degrees, 0.0)
        self.assertLess(self.data.world_longitude, -20.0)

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



class SubmarineSystemsTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        set_engine_state(self.data, True)

    def test_surface_diesel_consumes_fuel_and_charges_battery(self):
        self.data.speed_level = 4
        self.data.battery_percent = 50
        advance_systems(self.data, 60)
        self.assertLess(self.data.fuel_percent, 100)
        self.assertGreater(self.data.battery_percent, 50)

    def test_submerged_propulsion_consumes_battery(self):
        self.data.depth = 30
        self.data.speed_level = 3
        advance_systems(self.data, 60)
        self.assertLess(self.data.battery_percent, 100)

    def test_empty_battery_stops_submerged_drive(self):
        self.data.depth = 20
        self.data.battery_percent = 0.001
        self.data.speed_level = 4
        advance_systems(self.data, 60)
        self.assertEqual(self.data.speed_level, 0)

    def test_damage_is_clamped(self):
        apply_damage(self.data, hull=20, flooding=35)
        self.assertEqual(self.data.hull_integrity, 80)
        self.assertEqual(self.data.flooding_percent, 35)
        apply_damage(self.data, hull=500, flooding=500)
        self.assertEqual(self.data.hull_integrity, 0)
        self.assertEqual(self.data.flooding_percent, 100)

    def test_negative_damage_is_rejected(self):
        with self.assertRaises(ValueError):
            apply_damage(self.data, hull=-1)

    def test_electric_mode_requires_battery(self):
        self.data.battery_percent = 0
        set_propulsion_mode(self.data, True)
        self.assertFalse(self.data.electric_motor)
        self.assertEqual(self.data.last_system_warning, "BATERIE ROZŁADOWANE")


    def test_ballast_controls_gradual_diving_and_surfacing(self):
        self.data.ballast_level = 50
        advance_systems(self.data, 10)
        self.assertGreater(self.data.depth, 0)
        self.assertEqual(self.data.ballast_forward, 5.0)
        self.assertEqual(self.data.ballast_aft, 5.0)
        submerged_depth = self.data.depth
        self.data.ballast_level = 0
        advance_systems(self.data, 10)
        self.assertEqual(self.data.ballast_forward, 0.0)
        self.assertEqual(self.data.ballast_aft, 0.0)
        self.assertLess(self.data.depth, submerged_depth)

    def test_trim_survives_system_tick_and_changes_end_depths(self):
        self.data.ballast_forward = 20.0
        self.data.ballast_aft = 70.0
        self.data.ballast_forward_target = 20.0
        self.data.ballast_aft_target = 70.0
        self.data.depth = 30.0
        expected_trim = self.data.trim_degrees
        advance_systems(self.data, 1.0)
        self.assertEqual(self.data.trim_degrees, expected_trim)
        self.assertGreater(self.data.stern_depth_m, self.data.bow_depth_m)

    def test_quick_dive_increases_descent_rate(self):
        self.data.ballast_forward_target = 100.0
        self.data.ballast_aft_target = 100.0
        self.data.ballast_fast_dive = True
        advance_systems(self.data, 1.0)
        self.assertAlmostEqual(self.data.depth, 2.4)
        self.assertEqual(self.data.ballast_forward, 2.0)
        self.assertEqual(self.data.ballast_aft, 2.0)

    def test_emergency_blow_increases_ascent_rate(self):
        self.data.depth = 100.0
        self.data.ballast_forward = 50.0
        self.data.ballast_aft = 50.0
        self.data.ballast_forward_target = 0.0
        self.data.ballast_aft_target = 0.0
        self.data.ballast_emergency_blow = True
        advance_systems(self.data, 1.0)
        self.assertAlmostEqual(self.data.depth, 97.0)
        self.assertAlmostEqual(self.data.compressed_air_percent, 98.0)

    def test_emergency_blow_warns_when_compressed_air_is_exhausted(self):
        self.data.campaign_state = {"maintenance": {"Hydraulika": 100.0}}
        self.data.depth = 100.0
        self.data.ballast_forward = 10.0
        self.data.ballast_aft = 10.0
        self.data.compressed_air_percent = 0.5
        self.data.ballast_emergency_blow = True
        advance_systems(self.data, 10.0)
        self.assertEqual(self.data.compressed_air_percent, 0.0)
        self.assertFalse(self.data.ballast_emergency_blow)
        self.assertIn("BRAK SPRĘŻONEGO POWIETRZA", self.data.last_system_warning)
        self.assertGreater(self.data.ballast_forward, 0.0)

    def test_control_room_damage_degrades_ballast_hydraulics(self):
        self.data.campaign_state = {"maintenance": {"Hydraulika": 100.0}}
        apply_damage(self.data, hull=20.0, flooding=10.0, compartment="control_room")
        self.assertEqual(self.data.campaign_state["maintenance"]["Hydraulika"], 87.5)
        self.data.campaign_state["maintenance"]["Hydraulika"] = 0.0
        apply_damage(self.data, hull=1.0, compartment="control_room")
        self.assertIn("AWARIA HYDRAULIKI", self.data.last_system_warning)

    def test_hydraulic_wears_during_normal_ballast_operation(self):
        self.data.campaign_state = {"maintenance": {"Hydraulika": 100.0}}
        self.data.ballast_forward_target = 10.0
        advance_systems(self.data, 10.0)
        self.assertEqual(self.data.ballast_forward, 5.0)
        self.assertAlmostEqual(self.data.campaign_state["maintenance"]["Hydraulika"], 99.9)

    def test_hydraulic_wear_scales_with_both_tanks_actual_movement(self):
        self.data.campaign_state = {"maintenance": {"Hydraulika": 100.0}}
        self.data.ballast_forward_target = 10.0
        self.data.ballast_aft_target = 10.0
        advance_systems(self.data, 10.0)
        self.assertEqual(self.data.ballast_forward, 5.0)
        self.assertEqual(self.data.ballast_aft, 5.0)
        self.assertAlmostEqual(self.data.campaign_state["maintenance"]["Hydraulika"], 99.8)

    def test_power_loss_halts_normal_ballast_while_emergency_blow_remains_available(self):
        self.data.campaign_state = {"maintenance": {"Hydraulika": 100.0}}
        self.data.depth = 20.0
        self.data.battery_percent = 0.0
        self.data.ballast_forward_target = 50.0
        advance_systems(self.data, 1.0)
        self.assertEqual(self.data.ballast_forward, 0.0)
        self.assertEqual(self.data.ballast_forward_target, 0.0)
        self.assertIn("BRAK ZASILANIA", self.data.last_system_warning)
        self.data.ballast_forward = 30.0
        self.data.ballast_aft = 20.0
        self.data.ballast_emergency_blow = True
        advance_systems(self.data, 1.0)
        self.assertEqual(self.data.ballast_forward, 26.0)
        self.assertEqual(self.data.ballast_aft, 16.0)

    def test_hydraulic_failure_halts_normal_ballast_but_not_emergency_blow(self):
        self.data.campaign_state = {"maintenance": {"Hydraulika": 0.0}}
        self.data.ballast_forward_target = 50.0
        advance_systems(self.data, 1.0)
        self.assertEqual(self.data.ballast_forward, 0.0)
        self.assertEqual(self.data.ballast_forward_target, 0.0)
        self.assertIn("AWARIA HYDRAULIKI", self.data.last_system_warning)
        self.data.depth = 100.0
        self.data.ballast_forward = 40.0
        self.data.ballast_aft = 40.0
        self.data.ballast_emergency_blow = True
        advance_systems(self.data, 1.0)
        self.assertEqual(self.data.ballast_forward, 36.0)
        self.assertEqual(self.data.ballast_aft, 36.0)
        self.assertTrue(self.data.ballast_emergency_blow)

    def test_compressed_air_recharges_only_at_surface_in_port_with_engines(self):
        self.data.compressed_air_percent = 50.0
        set_engine_state(self.data, True)
        advance_systems(self.data, 100.0)
        self.assertEqual(self.data.compressed_air_percent, 50.0)
        self.data.current_port = "Gdynia"
        advance_systems(self.data, 100.0)
        self.assertAlmostEqual(self.data.compressed_air_percent, 52.0)
        self.data.depth = 5.0
        advance_systems(self.data, 100.0)
        self.assertAlmostEqual(self.data.compressed_air_percent, 52.0)

    def test_legacy_ballast_setter_levels_both_tanks(self):
        self.data.ballast_level = 42.0
        self.assertEqual(self.data.ballast_forward_target, 42.0)
        self.assertEqual(self.data.ballast_aft_target, 42.0)
        self.assertEqual(self.data.trim_degrees, 0.0)

    def test_invalid_system_time_is_rejected(self):
        with self.assertRaises(ValueError):
            advance_systems(self.data, -1)



class SonarTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        initialize_sonar_contacts(self.data)

    def test_sonar_scenario_creates_moving_contacts(self):
        self.assertEqual(len(self.data.sonar_contacts), 4)
        before = self.data.sonar_contacts[0]["x_nm"]
        advance_sonar(self.data, 60)
        self.assertNotEqual(self.data.sonar_contacts[0]["x_nm"], before)

    def test_passive_sonar_detects_nearby_contacts(self):
        set_sonar_mode(self.data, "PASSIVE")
        advance_sonar(self.data, 2)
        self.assertTrue(any(contact["detected"] for contact in self.data.sonar_contacts))

    def test_active_ping_detects_contacts_and_exposes_submarine(self):
        self.assertTrue(trigger_active_sonar(self.data))
        self.assertGreater(self.data.self_detectable_timer, 0)
        advance_sonar(self.data, 2)
        self.assertTrue(any(contact["detected"] for contact in self.data.sonar_contacts))

    def test_active_ping_is_processed_when_time_step_exceeds_ping_duration(self):
        self.assertTrue(trigger_active_sonar(self.data))
        advance_sonar(self.data, 10.0)
        self.assertTrue(any(contact["detected"] for contact in self.data.sonar_contacts))
        self.assertEqual(self.data.active_ping_timer, 0.0)

    def test_active_ping_cannot_be_spammed(self):
        self.assertTrue(trigger_active_sonar(self.data))
        self.assertFalse(trigger_active_sonar(self.data))

    def test_sonar_mode_rejects_unknown_value(self):
        with self.assertRaises(ValueError):
            set_sonar_mode(self.data, "ACTIVE")



class TorpedoCombatTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        initialize_sonar_contacts(self.data)
        target = self.data.sonar_contacts[0]
        target["x_nm"] = 5.0
        target["y_nm"] = 0.0
        target["course"] = 0.0
        target["speed"] = 0.0
        target["detected"] = True

    def test_sinking_contact_twice_awards_reward_only_once(self):
        target = self.data.sonar_contacts[0]
        self.data.selected_target_id = target["id"]
        initial_money = self.data.money

        sink_contact(self.data, target)
        money_after_first_sink = self.data.money
        sink_contact(self.data, target)

        self.assertEqual(money_after_first_sink - initial_money, 1500)
        self.assertEqual(self.data.money, money_after_first_sink)
        self.assertTrue(target["sunk"])
        self.assertEqual(target["hull_percent"], 0.0)
        self.assertEqual(target["speed"], 0.0)
        self.assertFalse(target["detected"])
        self.assertIsNone(self.data.selected_target_id)

    def test_select_and_fire_torpedo(self):
        target = select_sonar_target(self.data)
        self.assertIsNotNone(target)
        before = self.data.torpedos_in_magazine
        self.assertTrue(fire_torpedo(self.data))
        self.assertEqual(self.data.torpedos_in_magazine, before - 1)
        self.assertEqual(len(self.data.active_torpedoes), 1)

    def test_free_fire_launches_forward_without_target_lock(self):
        from game_core import fire_torpedo_straight
        self.data.heading_degrees = 37.0
        self.data.selected_target_id = None
        before = self.data.torpedos_in_magazine
        self.assertTrue(fire_torpedo_straight(self.data, "DZIÓB"))
        torpedo = self.data.active_torpedoes[-1]
        self.assertAlmostEqual(torpedo["course"], 37.0)
        self.assertIsNone(torpedo["target_id"])
        self.assertEqual(torpedo["guidance"], "STRAIGHT")
        self.assertEqual(self.data.torpedos_in_magazine, before - 1)

    def test_free_fire_from_aft_uses_opposite_course(self):
        from game_core import fire_torpedo_straight
        self.data.heading_degrees = 270.0
        self.assertTrue(fire_torpedo_straight(self.data, "RUFA"))
        self.assertEqual(self.data.active_torpedoes[-1]["launcher"], "RUFA")
        self.assertAlmostEqual(self.data.active_torpedoes[-1]["course"], 90.0)

    def test_free_fire_can_hit_contact_without_sonar_lock(self):
        from game_core import fire_torpedo_straight
        target = self.data.sonar_contacts[0]
        target["detected"] = False
        self.data.selected_target_id = None
        self.assertTrue(fire_torpedo_straight(self.data, "DZIÓB"))
        advance_torpedoes(self.data, 450)
        self.assertTrue(target["sunk"])

    def test_boat_without_aft_tubes_cannot_free_fire_astern(self):
        from game_core import fire_torpedo_straight
        self.data.set_boat("sokol")
        before = self.data.torpedos_in_magazine
        self.assertFalse(fire_torpedo_straight(self.data, "RUFA"))
        self.assertEqual(self.data.torpedos_in_magazine, before)

    def test_torpedo_hits_stationary_target(self):
        select_sonar_target(self.data)
        self.assertTrue(fire_torpedo(self.data))
        advance_torpedoes(self.data, 450)
        self.assertTrue(self.data.sonar_contacts[0]["sunk"])
        self.assertEqual(len(self.data.active_torpedoes), 0)

    def test_torpedo_does_not_hit_target_37_metres_off_course(self):
        target = self.data.sonar_contacts[0]
        target["x_nm"] = 5.0
        target["y_nm"] = 0.0
        select_sonar_target(self.data)
        self.assertTrue(fire_torpedo(self.data))
        target["y_nm"] = 0.02
        advance_torpedoes(self.data, 450)
        self.assertFalse(target["sunk"])

    def test_large_simulation_step_does_not_skip_a_nearby_target(self):
        target = self.data.sonar_contacts[0]
        target["x_nm"] = 5.0
        target["y_nm"] = 0.0
        select_sonar_target(self.data)
        self.assertTrue(fire_torpedo(self.data))
        target["x_nm"] = 2.5
        target["y_nm"] = 0.003
        advance_torpedoes(self.data, 450)
        self.assertTrue(target["sunk"])

    def test_torpedo_cannot_travel_beyond_remaining_run_time(self):
        target = self.data.sonar_contacts[0]
        target["x_nm"] = 0.2
        target["y_nm"] = 0.0
        target["speed"] = 0.0
        torpedo = {
            "x_nm": 0.0,
            "y_nm": 0.0,
            "course": 0.0,
            "target_id": target["id"],
            "speed": 40.0,
            "remaining_seconds": 1.0,
            "launcher": "DZIÓB",
        }
        self.data.active_torpedoes.append(torpedo)

        advance_torpedoes(self.data, 20.0)

        self.assertFalse(target["sunk"])
        self.assertEqual(len(self.data.active_torpedoes), 0)
        self.assertAlmostEqual(torpedo["x_nm"], 40.0 / 3600.0)
        self.assertEqual(torpedo["remaining_seconds"], 0.0)

    def test_torpedo_requires_detected_target(self):
        self.data.sonar_contacts[0]["detected"] = False
        select_sonar_target(self.data)
        self.assertFalse(fire_torpedo(self.data))

    def test_torpedo_requires_ammunition(self):
        select_sonar_target(self.data)
        self.data.torpedos_in_magazine = 0
        self.assertFalse(fire_torpedo(self.data))


    def test_torpedo_gyro_is_set_to_target_bearing(self):
        target = self.data.sonar_contacts[0]
        target["x_nm"] = 5.0
        target["y_nm"] = 4.0
        select_sonar_target(self.data)
        self.assertTrue(fire_torpedo(self.data))
        expected = math.degrees(math.atan2(-4.0, 5.0)) % 360.0
        self.assertAlmostEqual(self.data.active_torpedoes[0]["course"], expected)

    def test_rear_torpedo_launcher_can_engage_astern_target(self):
        target = self.data.sonar_contacts[0]
        target["x_nm"] = -5.0
        target["y_nm"] = 0.0
        select_sonar_target(self.data)
        self.assertTrue(fire_torpedo(self.data))
        self.assertEqual(self.data.active_torpedoes[0]["launcher"], "RUFA")


    def test_sokoll_without_rear_tubes_cannot_fire_astern(self):
        self.data.set_boat("sokol")
        target = self.data.sonar_contacts[0]
        target["x_nm"] = -5.0
        target["y_nm"] = 0.0
        target["detected"] = True
        select_sonar_target(self.data)
        self.assertFalse(fire_torpedo(self.data))

    def test_torpedo_rejects_target_beyond_maximum_range(self):
        self.data.sonar_contacts[0]["x_nm"] = 20.0
        self.data.sonar_contacts[0]["y_nm"] = 0.0
        select_sonar_target(self.data)
        self.assertFalse(fire_torpedo(self.data))

    def test_torpedo_rejects_target_outside_front_arc(self):
        self.data.sonar_contacts[0]["x_nm"] = 0.0
        self.data.sonar_contacts[0]["y_nm"] = 5.0
        select_sonar_target(self.data)
        self.assertFalse(fire_torpedo(self.data))


    def test_sunk_contact_stays_undetected_and_stationary(self):
        target = self.data.sonar_contacts[0]
        target["confidence"] = 80.0
        target["speed"] = 7.0
        target["sunk"] = True
        before = (target["x_nm"], target["y_nm"])
        set_sonar_mode(self.data, "PASSIVE")
        advance_sonar(self.data, 2)
        self.assertFalse(target["detected"])
        self.assertEqual((target["x_nm"], target["y_nm"]), before)

    def test_firing_range_matches_torpedo_run(self):
        target = self.data.sonar_contacts[0]
        select_sonar_target(self.data)
        target["x_nm"] = 14.0
        self.assertFalse(fire_torpedo(self.data))
        target["x_nm"] = 13.3
        self.assertTrue(fire_torpedo(self.data))
        for _ in range(1200):
            advance_torpedoes(self.data, 1.0)
        self.assertTrue(target["sunk"])



class CompartmentSystemIntegrationTests(unittest.TestCase):
    def make_data(self):
        data = GameData()
        data.set_boat("orzel")
        data.depth = 0.0
        return data

    def test_diesel_room_damage_reduces_surface_diesel_speed(self):
        data = self.make_data()
        set_engine_state(data, True)
        data.speed_level = 4
        healthy_speed = current_max_speed(data)
        apply_damage(data, hull=20.0, compartment="diesel_room")
        self.assertLess(current_max_speed(data), healthy_speed)

    def test_stern_electric_damage_reduces_submerged_electric_speed(self):
        data = self.make_data()
        data.depth = 20.0
        data.electric_motor = True
        set_engine_state(data, True)
        data.speed_level = 4
        healthy_speed = current_max_speed(data)
        apply_damage(data, hull=20.0, compartment="stern_electric")
        self.assertLess(current_max_speed(data), healthy_speed)

    def test_battery_compartment_damage_reduces_submerged_speed(self):
        data = self.make_data()
        data.depth = 20.0
        data.electric_motor = True
        set_engine_state(data, True)
        data.speed_level = 4
        healthy_speed = current_max_speed(data)
        apply_damage(data, hull=20.0, compartment="petty_battery")
        self.assertLess(current_max_speed(data), healthy_speed)

    def test_control_room_damage_reduces_hydraulic_maintenance(self):
        data = self.make_data()
        data.campaign_state["maintenance"] = {"Hydraulika": 100.0}
        apply_damage(data, hull=10.0, compartment="control_room")
        self.assertLess(data.campaign_state["maintenance"]["Hydraulika"], 100.0)


if __name__ == "__main__":
    unittest.main()


class DeckGunCombatTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        self.target = {
            "id": "GUN-TARGET", "name": "Cel działa", "kind": "MERCHANT",
            "x_nm": 0.5, "y_nm": 0.0, "course": 0.0, "speed": 0.0,
            "detected": True, "sunk": False, "hull_percent": 100.0,
        }
        self.data.sonar_contacts = [self.target]
        self.data.selected_target_id = self.target["id"]
        self.data.gun_bearing_degrees = 0.0
        self.data.gun_elevation_degrees = 45.0

    def test_deck_gun_rejects_invalid_target_hull_without_spending_ammunition(self):
        for invalid_hull in (float("nan"), float("inf"), -1.0, 101.0, "damaged"):
            with self.subTest(hull=invalid_hull):
                self.target["hull_percent"] = invalid_hull
                ammo_before = self.data.gun_ammo
                self.assertFalse(fire_deck_gun(self.data))
                self.assertEqual(self.data.gun_ammo, ammo_before)
                self.assertIn("NIEPRAWIDŁOWY STAN KADŁUBA", self.data.last_torpedo_message)

    def test_deck_gun_damage_sinks_contact_and_rewards_only_once(self):
        initial_money = self.data.money
        for expected_hull in (70.0, 40.0, 10.0, 0.0):
            self.data.gun_cooldown = 0.0
            self.assertTrue(fire_deck_gun(self.data))
            self.assertEqual(self.target["hull_percent"], expected_hull)
        self.assertTrue(self.target["sunk"])
        self.assertFalse(self.target["detected"])
        self.assertEqual(self.data.money - initial_money, 1500)
        self.assertEqual(len(self.data.combat_events), 4)
        self.assertTrue(self.data.combat_events[-1]["sunk"])



class TerminalSubmarineTests(unittest.TestCase):
    def make_data(self):
        data = GameData()
        data.set_boat("orzel")
        set_engine_state(data, True)
        data.speed_level = 4
        data.autopilot = True
        return data

    def test_navigation_stops_after_hull_is_lost(self):
        data = self.make_data()
        data.hull_integrity = 0.0
        position = (data.position_x_nm, data.position_y_nm)

        advance_navigation(data, 10.0, throttle_input=1, turn_input=1.0)

        self.assertEqual((data.position_x_nm, data.position_y_nm), position)
        self.assertEqual(data.speed_level, 0)
        self.assertFalse(data.autopilot)
        self.assertEqual(data.interior_systems["engines"], "ZATRZYMANE")

    def test_systems_stop_after_flooding_reaches_100_percent(self):
        data = self.make_data()
        data.flooding_percent = 100.0
        data.depth = 30.0
        before = (
            data.fuel_percent,
            data.battery_percent,
            data.oxygen_percent,
            data.depth,
        )

        advance_systems(data, 10.0)

        after = (
            data.fuel_percent,
            data.battery_percent,
            data.oxygen_percent,
            data.depth,
        )
        self.assertEqual(after, before)
        self.assertEqual(data.speed_level, 0)
        self.assertFalse(data.autopilot)
        self.assertEqual(data.interior_systems["engines"], "ZATRZYMANE")
