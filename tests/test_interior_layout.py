"""Geometria i kolizje wnętrza bez okna graficznego."""
import math
import random
import unittest

import interior_layout as layout


class LayoutTests(unittest.TestCase):
    def test_running_is_faster_than_walking(self):
        self.assertGreater(layout.RUN_SPEED, layout.WALK_SPEED)

    def test_velocity_accelerates_gradually_toward_walk_speed(self):
        velocity = layout.approach_velocity((0.0, 0.0), (layout.WALK_SPEED, 0.0), 18.0, 1 / 60)
        self.assertGreater(velocity[0], 0.0)
        self.assertLess(velocity[0], layout.WALK_SPEED)
        self.assertAlmostEqual(velocity[1], 0.0)

    def test_velocity_decelerates_without_reversing(self):
        velocity = layout.approach_velocity((layout.RUN_SPEED, 0.0), (0.0, 0.0), 22.0, 0.1)
        self.assertGreaterEqual(velocity[0], 0.0)
        self.assertLess(velocity[0], layout.RUN_SPEED)
        self.assertEqual(layout.approach_velocity((0.1, 0.0), (0.0, 0.0), 22.0, 1.0), (0.0, 0.0))

    def test_velocity_accelerates_without_instant_speed_jump(self):
        velocity = layout.approach_velocity((0.0, 0.0), (layout.WALK_SPEED, 0.0), 18.0, 1 / 60)
        self.assertGreater(velocity[0], 0.0)
        self.assertLess(velocity[0], layout.WALK_SPEED)
        self.assertAlmostEqual(velocity[1], 0.0)

    def test_velocity_brakes_without_reversing_or_overshooting(self):
        velocity = layout.approach_velocity((layout.RUN_SPEED, 0.0), (0.0, 0.0), 22.0, 0.1)
        self.assertGreaterEqual(velocity[0], 0.0)
        self.assertLess(velocity[0], layout.RUN_SPEED)
        self.assertAlmostEqual(velocity[1], 0.0)
        self.assertEqual(layout.approach_velocity((0.1, 0.0), (0.0, 0.0), 22.0, 1.0), (0.0, 0.0))

    def test_rooms_are_contiguous_and_in_historical_order(self):
        for left, right in zip(layout.ROOMS, layout.ROOMS[1:]):
            self.assertEqual(left.x1, right.x0)
        names = [room.name for room in layout.ROOMS]
        order = [next(i for i, name in enumerate(names) if word in name)
                 for word in ("RUFOWY", "MASZYNOWNIA", "CENTRALA", "TORPEDOWY")]
        self.assertEqual(order, sorted(order))

    def test_equipment_stays_inside_the_hull_and_its_compartment(self):
        for solid in layout.FURNITURE:
            with self.subTest(solid=solid.name):
                if solid.level:
                    x0, x1, z0, z1 = layout.TOWER_BOUNDS
                else:
                    x0, x1 = -layout.HALF_LENGTH, layout.HALF_LENGTH
                    z0, z1 = -layout.HALF_WIDTH, layout.HALF_WIDTH
                    self.assertFalse(any(solid.x0 < wall + 0.12 and solid.x1 > wall - 0.12
                                         for wall in layout.BULKHEADS))
                self.assertTrue(x0 <= solid.x0 < solid.x1 <= x1 and z0 <= solid.z0 < solid.z1 <= z1)

    def test_equipment_does_not_overlap(self):
        for index, a in enumerate(layout.FURNITURE):
            for b in layout.FURNITURE[index + 1:]:
                if a.level == b.level:
                    self.assertFalse(a.x0 < b.x1 and b.x0 < a.x1 and a.z0 < b.z1 and b.z0 < a.z1,
                                     f"{a.name} / {b.name}")

    def test_main_corridor_is_clear_from_tubes_to_tubes(self):
        x = -13.5
        while x <= 13.5:
            for z in (-0.25, 0.0, 0.25):
                self.assertTrue(layout.is_free(x, z), (x, z))
            x += 0.05

    def test_every_station_can_be_reached_and_used(self):
        for station in layout.STATIONS:
            with self.subTest(station=station.key):
                x, z = station.stand
                self.assertTrue(layout.is_free(x, z, station.level))
                yaw = math.atan2(station.z - z, station.x - x)
                self.assertIs(layout.station_in_reach(x, z, yaw, station.level), station)

    def test_walls_stop_the_player_outside_doorways(self):
        x, _ = layout.move(3.0, 0.9, 5.0, 0.0)
        self.assertLess(x, 4.0)
        x, _ = layout.move(3.0, 0.0, 5.0, 0.0)
        self.assertAlmostEqual(x, 8.0)

    def test_player_slides_along_obstacles(self):
        x, z = layout.move(0.5, -0.6, 0.9, -1.0)
        self.assertGreater(x, 1.0)
        self.assertGreaterEqual(z, -1.0 + layout.PLAYER_RADIUS - 1e-6)

    def test_random_walk_never_enters_solids_and_never_gets_stuck(self):
        rng = random.Random(7)
        for level in (0, 1):
            x, z = layout.SPAWN if level == 0 else layout.STATION_BY_KEY["ladder_down"].stand
            for _ in range(4000):
                angle = rng.random() * math.tau
                step = rng.choice((0.04, 0.6))
                x, z = layout.move(x, z, math.cos(angle) * step, math.sin(angle) * step, level)
                self.assertTrue(layout.is_free(x, z, level), (x, z))
            moved = any(layout.move(x, z, dx, dz, level) != (x, z) for dx, dz in ((.1, 0), (-.1, 0), (0, .1), (0, -.1)))
            self.assertTrue(moved)

    def test_kiosk_and_battle_periscope_columns_block_walking(self):
        self.assertFalse(layout.is_free(1.40, 0.88, level=0))
        self.assertFalse(layout.is_free(1.40, 0.88, level=1))
        self.assertTrue(layout.is_free(-0.10, 0.35, level=1))
        self.assertIsNotNone(layout.STATION_BY_KEY["tower_helm"])
        self.assertIsNotNone(layout.STATION_BY_KEY["combat_periscope"])

    def test_deck_kiosk_and_gun_collisions_match_the_deck_geometry(self):
        self.assertFalse(layout.is_free(0.60, 0.0, level=2))
        self.assertFalse(layout.is_free(8.70, 0.0, level=2))
        self.assertTrue(layout.is_free(8.05, -0.92, level=2))

    def test_kiosk_hatch_stand_is_clear_and_interactable(self):
        hatch = layout.STATION_BY_KEY["hatch"]
        self.assertTrue(layout.is_free(*hatch.stand, level=1))
        self.assertIs(layout.station_in_reach(*hatch.stand, 0.0, level=1), hatch)

    def test_deck_collision_solver_keeps_the_player_outside_the_kiosk(self):
        x, z = layout.move(0.60, -1.20, 0.0, 0.90, level=2)
        self.assertLessEqual(z, -1.20 + 1e-6)
        self.assertTrue(layout.is_free(x, z, level=2))

    def test_deck_collision_solver_keeps_the_player_outside_the_gun(self):
        x, z = layout.move(8.70, -1.20, 0.0, 1.60, level=2)
        self.assertLessEqual(z, -0.90 + 1e-6)
        self.assertTrue(layout.is_free(x, z, level=2))

    def test_deck_pathfinder_reaches_the_gun_without_crossing_its_collision_box(self):
        start = (0.60, -1.20)
        station = layout.STATION_BY_KEY["deck_gun"]
        route = layout.path_to(*start, station)
        self.assertTrue(route)
        current = start
        for waypoint in route:
            distance = math.dist(current, waypoint)
            steps = max(1, math.ceil(distance / 0.035))
            for index in range(1, steps + 1):
                point = (
                    current[0] + (waypoint[0] - current[0]) * index / steps,
                    current[1] + (waypoint[1] - current[1]) * index / steps,
                )
                self.assertTrue(layout.is_free(*point, level=2), point)
            current = waypoint
        self.assertAlmostEqual(current[0], station.stand[0], delta=0.01)
        self.assertAlmostEqual(current[1], station.stand[1], delta=0.01)

    def test_deck_pathfinder_reaches_gun_without_crossing_its_collision_box(self):
        start = (0.60, -1.20)
        station = layout.STATION_BY_KEY["deck_gun"]
        route = layout.path_to(*start, station)
        self.assertTrue(route)
        current = start
        for waypoint in route:
            distance = math.dist(current, waypoint)
            steps = max(1, math.ceil(distance / 0.035))
            for index in range(1, steps + 1):
                point = (
                    current[0] + (waypoint[0] - current[0]) * index / steps,
                    current[1] + (waypoint[1] - current[1]) * index / steps,
                )
                self.assertTrue(layout.is_free(*point, level=2), point)
            current = waypoint
        self.assertAlmostEqual(current[0], station.stand[0], delta=0.01)
        self.assertAlmostEqual(current[1], station.stand[1], delta=0.01)

    def test_deck_pathfinder_routes_around_the_kiosk(self):
        start = (0.60, 1.24)
        goal = layout.STATION_BY_KEY["deck_hatch"].stand
        route = layout.path_to(*start, layout.STATION_BY_KEY["deck_hatch"])
        self.assertTrue(route)
        current = start
        for waypoint in route:
            distance = math.dist(current, waypoint)
            steps = max(1, math.ceil(distance / 0.04))
            for index in range(1, steps + 1):
                point = (
                    current[0] + (waypoint[0] - current[0]) * index / steps,
                    current[1] + (waypoint[1] - current[1]) * index / steps,
                )
                self.assertTrue(layout.is_free(*point, level=2), point)
            current = waypoint
        self.assertAlmostEqual(current[0], goal[0], delta=0.01)
        self.assertAlmostEqual(current[1], goal[1], delta=0.01)

    def test_player_inside_an_obstacle_is_released(self):
        for solid in layout.FURNITURE:
            x, z = layout.nearest_free((solid.x0 + solid.x1) / 2, (solid.z0 + solid.z1) / 2, solid.level)
            self.assertTrue(layout.is_free(x, z, solid.level), solid.name)


if __name__ == "__main__":
    unittest.main()
