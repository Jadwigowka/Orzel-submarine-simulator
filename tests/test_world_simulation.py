import unittest

from game_core import GameData, set_engine_state
from world_simulation import active_watch, advance_world, log_event, weather_weights, world_report


class WorldSimulationTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")

    def test_world_state_is_created_and_persisted_in_campaign(self):
        advance_world(self.data, 1)
        self.assertIn("world", self.data.campaign_state)
        self.assertIn("weather", self.data.campaign_state["world"])

    def test_invalid_time_is_rejected(self):
        with self.assertRaises(ValueError):
            advance_world(self.data, -1)

    def test_watch_changes_with_game_time(self):
        self.data.game_minutes = 4 * 60
        self.assertEqual(active_watch(self.data), "Wachta II")

    def test_journal_keeps_recent_events(self):
        for index in range(90):
            log_event(self.data, f"Zdarzenie {index}")
        journal = self.data.campaign_state["world"]["journal"]
        self.assertEqual(len(journal), 80)
        self.assertEqual(journal[-1]["message"], "Zdarzenie 89")

    def test_engine_temperature_rises_when_diesel_is_loaded(self):
        set_engine_state(self.data, True)
        self.data.speed_level = 4
        advance_world(self.data, 3600)
        self.assertGreater(self.data.campaign_state["world"]["engine_temperature"], 25)

    def test_engine_temperature_falls_when_stopped(self):
        self.data.campaign_state["world"] = {"engine_temperature": 80}
        advance_world(self.data, 3600)
        self.assertLess(self.data.campaign_state["world"]["engine_temperature"], 80)

    def test_overheat_warning_is_rate_limited(self):
        self.data.campaign_state["world"] = {
            "engine_temperature": 110.0,
            "overheat_log_remaining": 0.0,
            "journal": [{"minute": 0, "category": "INFO", "message": "start"}],
        }
        advance_world(self.data, 1)
        count = len(self.data.campaign_state["world"]["journal"])
        advance_world(self.data, 1)
        self.assertEqual(len(self.data.campaign_state["world"]["journal"]), count)

    def test_report_contains_environment_and_patrol_statistics(self):
        advance_world(self.data, 1)
        report = world_report(self.data)
        self.assertIn("weather", report)
        self.assertIn("air_patrols_detected", report)

    def test_fog_is_more_likely_at_dawn_than_during_day(self):
        dawn_weights = weather_weights(6)
        daytime_weights = weather_weights(14)
        self.assertGreater(dawn_weights[3], daytime_weights[3])
        self.assertEqual(len(dawn_weights), 5)

    def test_fog_remains_possible_outside_dawn(self):
        self.assertGreater(weather_weights(14)[3], 0)


if __name__ == "__main__":
    unittest.main()
