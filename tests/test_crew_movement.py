"""Testy ruchu załogi podczas ręcznego przeładowywania torped."""
import unittest

from crew_movement import (
    advance_crew_walkers,
    advance_torpedo_reload_task,
    create_torpedo_reload_task,
)


class TorpedoReloadCrewTests(unittest.TestCase):
    def setUp(self):
        self.walkers = [
            {"name": "Marynarz A", "x": -5.0, "z": 0.2, "direction": 1, "speed": 0.5},
            {"name": "Marynarz B", "x": 10.0, "z": -0.2, "direction": -1, "speed": 0.5},
        ]

    def test_assigns_nearest_sailor_to_bow_storage(self):
        task = create_torpedo_reload_task(self.walkers, "bow")
        self.assertEqual(task["walker_index"], 1)
        self.assertEqual(task["side"], "bow")

    def test_assigns_nearest_sailor_to_stern_storage(self):
        task = create_torpedo_reload_task(self.walkers, "stern")
        self.assertEqual(task["walker_index"], 0)

    def test_no_sailor_means_no_reload_task(self):
        self.assertIsNone(create_torpedo_reload_task([], "bow"))

    def test_reload_skips_sailors_reserved_by_scheduler(self):
        task = create_torpedo_reload_task(self.walkers, "bow", reserved_indices={1})
        self.assertEqual(task["walker_index"], 0)

    def test_reload_returns_none_when_every_sailor_is_reserved(self):
        self.assertIsNone(create_torpedo_reload_task(
            self.walkers, "bow", reserved_indices={0, 1}
        ))

    def test_reserved_sailor_is_not_moved_by_regular_patrol(self):
        before = self.walkers[1]["x"]
        advance_crew_walkers(self.walkers, 1.0, reserved_indices={1})
        self.assertEqual(self.walkers[1]["x"], before)
        self.assertNotEqual(self.walkers[0]["x"], -5.0)

    def test_bow_reload_walks_to_storage_carries_and_finishes_at_tube(self):
        task = create_torpedo_reload_task(self.walkers, "bow")
        phases = set()
        for _ in range(2000):
            phases.add(task["phase"])
            if advance_torpedo_reload_task(self.walkers, task, 0.05):
                break
        self.assertEqual(task["phase"], "complete")
        self.assertTrue({"to_storage", "pickup", "carry", "insert"}.issubset(phases))
        walker = self.walkers[task["walker_index"]]
        self.assertAlmostEqual(walker["x"], 13.1)
        self.assertFalse(walker.get("carrying_torpedo", False))

    def test_stern_reload_finishes_at_stern_tubes(self):
        task = create_torpedo_reload_task(self.walkers, "stern")
        for _ in range(1000):
            if advance_torpedo_reload_task(self.walkers, task, 0.05):
                break
        self.assertEqual(task["phase"], "complete")
        self.assertAlmostEqual(self.walkers[task["walker_index"]]["x"], -13.1)

    def test_invalid_delta_is_rejected(self):
        task = create_torpedo_reload_task(self.walkers, "bow")
        with self.assertRaises(ValueError):
            advance_torpedo_reload_task(self.walkers, task, -0.1)


if __name__ == "__main__":
    unittest.main()
