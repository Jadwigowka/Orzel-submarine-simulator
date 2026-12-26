import unittest

from damage_model import (COMPARTMENT_KEYS, advance_compartment_flooding,
                          damage_summary, ensure_damage_state)
from game_core import GameData, apply_damage
from save_system import from_dict, to_dict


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


if __name__ == "__main__":
    unittest.main()
