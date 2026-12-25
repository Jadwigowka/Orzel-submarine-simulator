import unittest

from submarine_interior import _advance_crew_walkers


class CrewMovementTests(unittest.TestCase):
    def test_crew_members_move_along_the_corridor(self):
        walkers = [{"x": 0.0, "direction": 1, "speed": 0.5, "walk_phase": 0.0}]
        _advance_crew_walkers(walkers, 2.0)
        self.assertAlmostEqual(walkers[0]["x"], 1.0)
        self.assertGreater(walkers[0]["walk_phase"], 0.0)

    def test_crew_member_turns_around_at_the_end_of_the_corridor(self):
        walkers = [{"x": 8.9, "direction": 1, "speed": 1.0, "walk_phase": 0.0}]
        _advance_crew_walkers(walkers, 1.0)
        self.assertEqual(walkers[0]["x"], 9.0)
        self.assertEqual(walkers[0]["direction"], -1)

    def test_crew_member_turns_around_at_the_rear(self):
        walkers = [{"x": -8.9, "direction": -1, "speed": 1.0, "walk_phase": 0.0}]
        _advance_crew_walkers(walkers, 1.0)
        self.assertEqual(walkers[0]["x"], -9.0)
        self.assertEqual(walkers[0]["direction"], 1)

    def test_invalid_delta_is_rejected(self):
        with self.assertRaises(ValueError):
            _advance_crew_walkers([], -0.1)


if __name__ == "__main__":
    unittest.main()
