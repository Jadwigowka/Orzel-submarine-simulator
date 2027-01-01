import unittest

from damage_geometry import damage_overlay_boxes
from damage_model import (COMPARTMENT_KEYS, advance_compartment_flooding,
                          damage_summary, ensure_damage_state)
from game_core import GameData, apply_damage
from save_system import from_dict, to_dict


class DamageGeometryTests(unittest.TestCase):
    def test_flooding_creates_a_volume_and_visible_surface(self):
        overlays = damage_overlay_boxes(8.5, 15.0, -1.8, 100.0, 50.0)
        kinds = [item[0] for item in overlays]
        self.assertIn("water_volume", kinds)
        self.assertIn("water_surface", kinds)
        self.assertIn("water_ripple", kinds)

        volume = next(item[1] for item in overlays if item[0] == "water_volume")
        self.assertAlmostEqual(volume[4], -1.8 + 0.02 + 0.46)
        self.assertLess(volume[1], volume[4])

    def test_no_flood_geometry_is_created_for_a_dry_compartment(self):
        overlays = damage_overlay_boxes(8.5, 15.0, -1.8, 100.0, 0.0)
        self.assertFalse(any(kind.startswith("water_") for kind, _bounds, _color in overlays))

    def test_hull_breach_is_visible_on_both_sides(self):
        overlays = damage_overlay_boxes(-1.5, 4.0, -1.8, 20.0, 0.0)
        breaches = [bounds for kind, bounds, _color in overlays if kind == "breach"]
        fractures = [bounds for kind, bounds, _color in overlays if kind == "fracture"]
        self.assertEqual(len(breaches), 2)
        self.assertGreater(len(fractures), 2)
        self.assertLess(breaches[0][2], 0.0)
        self.assertGreater(breaches[1][2], 0.0)

    def test_intact_hull_has_no_breach_geometry(self):
        overlays = damage_overlay_boxes(-1.5, 4.0, -1.8, 100.0, 60.0)
        self.assertFalse(any(kind in {"breach", "fracture"} for kind, _bounds, _color in overlays))

    def test_invalid_visual_state_is_safe(self):
        self.assertEqual(damage_overlay_boxes(1.0, 1.0, -1.8, 0, 100), ())
        overlays = damage_overlay_boxes(0.0, 5.0, -1.8, float("nan"), float("inf"))
        self.assertFalse(any(kind in {"breach", "water_volume"} for kind, _bounds, _color in overlays))


class CompartmentDamageTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")

    def test_hit_damages_one_compartment_and_updates_ship_average(self):
        apply_damage(self.data, hull=5.0, flooding=4.0, compartment="bow_torpedo")
        state = ensure_damage_state(self.data)
        self.assertAlmostEqual(self.data.hull_integrity, 95.0)
        self.assertAlmostEqual(self.data.flooding_percent, 4.0)
        self.assertAlmostEqual(state["bow_torpedo"]["integrity"], 70.0)
        self.assertAlmostEqual(state["bow_torpedo"]["flooding"], 24.0)
        self.assertAlmostEqual(state["control_room"]["integrity"], 100.0)
        self.assertAlmostEqual(state["control_room"]["flooding"], 0.0)

    def test_unlocalized_damage_is_distributed_through_the_hull(self):
        apply_damage(self.data, hull=6.0, flooding=12.0)
        state = ensure_damage_state(self.data)
        self.assertTrue(all(state[key]["integrity"] == 94.0 for key in COMPARTMENT_KEYS))
        self.assertTrue(all(state[key]["flooding"] == 12.0 for key in COMPARTMENT_KEYS))
        self.assertAlmostEqual(self.data.hull_integrity, 94.0)
        self.assertAlmostEqual(self.data.flooding_percent, 12.0)

    def test_flooding_spreads_through_adjacent_sections(self):
        apply_damage(self.data, hull=20.0, flooding=20.0, compartment="bow_torpedo")
        before = ensure_damage_state(self.data)["officer_battery"]["flooding"]
        advance_compartment_flooding(self.data, 3600.0, pump_rate=0.0)
        state = ensure_damage_state(self.data)
        self.assertGreater(state["officer_battery"]["flooding"], before)
        average = sum(state[key]["flooding"] for key in COMPARTMENT_KEYS) / len(COMPARTMENT_KEYS)
        self.assertAlmostEqual(self.data.flooding_percent, average)

    def test_compartment_state_survives_save_and_load(self):
        apply_damage(self.data, hull=7.0, flooding=3.0, compartment="diesel_room")
        restored = from_dict(to_dict(self.data))
        original = damage_summary(self.data)
        loaded = damage_summary(restored)
        self.assertEqual(original, loaded)


    def test_apply_damage_rejects_non_numeric_values_with_value_error(self):
        for invalid in ("uszkodzenie", None, object()):
            with self.subTest(value=repr(invalid)):
                with self.assertRaises(ValueError):
                    apply_damage(self.data, hull=invalid)
                with self.assertRaises(ValueError):
                    apply_damage(self.data, flooding=invalid)

    def test_apply_damage_rejects_non_finite_and_negative_values(self):
        for invalid in (float("nan"), float("inf"), float("-inf"), -1.0):
            with self.subTest(value=invalid):
                with self.assertRaises(ValueError):
                    apply_damage(self.data, hull=invalid)
                with self.assertRaises(ValueError):
                    apply_damage(self.data, flooding=invalid)

    def test_invalid_damage_does_not_change_submarine_state(self):
        before_hull = self.data.hull_integrity
        before_flooding = self.data.flooding_percent
        with self.assertRaises(ValueError):
            apply_damage(self.data, hull="NaN", flooding=5.0)
        self.assertEqual(self.data.hull_integrity, before_hull)
        self.assertEqual(self.data.flooding_percent, before_flooding)

    def test_unknown_compartment_is_rejected_without_changing_damage_state(self):
        before = (
            self.data.hull_integrity,
            self.data.flooding_percent,
            self.data.campaign_state.copy(),
        )
        for invalid in ("engine_room", "", [], 42):
            with self.subTest(compartment=invalid):
                with self.assertRaises(ValueError):
                    apply_damage(self.data, hull=10.0, flooding=5.0, compartment=invalid)
        self.assertEqual(self.data.hull_integrity, before[0])
        self.assertEqual(self.data.flooding_percent, before[1])
        self.assertEqual(self.data.campaign_state, before[2])


if __name__ == "__main__":
    unittest.main()
