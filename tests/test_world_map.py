import math
import unittest

from game_core import GameData
from world_map import (PORTS, _cell, _clear_leg, _port_route_checkpoints, advance_position, advance_rhumb_position, distance_and_bearing, is_sea,
                       port_position, rhumb_bearing, rhumb_distance_nm, sea_route, within_port_safe_zone)


class WorldMapTests(unittest.TestCase):
    def test_european_ports_include_polish_and_major_allied_bases(self):
        for name in ("Gdynia", "Hel", "Rosyth", "Malta", "Brest", "Rotterdam", "Bergen",
                     "Sewastopol", "Stambuł", "Lizbona", "Casablanca",
                     "Reykjavik", "Lorient", "Bordeaux", "Aleksandria", "Cagliari"):
            self.assertIn(name, PORTS)

    def test_port_position_is_valid(self):
        latitude, longitude = port_position("Gdynia")
        self.assertAlmostEqual(latitude, 54.5189)
        self.assertAlmostEqual(longitude, 18.5305)

    def test_routes_from_gdynia_stay_on_water(self):
        for destination in ("Gdańsk", "Scapa Flow", "Świnoujście", "Lizbona"):
            start = port_position("Gdynia")
            goal = port_position(destination)
            route = sea_route(start, goal)
            self.assertIsNotNone(route, destination)
            if destination == "Scapa Flow":
                self.assertIn((58.7000, -1.8000), route)
                self.assertIn((58.8200, -3.0600), route)
            points = [start, *route]
            for segment_index, (first, second) in enumerate(zip(points, points[1:])):
                self.assertTrue(_clear_leg(first, second), (destination, segment_index, first, second))
                distance = rhumb_distance_nm(*first, *second)
                bearing = rhumb_bearing(*first, *second)
                steps = max(1, math.ceil(distance / 0.1))
                for step in range(1, steps + 1):
                    latitude, longitude = advance_rhumb_position(
                        *first, bearing, distance * step / steps
                    )
                    self.assertTrue(
                        is_sea(latitude, longitude),
                        (destination, segment_index, first, second, latitude, longitude),
                    )

    def test_return_routes_from_scapa_flow_and_gdansk_stay_on_water(self):
        for origin in ("Scapa Flow", "Gdańsk"):
            with self.subTest(origin=origin):
                start, goal = port_position(origin), port_position("Gdynia")
                route = sea_route(start, goal)
                self.assertIsNotNone(route, origin)
                if origin == "Scapa Flow":
                    self.assertLess(
                        route.index((58.8200, -3.0600)),
                        route.index((58.7000, -1.8000)),
                    )
                points = [start, *route]
                for segment_index, (first, second) in enumerate(zip(points, points[1:])):
                    self.assertTrue(_clear_leg(first, second), (origin, segment_index, first, second))
                    distance = rhumb_distance_nm(*first, *second)
                    bearing = rhumb_bearing(*first, *second)
                    steps = max(1, math.ceil(distance / 0.05))
                    for step in range(1, steps + 1):
                        latitude, longitude = advance_rhumb_position(
                            *first, bearing, distance * step / steps
                        )
                        self.assertTrue(
                            is_sea(latitude, longitude),
                            (origin, segment_index, first, second, latitude, longitude),
                        )

    def test_gdynia_and_gdansk_routes_follow_both_port_channels(self):
        expected = (
            (54.5362, 18.5317),
            (54.5342, 18.6640),
            (54.4517, 18.6950),
            (54.4083, 18.6667),
            (54.3900, 18.6800),
            (54.3700, 18.6700),
        )
        checkpoints = _port_route_checkpoints(port_position("Gdynia"), port_position("Gdańsk"))
        self.assertIsNotNone(checkpoints)
        route_points = checkpoints[1:-1]
        indices = [route_points.index(point) for point in expected]
        self.assertEqual(indices, sorted(indices))

    def test_scapa_and_gdynia_routes_follow_both_port_channels(self):
        scapa_departure = (
            (58.8200, -3.0600),
            (58.7800, -3.0300),
            (58.7500, -2.9500),
            (58.7000, -2.8000),
            (58.7000, -2.3000),
            (58.7000, -1.8000),
        )
        gdynia_arrival = (
            (54.5342, 18.6640),
            (54.5362, 18.5317),
        )
        checkpoints = _port_route_checkpoints(port_position("Scapa Flow"), port_position("Gdynia"))
        self.assertIsNotNone(checkpoints)
        route_points = checkpoints[1:-1]
        indices = [route_points.index(point) for point in (*scapa_departure, *gdynia_arrival)]
        self.assertEqual(indices, sorted(indices))

    def test_gdynia_scapa_route_uses_hel_and_drogden_waypoints(self):
        hel_departure = (
            (54.7200, 18.9000),
            (54.8500, 18.8590),
            (54.9000, 18.4000),
        )
        sund_northbound = (
            (55.239583, 13.109375),
            (55.39725, 12.87484),
            (55.5167, 12.7167),
            (56.0600, 12.6400),
        )
        checkpoints = _port_route_checkpoints(port_position("Gdynia"), port_position("Scapa Flow"))
        self.assertIsNotNone(checkpoints)
        route_points = checkpoints[1:-1]
        indices = [route_points.index(point) for point in (*hel_departure, *sund_northbound)]
        self.assertEqual(indices, sorted(indices))

    def test_distance_between_gdynia_and_hel_is_short(self):
        distance, bearing = distance_and_bearing(*PORTS["Gdynia"][:2], *PORTS["Hel"][:2])
        self.assertLess(distance, 12)
        self.assertGreaterEqual(bearing, 0)
        self.assertLess(bearing, 360)

    def test_port_safe_zone_uses_scapa_flow_global_coordinates(self):
        data = GameData()
        data.set_boat("orzel")
        data.position_x_nm = 20.0
        data.position_y_nm = 20.0
        data.world_latitude, data.world_longitude = advance_position(
            *PORTS["Scapa Flow"][:2], 90.0, 1.0
        )

        self.assertTrue(within_port_safe_zone(data, 1.5))

        data.world_latitude, data.world_longitude = advance_position(
            *PORTS["Scapa Flow"][:2], 90.0, 2.0
        )
        self.assertFalse(within_port_safe_zone(data, 1.5))

    def test_advance_position_moves_north(self):
        latitude, longitude = advance_position(54.0, 18.0, 0.0, 60.0)
        self.assertGreater(latitude, 54.0)
        self.assertAlmostEqual(longitude, 18.0, places=2)

    def test_rhumb_position_keeps_constant_bearing_and_is_step_independent(self):
        start = (54.5, 18.5)
        direct = advance_rhumb_position(*start, 90.0, 60.0)
        halfway = advance_rhumb_position(*start, 90.0, 30.0)
        stepped = advance_rhumb_position(*halfway, 90.0, 30.0)
        self.assertAlmostEqual(rhumb_bearing(*start, *direct), 90.0, places=7)
        self.assertAlmostEqual(stepped[0], direct[0], places=9)
        self.assertAlmostEqual(stepped[1], direct[1], places=9)

    def test_rhumb_position_moves_north_without_longitude_drift(self):
        latitude, longitude = advance_rhumb_position(54.0, 18.0, 0.0, 60.0)
        self.assertGreater(latitude, 54.0)
        self.assertAlmostEqual(longitude, 18.0, places=9)

    def test_invalid_position_is_rejected(self):
        with self.assertRaises(ValueError):
            advance_position(95.0, 18.0, 0.0, 1.0)

    def test_naval_bases_have_valid_coordinates_and_metadata(self):
        from world_map import NAVAL_BASES
        self.assertIn("Scapa Flow", NAVAL_BASES)
        self.assertIn("Lorient", NAVAL_BASES)
        for name, (latitude, longitude, country, faction, role) in NAVAL_BASES.items():
            with self.subTest(base=name):
                self.assertGreaterEqual(latitude, -90)
                self.assertLessEqual(latitude, 90)
                self.assertGreaterEqual(longitude, -180)
                self.assertLessEqual(longitude, 180)
                self.assertTrue(country)
                self.assertIn(faction, {"ALLIED", "AXIS", "SOVIET", "NEUTRAL"})
                self.assertTrue(role)

    def test_naval_bases_are_valid_navigation_destinations(self):
        from world_map import NAVAL_BASES
        for name, (latitude, longitude, country, faction, role) in NAVAL_BASES.items():
            with self.subTest(base=name):
                self.assertIn(name, PORTS)
                self.assertEqual(port_position(name), (latitude, longitude))

    def test_additional_german_bases_are_available(self):
        from world_map import NAVAL_BASES
        for name in ("Hamburg", "Emden", "Cuxhaven", "Flensburg", "Pillau", "Gdańsk"):
            with self.subTest(base=name):
                self.assertIn(name, NAVAL_BASES)
                self.assertIn(name, PORTS)
                self.assertEqual(NAVAL_BASES[name][3], "AXIS")

    def test_gdynia_control_changes_on_14_september_1939(self):
        from world_map import naval_bases_for_date

        before_naval_port_fall = naval_bases_for_date("1939-09-18")
        naval_port_fall = naval_bases_for_date("1939-09-19")
        before_liberation = naval_bases_for_date("1945-03-27")
        liberation_day = naval_bases_for_date("1945-03-28")

        self.assertEqual(before_naval_port_fall["Gdynia"][3], "ALLIED")
        self.assertEqual(naval_port_fall["Gdynia"][3], "AXIS")
        self.assertEqual(before_liberation["Gdynia"][3], "AXIS")
        self.assertEqual(liberation_day["Gdynia"][3], "SOVIET")

    def test_campaign_map_changes_control_by_month(self):
        from world_map import naval_bases_for_date
        september_1939 = naval_bases_for_date("1939-09-01")
        july_1940 = naval_bases_for_date("1940-07-01")
        self.assertEqual(september_1939["Brest"][3], "NEUTRAL")
        self.assertEqual(july_1940["Brest"][3], "AXIS")
        self.assertEqual(september_1939["Gdynia"][3], "ALLIED")
        self.assertEqual(july_1940["Gdynia"][3], "AXIS")

    def test_campaign_calendar_updates_monthly_and_persists(self):
        from world_map import advance_campaign_calendar, ensure_campaign_calendar
        data = GameData()
        data.campaign_state = {}
        self.assertEqual(ensure_campaign_calendar(data).isoformat(), "1939-09-01")
        self.assertIsNone(advance_campaign_calendar(data, 29 * 86400))
        message = advance_campaign_calendar(data, 2 * 86400)
        self.assertIn("10/1939", message)
        self.assertEqual(data.date, "1939-10-02")
        self.assertEqual(ensure_campaign_calendar(data).isoformat(), "1939-10-02")


if __name__ == "__main__":
    unittest.main()
