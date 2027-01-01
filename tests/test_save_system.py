import tempfile
import unittest
from pathlib import Path

from game_core import GameData, set_engine_state, initialize_sonar_contacts
from save_system import SaveError, from_dict, load_game, save_game, to_dict


class SaveSystemTests(unittest.TestCase):
    def make_game(self):
        data = GameData()
        data.set_boat("orzel")
        data.captain = "Jan Grudziński"
        data.starting_port = "Gdynia"
        data.position_x_nm = 12.5
        data.position_y_nm = -4.25
        data.heading_degrees = 725
        data.depth = 30
        data.game_minutes = 125
        data.torpedos_in_magazine = 13
        set_engine_state(data, True)
        data.speed_level = 3
        data.reverse_gear = True
        data.waypoint_x_nm = 18.0
        data.waypoint_y_nm = -7.5
        data.autopilot = True
        data.fuel_percent = 72.5
        data.battery_percent = 44.0
        data.oxygen_percent = 91.0
        data.hull_integrity = 83.0
        data.flooding_percent = 4.0
        data.crew_morale = 76.0
        data.ballast_forward = 24.0
        data.ballast_aft = 40.0
        data.ballast_forward_target = 30.0
        data.ballast_aft_target = 45.0
        data.ballast_fast_dive = True
        data.compressed_air_percent = 63.5
        data.electric_motor = True
        initialize_sonar_contacts(data)
        data.sonar_mode = "PASSIVE"
        data.sonar_contacts[0]["confidence"] = 65.0
        data.sonar_contacts[0]["detected"] = True
        data.selected_target_id = "C-01"
        data.active_torpedoes = [{
            "x_nm": 1.0, "y_nm": 2.0, "course": 15.0,
            "target_id": "C-01", "speed": 40.0,
            "remaining_seconds": 500.0, "launcher": "DZIÓB",
        }]
        return data

    def test_round_trip(self):
        original = self.make_game()
        restored = from_dict(to_dict(original))
        self.assertEqual(restored.boat, original.boat)
        self.assertEqual(restored.captain, original.captain)
        self.assertEqual(restored.starting_port, original.starting_port)
        self.assertEqual(restored.position_x_nm, original.position_x_nm)
        self.assertEqual(restored.position_y_nm, original.position_y_nm)
        self.assertEqual(restored.heading_degrees, 5)
        self.assertEqual(restored.torpedos_in_magazine, 13)
        self.assertEqual(restored.speed_level, 3)
        self.assertTrue(restored.reverse_gear)
        self.assertEqual(restored.waypoint_x_nm, 18.0)
        self.assertEqual(restored.waypoint_y_nm, -7.5)
        self.assertTrue(restored.autopilot)
        self.assertEqual(restored.fuel_percent, 72.5)
        self.assertEqual(restored.battery_percent, 44.0)
        self.assertEqual(restored.oxygen_percent, 91.0)
        self.assertEqual(restored.hull_integrity, 83.0)
        self.assertEqual(restored.flooding_percent, 4.0)
        self.assertEqual(restored.crew_morale, 76.0)
        self.assertEqual(restored.ballast_level, 37.5)
        self.assertEqual(restored.ballast_forward, 24.0)
        self.assertEqual(restored.ballast_aft, 40.0)
        self.assertEqual(restored.ballast_forward_target, 30.0)
        self.assertEqual(restored.ballast_aft_target, 45.0)
        self.assertTrue(restored.ballast_fast_dive)
        self.assertFalse(restored.ballast_emergency_blow)
        self.assertEqual(restored.compressed_air_percent, 63.5)
        self.assertTrue(restored.electric_motor)
        self.assertEqual(restored.sonar_mode, "PASSIVE")
        self.assertEqual(len(restored.sonar_contacts), 4)
        self.assertEqual(restored.sonar_contacts[0]["confidence"], 65.0)
        self.assertTrue(restored.sonar_contacts[0]["detected"])
        self.assertEqual(restored.selected_target_id, "C-01")
        self.assertEqual(len(restored.active_torpedoes), 1)
        self.assertEqual(restored.active_torpedoes[0]["target_id"], "C-01")

    def test_round_trip_preserves_terminal_submarine_state(self):
        from combat_ai import mission_status

        original = self.make_game()
        original.hull_integrity = 0.0
        original.flooding_percent = 100.0

        restored = from_dict(to_dict(original))

        self.assertEqual(restored.hull_integrity, 0.0)
        self.assertEqual(restored.flooding_percent, 100.0)
        self.assertEqual(mission_status(restored), "LOST")

    def test_round_trip_preserves_sunk_sonar_contact(self):
        original = self.make_game()
        contact = original.sonar_contacts[0]
        contact.update(
            hull_percent=0.0,
            sunk=True,
            speed=0.0,
            detected=False,
            discovered=True,
        )

        restored = from_dict(to_dict(original))
        restored_contact = restored.sonar_contacts[0]

        self.assertTrue(restored_contact["sunk"])
        self.assertEqual(restored_contact["hull_percent"], 0.0)
        self.assertEqual(restored_contact["speed"], 0.0)
        self.assertFalse(restored_contact["detected"])
        self.assertTrue(restored_contact["discovered"])

    def test_round_trip_unguided_torpedo_without_target(self):
        from game_core import fire_torpedo_straight

        original = self.make_game()
        original.active_torpedoes = []
        original.selected_target_id = None
        self.assertTrue(fire_torpedo_straight(original, "DZIÓB"))

        restored = from_dict(to_dict(original))
        self.assertEqual(len(restored.active_torpedoes), 1)
        self.assertIsNone(restored.active_torpedoes[0]["target_id"])
        self.assertEqual(restored.active_torpedoes[0]["launcher"], "DZIÓB")

    def test_round_trip_global_map_destination_and_gun(self):
        original = self.make_game()
        original.current_port = "Gdynia"
        original.world_latitude = 54.52
        original.world_longitude = 18.53
        original.world_waypoint_port = "Rosyth"
        original.waypoint_x_nm = None
        original.waypoint_y_nm = None
        original.gun_ammo = 17
        original.gun_cooldown = 2.5
        restored = from_dict(to_dict(original))
        self.assertEqual(restored.current_port, "Gdynia")
        self.assertAlmostEqual(restored.world_latitude, 54.52)
        self.assertAlmostEqual(restored.world_longitude, 18.53)
        self.assertEqual(restored.world_waypoint_port, "Rosyth")
        self.assertTrue(restored.autopilot)
        self.assertEqual(restored.gun_ammo, 17)
        self.assertEqual(restored.gun_cooldown, 2.5)

    def test_atomic_file_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "save.json"
            save_game(self.make_game(), path)
            restored = load_game(path)
            self.assertEqual(restored.captain, "Jan Grudziński")

    def test_legacy_save_migrates_ballast_to_both_tanks(self):
        payload = to_dict(self.make_game())
        for field in ("ballast_forward", "ballast_aft",
                      "ballast_forward_target", "ballast_aft_target"):
            payload.pop(field)
        payload["ballast_level"] = 37.5
        restored = from_dict(payload)
        self.assertEqual(restored.ballast_forward, 37.5)
        self.assertEqual(restored.ballast_aft, 37.5)
        self.assertEqual(restored.ballast_forward_target, 37.5)
        self.assertEqual(restored.ballast_aft_target, 37.5)

    def test_rejects_incomplete_ballast_state(self):
        payload = to_dict(self.make_game())
        payload.pop("ballast_aft")
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_out_of_range_ballast_tank(self):
        payload = to_dict(self.make_game())
        payload["ballast_forward"] = 101
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_intermediate_save_uses_actual_levels_as_targets(self):
        payload = to_dict(self.make_game())
        payload.pop("ballast_forward_target")
        payload.pop("ballast_aft_target")
        restored = from_dict(payload)
        self.assertEqual(restored.ballast_forward_target, restored.ballast_forward)
        self.assertEqual(restored.ballast_aft_target, restored.ballast_aft)

    def test_rejects_targets_without_actual_ballast_levels(self):
        payload = to_dict(self.make_game())
        payload.pop("ballast_forward")
        payload.pop("ballast_aft")
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_incomplete_ballast_targets(self):
        payload = to_dict(self.make_game())
        payload.pop("ballast_aft_target")
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_out_of_range_ballast_target(self):
        payload = to_dict(self.make_game())
        payload["ballast_forward_target"] = -1
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_invalid_ballast_operation_flags_and_air(self):
        for field, value in (("ballast_fast_dive", "yes"),
                             ("ballast_emergency_blow", 1),
                             ("compressed_air_percent", 101),
                             ("compressed_air_percent", float("nan"))):
            with self.subTest(field=field, value=value):
                payload = to_dict(self.make_game())
                payload[field] = value
                with self.assertRaises(SaveError):
                    from_dict(payload)

    def test_rejects_conflicting_ballast_modes(self):
        payload = to_dict(self.make_game())
        payload["ballast_fast_dive"] = True
        payload["ballast_emergency_blow"] = True
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_legacy_save_defaults_compressed_air_and_modes(self):
        payload = to_dict(self.make_game())
        for field in ("ballast_fast_dive", "ballast_emergency_blow", "compressed_air_percent"):
            payload.pop(field)
        restored = from_dict(payload)
        self.assertFalse(restored.ballast_fast_dive)
        self.assertFalse(restored.ballast_emergency_blow)
        self.assertEqual(restored.compressed_air_percent, 100.0)

    def test_rejects_non_finite_ballast_tank(self):
        payload = to_dict(self.make_game())
        payload["ballast_aft"] = float("nan")
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_unknown_version(self):
        payload = to_dict(self.make_game())
        payload["version"] = 999
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_invalid_torpedo_count(self):
        payload = to_dict(self.make_game())
        payload["torpedoes"] = 999
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_incomplete_waypoint(self):
        payload = to_dict(self.make_game())
        payload['waypoint_y_nm'] = None
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_non_boolean_reverse_gear(self):
        payload = to_dict(self.make_game())
        payload["reverse_gear"] = "reverse"
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_non_boolean_autopilot(self):
        payload = to_dict(self.make_game())
        payload['autopilot'] = 'yes'
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_non_finite_coordinates(self):
        payload = to_dict(self.make_game())
        payload["position_x_nm"] = float("nan")
        with self.assertRaises(SaveError):
            from_dict(payload)



    def test_rejects_resource_outside_range(self):
        payload = to_dict(self.make_game())
        payload["battery_percent"] = 150
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_invalid_propulsion_mode(self):
        payload = to_dict(self.make_game())
        payload["electric_motor"] = "yes"
        with self.assertRaises(SaveError):
            from_dict(payload)


    def test_rejects_invalid_sonar_mode(self):
        payload = to_dict(self.make_game())
        payload["sonar_mode"] = "ACTIVE"
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_invalid_sonar_contact(self):
        payload = to_dict(self.make_game())
        payload["sonar_contacts"][0]["speed"] = 500
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_duplicate_sonar_contact_ids(self):
        payload = to_dict(self.make_game())
        payload["sonar_contacts"][1]["id"] = payload["sonar_contacts"][0]["id"]
        with self.assertRaises(SaveError):
            from_dict(payload)


    def test_rejects_non_string_sonar_mode(self):
        payload = to_dict(self.make_game())
        payload["sonar_mode"] = []
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_rejects_non_string_sonar_contact_kind(self):
        payload = to_dict(self.make_game())
        payload["sonar_contacts"][0]["kind"] = []
        with self.assertRaises(SaveError):
            from_dict(payload)


    def test_rejects_invalid_active_torpedo(self):
        payload = to_dict(self.make_game())
        payload["active_torpedoes"][0]["speed"] = 200
        with self.assertRaises(SaveError):
            from_dict(payload)

    def test_unloadable_state_does_not_replace_good_save(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            data = self.make_game()
            save_game(data, path)
            for captain in ("Borys Karnicki", "x" * 81):
                data.captain = captain
                with self.assertRaises(SaveError):
                    save_game(data, path)
            self.assertEqual(load_game(path).captain, "Jan Grudziński")

    def test_non_utf8_file_is_reported_as_save_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "save.json"
            path.write_bytes(b"\xff\xfe\x00")
            with self.assertRaises(SaveError):
                load_game(path)

    def test_rejects_number_too_large_for_float(self):
        payload = to_dict(self.make_game())
        payload["depth"] = 10 ** 400
        with self.assertRaises(SaveError):
            from_dict(payload)


if __name__ == "__main__":
    unittest.main()
