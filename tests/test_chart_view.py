import math
import unittest

from chart_geometry import aircraft_symbol_segments, visible_chart_contacts, VERTEX, FRAGMENT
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


    def test_map_shader_sources_are_available_to_renderer(self):
        self.assertIn("#version 330", VERTEX)
        self.assertIn("uniform vec2 center", VERTEX)
        self.assertIn("#version 330", FRAGMENT)
        self.assertIn("uniform vec4 tint", FRAGMENT)

    def test_map_only_shows_detected_or_friendly_contacts(self):
        contacts = [
            {"id": "ALLY", "faction": "ALLIED", "detected": False, "sunk": False},
            {"id": "FRIEND", "friendly": True, "detected": False, "sunk": False},
            {"id": "RADAR", "faction": "AXIS", "detected": True, "sunk": False},
            {"id": "HIDDEN", "faction": "AXIS", "detected": False, "sunk": False},
            {"id": "WRECK", "faction": "ALLIED", "detected": True, "sunk": True},
        ]

        visible = visible_chart_contacts(contacts)

        self.assertEqual([item["id"] for item in visible], ["ALLY", "FRIEND", "RADAR"])

    def test_invalid_or_missing_contact_collections_are_ignored(self):
        self.assertEqual(visible_chart_contacts(None), ())
        self.assertEqual(visible_chart_contacts([None, "bad", {"id": "hidden"}]), ())

    def test_3d_patrol_aircraft_geometry_is_finite_and_triangular(self):
        geometry = aircraft()
        self.assertGreater(len(geometry), 500)
        self.assertEqual(len(geometry) % 9, 0)
        self.assertTrue(all(math.isfinite(value) for value in geometry))


if __name__ == "__main__":
    unittest.main()
