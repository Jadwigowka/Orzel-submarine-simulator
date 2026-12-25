import unittest

from world_map import PORTS, advance_position, distance_and_bearing, port_position


class WorldMapTests(unittest.TestCase):
    def test_european_ports_include_polish_and_major_allied_bases(self):
        for name in ("Gdynia", "Hel", "Rosyth", "Malta", "Brest", "Rotterdam", "Bergen"):
            self.assertIn(name, PORTS)

    def test_port_position_is_valid(self):
        latitude, longitude = port_position("Gdynia")
        self.assertAlmostEqual(latitude, 54.5189)
        self.assertAlmostEqual(longitude, 18.5305)

    def test_distance_between_gdynia_and_hel_is_short(self):
        distance, bearing = distance_and_bearing(*PORTS["Gdynia"][:2], *PORTS["Hel"][:2])
        self.assertLess(distance, 12)
        self.assertGreaterEqual(bearing, 0)
        self.assertLess(bearing, 360)

    def test_advance_position_moves_north(self):
        latitude, longitude = advance_position(54.0, 18.0, 0.0, 60.0)
        self.assertGreater(latitude, 54.0)
        self.assertAlmostEqual(longitude, 18.0, places=2)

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


if __name__ == "__main__":
    unittest.main()
