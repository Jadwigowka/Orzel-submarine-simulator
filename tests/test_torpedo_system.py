import unittest

from game_core import GameData, initialize_sonar_contacts
from ship_commands import execute
from torpedo_system import ensure_torpedo_state, tube_status


class TorpedoHandlingTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        initialize_sonar_contacts(self.data)

    def test_tubes_start_loaded_but_not_flooded(self):
        status = tube_status(self.data)
        self.assertEqual(status["bow_loaded"], 4)
        self.assertEqual(status["stern_loaded"], 4)
        self.assertEqual(status["flooded"], 0)
        self.assertEqual(status["reserve"], 12)

    def test_cannot_arm_or_fire_before_flooding(self):
        success, message = execute(self.data, "tubes_arm")
        self.assertFalse(success)
        self.assertIn("zalej", message.lower())
        success, message = execute(self.data, "torpedo_fire_forward")
        self.assertFalse(success)
        self.assertEqual(self.data.torpedos_in_magazine, 20)

    def test_flood_arm_fire_and_manual_reload_sequence(self):
        success, _ = execute(self.data, "tubes_flood_forward")
        self.assertTrue(success)
        success, _ = execute(self.data, "tubes_arm")
        self.assertTrue(success)
        success, _ = execute(self.data, "torpedo_fire_forward")
        self.assertTrue(success)
        status = tube_status(self.data)
        self.assertEqual(status["bow_loaded"], 3)
        self.assertEqual(status["bow_flooded"], 3)
        self.assertEqual(status["reserve"], 12)
        self.assertEqual(self.data.torpedos_in_magazine, 19)

        success, _ = execute(self.data, "torpedo_reload_forward")
        self.assertTrue(success)
        status = tube_status(self.data)
        self.assertEqual(status["bow_loaded"], 4)
        self.assertEqual(status["bow_flooded"], 3)
        self.assertEqual(status["reserve"], 11)

        success, _ = execute(self.data, "tubes_flood_forward")
        self.assertTrue(success)
        self.assertEqual(tube_status(self.data)["bow_flooded"], 4)

    def test_reload_requires_spare_torpedo_and_empty_tube(self):
        success, message = execute(self.data, "torpedo_reload_forward")
        self.assertFalse(success)
        self.assertIn("pełne", message.lower())
        self.data.torpedos_in_magazine = 7
        state = ensure_torpedo_state(self.data)
        state["bow_loaded"] = 3
        state["stern_loaded"] = 4
        success, message = execute(self.data, "torpedo_reload_forward")
        self.assertFalse(success)
        self.assertIn("zapas", message.lower())

    def test_stern_tubes_are_handled_independently(self):
        success, _ = execute(self.data, "tubes_flood_aft")
        self.assertTrue(success)
        success, _ = execute(self.data, "tubes_arm")
        self.assertTrue(success)
        success, _ = execute(self.data, "torpedo_fire_aft")
        self.assertTrue(success)
        status = tube_status(self.data)
        self.assertEqual(status["stern_loaded"], 3)
        self.assertEqual(status["bow_loaded"], 4)
        success, _ = execute(self.data, "torpedo_reload_aft")
        self.assertTrue(success)
        self.assertEqual(tube_status(self.data)["stern_loaded"], 4)

    def test_old_save_without_tube_state_migrates_to_loaded_dry_tubes(self):
        self.data.campaign_state.pop("torpedo_tubes", None)
        status = tube_status(self.data)
        self.assertEqual(status["loaded"], 8)
        self.assertEqual(status["flooded"], 0)

    def test_submarine_without_stern_tubes_rejects_stern_operations(self):
        self.data.set_boat("sokol")
        success, _ = execute(self.data, "tubes_flood_aft")
        self.assertFalse(success)
        success, _ = execute(self.data, "torpedo_reload_aft")
        self.assertFalse(success)


if __name__ == "__main__":
    unittest.main()
