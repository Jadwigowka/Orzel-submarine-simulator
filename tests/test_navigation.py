"""Trasy morskie, zmiana portu odniesienia i przeliczanie układów współrzędnych."""
import unittest

from game_core import GameData, autopilot_goal, initialize_sonar_contacts
from world_map import (PORTS, SEA_GRID, _cell, _cell_point, _nearest_sea_cell, _sea, distance_and_bearing, dock_at, ensure_world_position, inverse_mercator, is_sea,
                       local_to_world, mercator, nearby_port, port_position, rhumb_bearing, sea_route, world_to_local)


def on_land_nm(start, goal):
    """Ile mil trasy leży na lądzie, z pominięciem samych podejść do portów."""
    total, position = 0, start
    for point in sea_route(start, goal):
        samples = max(1, int(distance_and_bearing(*position, *point)[0]))
        (x1, y1), (x2, y2) = mercator(*position), mercator(*point)
        for i in range(samples + 1):
            here = inverse_mercator(x1 + (x2 - x1) * i / samples, y1 + (y2 - y1) * i / samples)
            if min(distance_and_bearing(*here, *end)[0] for end in (start, goal)) > 12 and not is_sea(*here):
                total += 1
        position = point
    return total


class SeaRouteTests(unittest.TestCase):
    def test_nearest_coarse_sea_cells_exist_for_swinoujscie_and_lisbon(self):
        for name in ("Świnoujście", "Lizbona"):
            with self.subTest(port=name):
                self.assertIsNotNone(_nearest_sea_cell(port_position(name)))

    def test_every_port_is_at_sea_and_reachable_from_gdynia(self):
        for name, (latitude, longitude, _country) in PORTS.items():
            with self.subTest(port=name):
                if not is_sea(latitude, longitude):
                    nearest_cell = _nearest_sea_cell((latitude, longitude), limit=6)
                    nearest_point = _cell_point(nearest_cell) if nearest_cell else None
                    cell = _cell(latitude, longitude)
                    cell_value = _sea()[cell[0] * SEA_GRID[5] + cell[1]] if cell else None
                    self.fail(
                        f"{name}: point {(latitude, longitude)} is land; cell={cell}, "
                        f"coarse_value={cell_value}, nearest_water_cell={nearest_cell}, "
                        f"nearest_water_point={nearest_point}"
                    )
                route = sea_route(port_position("Gdynia"), (latitude, longitude))
                self.assertIsNotNone(route)
                self.assertEqual(route[-1], (latitude, longitude))

    def test_route_to_scapa_flow_uses_the_sound_and_avoids_land(self):
        start, goal = port_position("Gdynia"), port_position("Scapa Flow")
        points = [start, *sea_route(start, goal)]
        length = sum(distance_and_bearing(*a, *b)[0] for a, b in zip(points, points[1:]))
        self.assertLess(on_land_nm(start, goal), 3)
        self.assertGreater(length, 780)
        self.assertLess(length, 880)

    def test_open_sea_leg_is_direct(self):
        self.assertEqual(sea_route((57.0, 2.0), (58.0, 3.0)), [(58.0, 3.0)])

    def test_known_land_and_sea(self):
        for point in ((52.2, 21.0), (51.5, -0.6), (48.8, 2.3), (54.70, 18.70)):
            self.assertFalse(is_sea(*point), point)
        for point in ((55.5, 18.5), (57.0, 3.0), (45.0, -8.0), (54.52, 18.95)):
            self.assertTrue(is_sea(*point), point)

    def test_rhumb_bearing_is_compass(self):
        self.assertAlmostEqual(rhumb_bearing(54, 18, 55, 18), 0.0)
        self.assertAlmostEqual(rhumb_bearing(54, 18, 54, 19), 90.0)
        self.assertAlmostEqual(rhumb_bearing(54, 18, 54, 17), 270.0)


class HarbourChangeTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        self.data.current_port = "Gdynia"
        ensure_world_position(self.data)
        initialize_sonar_contacts(self.data)

    def test_local_and_world_coordinates_are_inverse(self):
        point = local_to_world(self.data, 12.0, -7.0)
        for value, expected in zip(world_to_local(self.data, *point), (12.0, -7.0)):
            self.assertAlmostEqual(value, expected, places=2)

    def test_docking_keeps_the_real_position_of_contacts(self):
        contact = self.data.sonar_contacts[0]
        before = local_to_world(self.data, contact["x_nm"], contact["y_nm"])
        dock_at(self.data, "Hel")
        after = local_to_world(self.data, contact["x_nm"], contact["y_nm"])
        self.assertLess(distance_and_bearing(*before, *after)[0], 0.3)
        self.assertEqual(self.data.current_port, "Hel")

    def test_nearby_port_only_reports_a_new_port(self):
        self.assertIsNone(nearby_port(self.data))
        self.data.world_latitude, self.data.world_longitude = port_position("Hel")
        self.assertEqual(nearby_port(self.data), "Hel")

    def test_autopilot_leaves_the_quay_when_the_goal_is_behind_the_port(self):
        self.assertNotEqual(autopilot_goal(self.data, (-4.0, 0.0)), (-4.0, 0.0))
        self.assertEqual(autopilot_goal(self.data, (4.0, 0.0)), (4.0, 0.0))


if __name__ == "__main__":
    unittest.main()
