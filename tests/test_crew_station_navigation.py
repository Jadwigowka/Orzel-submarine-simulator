"""Regresje nawigacji NPC do stanowisk (Z-11), niezależne od Arcade."""
import math
import unittest

import interior_layout as layout
from crew_movement import (
    advance_crew_walkers,
    advance_station_movement_task,
    create_station_movement_task,
)


class StationNavigationRegressionTests(unittest.TestCase):
    def _walkers_for(self, station_key, start):
        station = layout.STATION_BY_KEY[station_key]
        return station, [{
            "name": "Marynarz testowy",
            "x": float(start[0]),
            "z": float(start[1]),
            "level": station.level,
            "walk_phase": 0.0,
            "direction": -1,
        }]

    def _assert_route_is_clear(self, start, route, level):
        current = start
        for waypoint in route:
            distance = math.dist(current, waypoint)
            steps = max(1, math.ceil(distance / 0.03))
            for step in range(1, steps + 1):
                point = (
                    current[0] + (waypoint[0] - current[0]) * step / steps,
                    current[1] + (waypoint[1] - current[1]) * step / steps,
                )
                self.assertTrue(
                    layout.is_free(*point, level=level),
                    f"Trasa weszła w przeszkodę na poziomie {level}: {point}",
                )
            current = waypoint

    def test_routes_are_collision_free_on_interior_kiosk_and_deck(self):
        cases = (
            ("ballast", layout.SPAWN),
            ("tower_helm", layout.STATION_BY_KEY["ladder_down"].stand),
            ("deck_gun", (0.60, -1.20)),
        )
        for station_key, start in cases:
            with self.subTest(station=station_key):
                station = layout.STATION_BY_KEY[station_key]
                route = layout.path_to(start[0], start[1], station)
                self.assertTrue(route)
                self._assert_route_is_clear(start, route, station.level)

    def test_task_reaches_station_on_each_level_without_overshooting(self):
        cases = (
            ("ballast", layout.SPAWN),
            ("tower_helm", layout.STATION_BY_KEY["ladder_down"].stand),
            ("deck_gun", (0.60, -1.20)),
        )
        for station_key, start in cases:
            with self.subTest(station=station_key):
                station, walkers = self._walkers_for(station_key, start)
                task = create_station_movement_task(walkers, station)
                self.assertIsNotNone(task)
                completed = False
                for _ in range(6000):
                    completed = advance_station_movement_task(walkers, task, 0.05)
                    walker = walkers[task["walker_index"]]
                    self.assertTrue(layout.is_free(
                        walker["x"], walker["z"], level=station.level
                    ))
                    if completed:
                        break
                self.assertTrue(completed)
                self.assertEqual(task["phase"], "complete")
                self.assertAlmostEqual(walkers[0]["x"], station.stand[0], places=6)
                self.assertAlmostEqual(walkers[0]["z"], station.stand[1], places=6)

    def test_large_delta_time_stops_exactly_at_station(self):
        station, walkers = self._walkers_for("deck_gun", (0.60, -1.20))
        task = create_station_movement_task(walkers, station)
        self.assertTrue(advance_station_movement_task(walkers, task, 1000.0))
        self.assertEqual(
            (walkers[0]["x"], walkers[0]["z"]),
            (station.stand[0], station.stand[1]),
        )

    def test_walk_animation_and_facing_update_during_travel(self):
        station, walkers = self._walkers_for("radio", (-0.40, 0.0))
        task = create_station_movement_task(walkers, station)
        self.assertIsNotNone(task)
        advance_station_movement_task(walkers, task, 0.25)
        self.assertGreater(walkers[0]["walk_phase"], 0.0)
        self.assertEqual(walkers[0]["direction"], 1)

    def test_task_is_immediately_complete_when_sailor_is_at_station(self):
        station = layout.STATION_BY_KEY["deck_gun"]
        walkers = [{
            "x": station.stand[0],
            "z": station.stand[1],
            "level": station.level,
            "walk_phase": 1.0,
        }]
        task = create_station_movement_task(walkers, station)
        self.assertIsNotNone(task)
        self.assertEqual(task["phase"], "complete")
        self.assertTrue(advance_station_movement_task(walkers, task, 0.0))
        self.assertEqual(walkers[0]["walk_phase"], 1.0)

    def test_sailor_on_level_zero_gets_a_route_to_the_deck_through_ladders(self):
        station = layout.STATION_BY_KEY["deck_gun"]
        walkers = [{
            "crew_id": "sailor-1",
            "x": layout.SPAWN[0],
            "z": layout.SPAWN[1],
            "level": 0,
            "walk_phase": 0.0,
        }]
        task = create_station_movement_task(walkers, station)
        self.assertIsNotNone(task)
        transitions = [
            segment for segment in task["segments"]
            if segment["kind"] == "transition"
        ]
        self.assertEqual(
            [(item["from_level"], item["to_level"]) for item in transitions],
            [(0, 1), (1, 2)],
        )
        self.assertEqual(
            [item["connector"] for item in transitions],
            ["ladder", "hatch"],
        )

    def test_cross_level_route_uses_animated_transitions_without_teleporting(self):
        station = layout.STATION_BY_KEY["deck_gun"]
        walkers = [{
            "x": layout.SPAWN[0],
            "z": layout.SPAWN[1],
            "level": 0,
            "walk_phase": 0.0,
        }]
        task = create_station_movement_task(walkers, station)
        self.assertIsNotNone(task)
        saw_transition = False
        previous = (walkers[0]["x"], walkers[0]["z"])
        completed = False
        for _ in range(12000):
            old_level = walkers[0]["level"]
            completed = advance_station_movement_task(
                walkers, task, 0.05, other_walkers=walkers
            )
            walker = walkers[0]
            current = (walker["x"], walker["z"])
            self.assertLessEqual(math.dist(previous, current), 0.09)
            if walker.get("transition"):
                saw_transition = True
                self.assertEqual(walker["level"], old_level)
            if walker["level"] != old_level:
                self.assertFalse(walker.get("transition"))
            previous = current
            if completed:
                break
        self.assertTrue(saw_transition)
        self.assertTrue(completed)
        self.assertEqual(walkers[0]["level"], 2)
        self.assertEqual(task["phase"], "complete")
        self.assertAlmostEqual(walkers[0]["x"], station.stand[0], places=6)
        self.assertAlmostEqual(walkers[0]["z"], station.stand[1], places=6)

    def test_cross_level_route_can_return_from_deck_to_interior(self):
        station = layout.STATION_BY_KEY["ballast"]
        walkers = [{
            "x": layout.STATION_BY_KEY["deck_hatch"].stand[0],
            "z": layout.STATION_BY_KEY["deck_hatch"].stand[1],
            "level": 2,
            "walk_phase": 0.0,
        }]
        task = create_station_movement_task(walkers, station)
        self.assertIsNotNone(task)
        transitions = [
            segment for segment in task["segments"]
            if segment["kind"] == "transition"
        ]
        self.assertEqual(
            [(item["from_level"], item["to_level"]) for item in transitions],
            [(2, 1), (1, 0)],
        )
        completed = False
        for _ in range(12000):
            completed = advance_station_movement_task(
                walkers, task, 0.05, other_walkers=walkers
            )
            if completed:
                break
        self.assertTrue(completed)
        self.assertEqual(walkers[0]["level"], 0)
        self.assertAlmostEqual(walkers[0]["x"], station.stand[0], places=6)
        self.assertAlmostEqual(walkers[0]["z"], station.stand[1], places=6)

    def test_changing_level_cancels_the_route_without_moving_sailor(self):
        station, walkers = self._walkers_for("deck_gun", (0.60, -1.20))
        task = create_station_movement_task(walkers, station)
        before = (walkers[0]["x"], walkers[0]["z"])
        walkers[0]["level"] = 1
        self.assertFalse(advance_station_movement_task(walkers, task, 1.0))
        self.assertEqual(task["phase"], "cancelled")
        self.assertEqual((walkers[0]["x"], walkers[0]["z"]), before)

    def _runtime_renderer(self, station_key="ballast"):
        from submarine_interior import SubmarineInteriorRenderer
        from crew_task_scheduler import CrewTaskScheduler

        renderer = SubmarineInteriorRenderer.__new__(SubmarineInteriorRenderer)
        renderer.crew_walkers = [{
            "crew_id": "sailor-1",
            "name": "Marynarz runtime",
            "x": -8.0,
            "z": 0.0,
            "level": 0,
            "direction": 1,
            "walk_phase": 0.0,
        }]
        renderer.crew_walker_by_id = {"sailor-1": 0}
        renderer.crew_scheduler = CrewTaskScheduler(crew={"sailor-1": {}})
        renderer.game_data = None
        renderer.message = ""
        renderer.message_timer = 0.0
        renderer.mode = "first"
        renderer.level = 0
        renderer.position = [0.0, 0.0, 0.0]
        renderer.deck_gun_recoil = 0.0
        renderer.torpedo_reload_task = None
        renderer.hatch_angle = 0.0
        renderer.hatch_target = 0.0
        renderer.hatch_exit_pending = False
        renderer.hatch_entry_pending = False
        renderer.ladder_transition = None
        renderer.deck_entry_remaining = 0.0
        renderer.active_station = "ballast"
        renderer.inventory_open = False
        renderer.move_velocity = [0.0, 0.0]
        renderer.is_moving = False
        renderer.is_running = False
        return renderer

    def test_station_movement_waits_instead_of_overlapping_another_sailor(self):
        walkers = [
            {"x": 0.0, "z": 0.0, "level": 0, "walk_phase": 0.0},
            {"x": 0.4, "z": 0.0, "level": 0, "walk_phase": 0.0},
        ]
        task = {
            "walker_index": 0,
            "level": 0,
            "path": [[1.0, 0.0]],
            "waypoint_index": 0,
            "target": [1.0, 0.0],
            "speed": 1.0,
            "phase": "moving",
        }
        self.assertFalse(advance_station_movement_task(
            walkers, task, 0.1, other_walkers=walkers
        ))
        self.assertEqual((walkers[0]["x"], walkers[0]["z"]), (0.0, 0.0))

        walkers[1]["x"] = -1.0
        self.assertFalse(advance_station_movement_task(
            walkers, task, 0.1, other_walkers=walkers
        ))
        self.assertGreater(walkers[0]["x"], 0.0)

    def test_renderer_runtime_dispatches_and_completes_station_navigation(self):
        renderer = self._runtime_renderer()
        task_id = renderer.queue_crew_to_station("ballast")
        self.assertIsNotNone(task_id)

        for _ in range(1200):
            renderer.update(0.05, set())
            if renderer.crew_scheduler.tasks[task_id]["state"] == "completed":
                break

        task = renderer.crew_scheduler.tasks[task_id]
        walker = renderer.crew_walkers[0]
        station = layout.STATION_BY_KEY["ballast"]
        self.assertEqual(task["state"], "completed")
        self.assertEqual(task["metadata"]["occupant_crew_id"], "sailor-1")
        self.assertEqual(walker["station_key"], "ballast")
        self.assertAlmostEqual(walker["x"], station.stand[0], places=6)
        self.assertAlmostEqual(walker["z"], station.stand[1], places=6)
        self.assertTrue(layout.is_free(walker["x"], walker["z"], level=0))
        self.assertEqual(renderer._reserved_crew_walker_indices(), {0})
        before = (walker["x"], walker["z"])
        advance_crew_walkers(
            renderer.crew_walkers, 1.0,
            reserved_indices=renderer._reserved_crew_walker_indices(),
        )
        self.assertEqual((walker["x"], walker["z"]), before)

    def test_runtime_restores_occupied_station_after_campaign_load(self):
        from crew_task_scheduler import CrewTaskScheduler

        renderer = self._runtime_renderer()
        task_id = renderer.queue_crew_to_station("ballast")
        for _ in range(1200):
            renderer.update(0.05, set())
            if renderer.crew_scheduler.tasks[task_id]["state"] == "completed":
                break

        restored = self._runtime_renderer()
        restored.crew_scheduler = CrewTaskScheduler.from_dict(
            {"sailor-1": {}}, renderer.crew_scheduler.to_dict()
        )
        restored._restore_station_movement_tasks()
        walker = restored.crew_walkers[0]
        self.assertEqual(walker["station_key"], "ballast")
        self.assertEqual(restored._reserved_crew_walker_indices(), {0})
        self.assertAlmostEqual(walker["x"], layout.STATION_BY_KEY["ballast"].stand[0])
        self.assertAlmostEqual(walker["z"], layout.STATION_BY_KEY["ballast"].stand[1])

    def test_runtime_keeps_a_station_reserved_after_arrival(self):
        renderer = self._runtime_renderer()
        first_id = renderer.queue_crew_to_station("ballast")
        for _ in range(1200):
            renderer.update(0.05, set())
            if renderer.crew_scheduler.tasks[first_id]["state"] == "completed":
                break

        second_id = renderer.queue_crew_to_station("ballast")
        renderer.update(0.05, set())
        self.assertEqual(renderer.crew_scheduler.tasks[first_id]["state"], "completed")
        self.assertEqual(renderer.crew_scheduler.tasks[second_id]["state"], "queued")
        self.assertEqual(renderer.crew_scheduler.tasks[first_id]["metadata"]["occupying"], True)

    def test_dispatch_respects_existing_shared_scheduler_reservations(self):
        renderer = self._runtime_renderer()
        renderer.crew_walkers.append({
            "crew_id": "sailor-2",
            "name": "Drugi marynarz",
            "x": -9.0,
            "z": 0.0,
            "level": 0,
            "direction": 1,
            "walk_phase": 0.0,
        })
        renderer.crew_walker_by_id["sailor-2"] = 1
        renderer.crew_scheduler.crew["sailor-2"] = {}
        renderer.crew_scheduler.add_task("existing-repair", "repair", "pump")
        renderer.crew_scheduler.assign("existing-repair", "sailor-1")
        renderer.crew_scheduler.start("existing-repair")

        station_task = renderer.queue_crew_to_station("ballast")
        renderer.update(0.05, set())

        scheduled = renderer.crew_scheduler.tasks[station_task]
        self.assertEqual(scheduled["state"], "running")
        self.assertEqual(scheduled["assigned_crew_id"], "sailor-2")
        self.assertEqual(renderer.crew_scheduler.reservations["sailor-1"], "existing-repair")
        self.assertEqual(renderer.crew_scheduler.reservations["sailor-2"], station_task)

    def test_runtime_dispatches_from_level_zero_to_kiosk_and_returns(self):
        renderer = self._runtime_renderer()
        outbound_id = renderer.queue_crew_to_station("tower_helm")
        self.assertIsNotNone(outbound_id)
        for _ in range(12000):
            renderer.update(0.05, set())
            if renderer.crew_scheduler.tasks[outbound_id]["state"] == "completed":
                break

        walker = renderer.crew_walkers[0]
        self.assertEqual(renderer.crew_scheduler.tasks[outbound_id]["state"], "completed")
        self.assertEqual(walker["level"], 1)
        self.assertEqual(walker["station_key"], "tower_helm")
        self.assertNotIn("sailor-1", renderer.crew_scheduler.reservations)

        return_id = renderer.queue_crew_to_station("ballast")
        for _ in range(12000):
            renderer.update(0.05, set())
            if renderer.crew_scheduler.tasks[return_id]["state"] == "completed":
                break

        self.assertEqual(renderer.crew_scheduler.tasks[return_id]["state"], "completed")
        self.assertEqual(renderer.crew_walkers[0]["level"], 0)
        self.assertEqual(renderer.crew_walkers[0]["station_key"], "ballast")
        self.assertFalse(renderer.crew_scheduler.tasks[outbound_id]["metadata"]["occupying"])
        self.assertEqual(renderer.crew_scheduler.reservations, {})

    def test_runtime_dispatches_from_level_zero_to_deck_and_returns(self):
        renderer = self._runtime_renderer()
        outbound_id = renderer.queue_crew_to_station("deck_gun")
        self.assertIsNotNone(outbound_id)
        for _ in range(16000):
            renderer.update(0.05, set())
            if renderer.crew_scheduler.tasks[outbound_id]["state"] == "completed":
                break

        walker = renderer.crew_walkers[0]
        self.assertEqual(renderer.crew_scheduler.tasks[outbound_id]["state"], "completed")
        self.assertEqual(walker["level"], 2)
        self.assertEqual(walker["station_key"], "deck_gun")
        self.assertNotIn("sailor-1", renderer.crew_scheduler.reservations)

        return_id = renderer.queue_crew_to_station("ballast")
        for _ in range(16000):
            renderer.update(0.05, set())
            if renderer.crew_scheduler.tasks[return_id]["state"] == "completed":
                break

        self.assertEqual(renderer.crew_scheduler.tasks[return_id]["state"], "completed")
        self.assertEqual(renderer.crew_walkers[0]["level"], 0)
        self.assertEqual(renderer.crew_walkers[0]["station_key"], "ballast")
        self.assertEqual(renderer.crew_scheduler.reservations, {})

    def test_runtime_restores_an_in_progress_ladder_transition_after_save_load(self):
        from crew_task_scheduler import CrewTaskScheduler

        renderer = self._runtime_renderer()
        task_id = renderer.queue_crew_to_station("tower_helm")
        for _ in range(12000):
            renderer.update(0.05, set())
            movement = renderer.crew_scheduler.tasks[task_id]["metadata"].get("movement", {})
            segment_index = movement.get("segment_index", 0)
            segments = movement.get("segments", [])
            if (segment_index < len(segments)
                    and segments[segment_index].get("kind") == "transition"
                    and segments[segment_index].get("elapsed", 0.0) > 0.1):
                break

        saved = renderer.crew_scheduler.to_dict()
        restored = self._runtime_renderer()
        restored.crew_scheduler = CrewTaskScheduler.from_dict(
            {"sailor-1": {}}, saved
        )
        restored._restore_station_movement_tasks()
        walker = restored.crew_walkers[0]
        self.assertEqual(walker["level"], 0)
        self.assertEqual(walker["transition"]["from_level"], 0)
        self.assertEqual(walker["transition"]["to_level"], 1)
        self.assertGreater(walker["transition"]["progress"], 0.0)
        self.assertLess(walker["transition"]["progress"], 1.0)

    def test_invalid_delta_time_is_rejected(self):
        for delta_time in (-0.1, float("nan"), float("inf")):
            with self.subTest(delta_time=delta_time):
                station, walkers = self._walkers_for("deck_gun", (0.60, -1.20))
                task = create_station_movement_task(walkers, station)
                with self.assertRaises(ValueError):
                    advance_station_movement_task(walkers, task, delta_time)


if __name__ == "__main__":
    unittest.main()
