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


class StationNavigationTests(unittest.TestCase):
    def setUp(self):
        from interior_layout import STATION_BY_KEY
        self.station = STATION_BY_KEY["deck_gun"]
        self.walkers = [
            {"name": "Marynarz A", "x": -8.0, "z": 0.0, "level": 2},
            {"name": "Marynarz B", "x": 7.0, "z": 1.0, "level": 2},
        ]

    def test_station_task_uses_nearest_unreserved_sailor(self):
        from crew_movement import create_station_movement_task
        task = create_station_movement_task(
            self.walkers, self.station, reserved_indices={1}
        )
        self.assertIsNotNone(task)
        self.assertEqual(task["walker_index"], 0)
        self.assertEqual(task["station_key"], "deck_gun")

    def test_station_task_returns_none_when_all_sailors_are_reserved(self):
        from crew_movement import create_station_movement_task
        self.assertIsNone(create_station_movement_task(
            self.walkers, self.station, reserved_indices={0, 1}
        ))

    def test_station_task_routes_sailors_from_other_levels_through_connectors(self):
        import interior_layout as layout
        from crew_movement import create_station_movement_task

        cases = (
            (0, layout.SPAWN, [(0, 1), (1, 2)]),
            (1, layout.STATION_BY_KEY["hatch"].stand, [(1, 2)]),
        )
        for source_level, start, expected_transitions in cases:
            with self.subTest(source_level=source_level):
                walkers = [{
                    "name": f"Marynarz poziom {source_level}",
                    "x": float(start[0]),
                    "z": float(start[1]),
                    "level": source_level,
                }]
                task = create_station_movement_task(walkers, self.station)
                self.assertIsNotNone(task)

                transitions = [
                    segment for segment in task["segments"]
                    if segment["kind"] == "transition"
                ]
                self.assertEqual(
                    [(item["from_level"], item["to_level"]) for item in transitions],
                    expected_transitions,
                )
                self.assertTrue(all(
                    item["connector"] in ("ladder", "hatch")
                    for item in transitions
                ))

    def test_station_task_rejects_sailors_on_unsupported_levels(self):
        from crew_movement import create_station_movement_task
        self.walkers[0]["level"] = 9
        self.walkers[1]["level"] = -1
        self.assertIsNone(create_station_movement_task(self.walkers, self.station))

    def test_sailor_reaches_deck_station_without_crossing_obstacles(self):
        from crew_movement import (
            advance_station_movement_task,
            create_station_movement_task,
        )
        from interior_layout import is_free
        task = create_station_movement_task(self.walkers, self.station)
        self.assertIsNotNone(task)
        completed = False
        for _ in range(5000):
            completed = advance_station_movement_task(
                self.walkers, task, 0.05
            )
            self.assertTrue(is_free(
                self.walkers[task["walker_index"]]["x"],
                self.walkers[task["walker_index"]]["z"],
                level=2,
            ))
            if completed:
                break
        self.assertTrue(completed)
        walker = self.walkers[task["walker_index"]]
        self.assertAlmostEqual(walker["x"], self.station.stand[0])
        self.assertAlmostEqual(walker["z"], self.station.stand[1])
        self.assertEqual(task["phase"], "complete")

    def test_station_task_rejects_negative_delta(self):
        from crew_movement import (
            advance_station_movement_task,
            create_station_movement_task,
        )
        task = create_station_movement_task(self.walkers, self.station)
        with self.assertRaises(ValueError):
            advance_station_movement_task(self.walkers, task, -0.1)
