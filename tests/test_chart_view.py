import math
import unittest

from chart_geometry import aircraft_symbol_segments
from ship_models import aircraft


class TacticalMapAircraftTests(unittest.TestCase):
    def test_northbound_aircraft_points_up(self):
        fuselage, _wings, _tail = aircraft_symbol_segments(50.0, 60.0, 0.0)
        nose, tail = fuselage
        self.assertAlmostEqual(nose[0], tail[0])
        self.assertGreater(nose[1], tail[1])

    def test_eastbound_aircraft_points_right(self):
        fuselage, _wings, _tail = aircraft_symbol_segments(50.0, 60.0, 90.0)
        nose, tail = fuselage
        self.assertGreater(nose[0], tail[0])
        self.assertAlmostEqual(nose[1], tail[1])

    def test_symbol_has_fuselage_main_wing_and_tailplane(self):
        segments = aircraft_symbol_segments(0.0, 0.0, 225.0, 12.0)
        self.assertEqual(len(segments), 3)
        self.assertGreater(math.dist(*segments[1]), math.dist(*segments[2]))

    def test_invalid_symbol_dimensions_are_ignored(self):
        self.assertEqual(aircraft_symbol_segments(0.0, 0.0, 90.0, 0.0), ())
        self.assertEqual(aircraft_symbol_segments(float("nan"), 0.0, 90.0), ())

    def test_3d_patrol_aircraft_geometry_is_finite_and_triangular(self):
        geometry = aircraft()
        self.assertGreater(len(geometry), 500)
        self.assertEqual(len(geometry) % 9, 0)
        self.assertTrue(all(math.isfinite(value) for value in geometry))


if __name__ == "__main__":
    unittest.main()
