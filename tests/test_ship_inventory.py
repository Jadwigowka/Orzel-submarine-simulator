import unittest

from game_core import GameData
from ship_inventory import add_item, consume_item, ensure_inventory, inventory_items


class ShipInventoryTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()

    def test_inventory_is_created_and_contains_equipment(self):
        inventory = ensure_inventory(self.data)
        self.assertEqual(inventory["broń osobista"], 12)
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

    def test_invalid_quantities_are_rejected(self):
        with self.assertRaises(ValueError):
            consume_item(self.data, "apteczki", 0)
        with self.assertRaises(ValueError):
            add_item(self.data, "apteczki", -1)


if __name__ == "__main__":
    unittest.main()
