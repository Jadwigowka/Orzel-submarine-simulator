import unittest

from game_core import GameData
from mine_warfare import ensure_mine_inventory, deploy_minefield, advance_minefields


class MineWarfareTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        self.data.current_port = None
        self.data.position_x_nm = 10.0
        self.data.position_y_nm = 10.0
        ensure_mine_inventory(self.data)

    def test_deploy_consumes_one_mine_and_persists_position(self):
        before = self.data.campaign_state["mine_inventory"]
        ok, _ = deploy_minefield(self.data)
        self.assertTrue(ok)
        self.assertEqual(self.data.campaign_state["mine_inventory"], before - 1)
        self.assertEqual(len(self.data.campaign_state["minefields"]), 1)

    def test_deploy_requires_low_speed(self):
        self.data.speed_level = 3
        ok, message = deploy_minefield(self.data)
        self.assertFalse(ok)
        self.assertIn("Zwolnij", message)

    def test_deploy_requires_shallow_depth(self):
        self.data.depth = 30
        ok, _ = deploy_minefield(self.data)
        self.assertFalse(ok)

    def test_mine_damages_contact_after_arming_delay(self):
        ok, _ = deploy_minefield(self.data)
        self.assertTrue(ok)
        self.data.sonar_contacts = [{
            "id": "MINE-TARGET", "kind": "MERCHANT", "x_nm": 10.1,
            "y_nm": 10.0, "hull_percent": 100.0, "sunk": False,
        }]
        advance_minefields(self.data, 3.0)
        self.assertTrue(self.data.sonar_contacts[0]["sunk"])
        self.assertTrue(self.data.campaign_state["minefields"][0]["triggered"])


if __name__ == '__main__':
    unittest.main()

