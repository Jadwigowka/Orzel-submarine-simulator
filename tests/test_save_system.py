import tempfile
import unittest
from pathlib import Path

from game_core import GameData, set_engine_state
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
        data.waypoint_x_nm = 18.0
        data.waypoint_y_nm = -7.5
        data.autopilot = True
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
        self.assertEqual(restored.waypoint_x_nm, 18.0)
        self.assertEqual(restored.waypoint_y_nm, -7.5)
        self.assertTrue(restored.autopilot)

    def test_atomic_file_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "save.json"
            save_game(self.make_game(), path)
            restored = load_game(path)
            self.assertEqual(restored.captain, "Jan Grudziński")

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


if __name__ == "__main__":
    unittest.main()
