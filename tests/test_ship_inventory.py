import unittest

from game_core import GameData
from ship_inventory import (add_item, advance_personal_weapon, advance_personal_weapon_visual,
                             consume_item, ensure_inventory, equip_vis, fire_vis,
                             inventory_items, reload_vis, weapon_state)


class ShipInventoryTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()

    def test_inventory_is_created_and_contains_equipment(self):
        inventory = ensure_inventory(self.data)
        self.assertEqual(inventory["pistolety VIS"], 12)
        self.assertEqual(inventory["apteczki"], 4)
        self.assertEqual(inventory["miny morskie"], 8)

    def test_inventory_survives_reinitialization(self):
        inventory = ensure_inventory(self.data)
        inventory["apteczki"] = 2
        self.assertEqual(ensure_inventory(self.data)["apteczki"], 2)

    def test_consumption_checks_stock(self):
        self.assertTrue(consume_item(self.data, "apteczki", 2))
        self.assertEqual(ensure_inventory(self.data)["apteczki"], 2)
        self.assertFalse(consume_item(self.data, "apteczki", 3))

    def test_add_item_and_sorted_display(self):
        add_item(self.data, "apteczki", 3)
        self.assertEqual(ensure_inventory(self.data)["apteczki"], 7)
        names = [name for name, _ in inventory_items(self.data)]
        self.assertEqual(names, sorted(names))

    def test_each_item_has_a_single_counter(self):
        from campaign_management import buy_supply, ensure_campaign_data, field_repair, repair_system, treat_crew
        from mine_warfare import deploy_minefield
        data = self.data
        data.set_boat("orzel")
        ensure_campaign_data(data)
        next(iter(data.crew.values()))["health"] = 40
        self.assertTrue(treat_crew(data)[0])
        self.assertEqual(ensure_inventory(data)["apteczki"], 3)
        data.campaign_state["maintenance"]["Peryskop"] = 50
        self.assertTrue(repair_system(data, "Peryskop")[0])
        self.assertEqual(ensure_inventory(data)["zestawy naprawcze"], 5)
        data.flooding_percent = 30.0
        self.assertTrue(field_repair(data)[0])
        self.assertEqual((ensure_inventory(data)["zestawy naprawcze"], data.flooding_percent), (4, 10.0))
        data.position_x_nm = 5.0
        self.assertTrue(deploy_minefield(data)[0])
        self.assertEqual(ensure_inventory(data)["miny morskie"], 7)
        self.assertTrue(buy_supply(data, "mines")[0])
        self.assertEqual(data.campaign_state["mine_inventory"], 8)

    def test_stock_never_becomes_negative(self):
        from campaign_management import ensure_campaign_data, field_repair, treat_crew
        from mine_warfare import deploy_minefield
        data = self.data
        data.set_boat("orzel")
        ensure_campaign_data(data)
        data.position_x_nm = 5.0
        for member in data.crew.values():
            member["health"] = 1
        for _ in range(12):
            data.flooding_percent = 50.0
            treat_crew(data)
            field_repair(data)
            deploy_minefield(data)
        stock = ensure_inventory(data)
        self.assertEqual((stock["apteczki"], stock["zestawy naprawcze"], stock["miny morskie"]), (0, 0, 0))

    def test_old_supply_counters_are_migrated_and_saved(self):
        from campaign_management import ensure_campaign_data
        from save_system import from_dict, to_dict
        data = self.data
        data.set_boat("orzel")
        data.campaign_state = {
            "supplies": {"food": 30, "medical": 9, "spare_parts": 1}, "mine_inventory": 3,
            "ship_inventory": {"apteczki": 4, "zestawy naprawcze": 6, "miny morskie": 8, "narzędzia": -5},
        }
        ensure_campaign_data(data)
        restored = from_dict(to_dict(data))
        ensure_campaign_data(restored)
        stock = ensure_inventory(restored)
        self.assertEqual((stock["apteczki"], stock["zestawy naprawcze"], stock["miny morskie"], stock["narzędzia"]),
                         (9, 1, 3, 0))
        self.assertEqual(restored.campaign_state["supplies"], {"food": 30})

    def test_vis_can_be_equipped_reloaded_and_fired(self):
        success, _ = equip_vis(self.data)
        self.assertTrue(success)
        self.assertEqual(weapon_state(self.data)["weapon"], "VIS wz. 35")
        self.assertEqual(weapon_state(self.data)["magazine"], 8)
        self.assertTrue(fire_vis(self.data)[0])
        self.assertEqual(weapon_state(self.data)["magazine"], 7)
        self.assertFalse(fire_vis(self.data)[0])
        advance_personal_weapon(self.data, 0.3)
        weapon_state(self.data)["magazine"] = 0
        self.assertTrue(reload_vis(self.data)[0])
        self.assertEqual(weapon_state(self.data)["magazine"], 8)
        self.assertEqual(ensure_inventory(self.data)["amunicja 9 mm"], 224)

    def test_vis_flash_uses_real_time_not_campaign_time_scale(self):
        self.assertTrue(equip_vis(self.data)[0])
        self.assertTrue(fire_vis(self.data)[0])
        equipment = weapon_state(self.data)
        self.assertAlmostEqual(equipment["shot_flash"], 0.12)
        advance_personal_weapon(self.data, 4.0)
        self.assertEqual(equipment["cooldown"], 0.0)
        self.assertAlmostEqual(equipment["shot_flash"], 0.12)
        advance_personal_weapon_visual(self.data, 0.05)
        self.assertAlmostEqual(equipment["shot_flash"], 0.07)

    def test_legacy_personal_weapon_stock_migrates(self):
        self.data.campaign_state["ship_inventory"] = {
            "broń osobista": 3, "amunicja strzelecka": 17,
        }
        inventory = ensure_inventory(self.data)
        self.assertEqual(inventory["pistolety VIS"], 3)
        self.assertEqual(inventory["amunicja 9 mm"], 17)
        self.assertNotIn("broń osobista", inventory)
        self.assertNotIn("amunicja strzelecka", inventory)

    def test_invalid_quantities_are_rejected(self):
        with self.assertRaises(ValueError):
            consume_item(self.data, "apteczki", 0)
        with self.assertRaises(ValueError):
            add_item(self.data, "apteczki", -1)


    def test_field_repair_restores_hull_by_ten_percent_only(self):
        from campaign_management import ensure_campaign_data, field_repair
        data = self.data
        data.set_boat("orzel")
        ensure_campaign_data(data)
        data.hull_integrity = 50.0
        data.flooding_percent = 30.0

        success, _ = field_repair(data)

        self.assertTrue(success)
        self.assertAlmostEqual(data.hull_integrity, 60.0)
        self.assertAlmostEqual(data.flooding_percent, 10.0)

    def test_field_repair_respects_seventy_five_percent_hull_cap(self):
        from campaign_management import ensure_campaign_data, field_repair
        data = self.data
        data.set_boat("orzel")
        ensure_campaign_data(data)
        data.hull_integrity = 70.0
        data.flooding_percent = 0.0

        success, _ = field_repair(data)

        self.assertTrue(success)
        self.assertAlmostEqual(data.hull_integrity, 75.0)


if __name__ == "__main__":
    unittest.main()
