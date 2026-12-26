"""Zapis kampanii: uszkodzone i starsze stany nie mogą wywracać gry."""
import copy
import json
import os
import tempfile
import unittest

import save_system
from campaign_management import ensure_campaign_data
from game_core import GameData, set_engine_state
from mine_warfare import advance_minefields
from save_system import from_dict, load_game, save_game, to_dict
from world_map import ensure_campaign_calendar
from world_simulation import advance_world


def make_game():
    data = GameData()
    data.set_boat("orzel")
    data.captain = "Jan Grudziński"
    ensure_campaign_data(data)
    return data


class DamagedCampaignTests(unittest.TestCase):
    def test_damaged_sections_are_repaired_on_load(self):
        broken = (
            {"world": []}, {"world": {"journal": 5, "engine_temperature": "x"}},
            {"world": {"journal": [1, {"minute": "a"}]}}, {"navigation_route": [5]},
            {"navigation_route": "x", "navigation_route_index": 9},
            {"minefields": [1, {"x_nm": None}]}, {"mine_inventory": -4},
            {"calendar": {"elapsed_seconds": float("nan")}}, {"mission_history": [3]},
            {"ship_inventory": {"apteczki": float("inf")}},
        )
        for state in broken:
            with self.subTest(state=state):
                payload = to_dict(make_game())
                payload["campaign_state"] = copy.deepcopy(state)
                data = from_dict(json.loads(json.dumps(payload)))
                ensure_campaign_data(data)
                ensure_campaign_calendar(data)
                advance_world(data, 1.0)
                advance_minefields(data, 1.0)
                self.assertGreaterEqual(data.campaign_state["mine_inventory"], 0)
                from_dict(to_dict(data))

    def test_autopilot_route_survives_save(self):
        data = make_game()
        set_engine_state(data, True)
        data.campaign_state["navigation_route"] = [{"latitude": 55.0, "longitude": 19.0, "name": "A"}]
        data.autopilot = True
        restored = from_dict(to_dict(data))
        self.assertTrue(restored.autopilot)
        self.assertEqual(restored.campaign_state["navigation_route"][0]["name"], "A")

    def test_legacy_save_without_campaign_stays_recognisable(self):
        payload = to_dict(make_game())
        for key in ("campaign_state", "crew", "world_latitude", "world_longitude", "current_port", "gun_ammo"):
            del payload[key]
        data = from_dict(payload)
        self.assertEqual(data.campaign_state, {})
        ensure_campaign_data(data)
        self.assertEqual(data.current_port, "Gdynia")
        self.assertGreater(len(data.crew), 10)

    def test_default_path_does_not_depend_on_working_directory(self):
        self.assertTrue(save_system.DEFAULT_SAVE_PATH.is_absolute())
        previous = os.getcwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                path = save_game(make_game(), os.path.join(folder, "a", "b.json"))
                self.assertEqual(load_game(path).captain, "Jan Grudziński")
            finally:
                os.chdir(previous)


if __name__ == "__main__":
    unittest.main()
