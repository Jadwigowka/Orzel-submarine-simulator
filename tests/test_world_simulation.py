import math
import random
import unittest

from game_core import GameData, set_engine_state
from world_map import PORTS, advance_position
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

    def test_detected_air_patrol_creates_two_moving_aircraft(self):
        self.data.game_minutes = 12 * 60
        self.data.position_x_nm = 10.0
        self.data.position_y_nm = 0.0
        self.data.depth = 0.0
        chance = 0.35 + 18.0 / 80.0
        seed = next(
            value for value in range(10000)
            if (lambda rng: (rng.uniform(70.0, 130.0), rng.random())[1] < chance)(
                random.Random(f"{value}:air:1")
            )
        )
        self.data.campaign_state["world"] = {
            "weather": "clear", "weather_remaining": 35.0,
            "engine_temperature": 25.0, "noise_level": 0.0,
            "visibility_nm": 18.0, "sea_state": 1,
            "day_phase": "day", "active_watch": "Wachta VI",
            "watch_remaining": 240.0, "air_patrol_remaining": 0.01,
            "air_alert": 0.0, "incident_remaining": 100.0,
            "overheat_log_remaining": 0.0, "air_patrols_evaded": 0,
            "air_patrols_detected": 0, "journal": [], "events": 0,
            "daylight": 1.0, "seed": seed, "aircraft_patrols": [],
        }
        advance_world(self.data, 1.0)
        planes = self.data.campaign_state["world"]["aircraft_patrols"]
        self.assertEqual(len(planes), 2)
        self.assertGreater(self.data.campaign_state["world"]["air_alert"], 0)
        before = [math.hypot(p["x_nm"] - self.data.position_x_nm,
                             p["y_nm"] - self.data.position_y_nm) for p in planes]
        advance_world(self.data, 1.0)
        after = [math.hypot(p["x_nm"] - self.data.position_x_nm,
                            p["y_nm"] - self.data.position_y_nm)
                 for p in self.data.campaign_state["world"]["aircraft_patrols"]]
        self.assertTrue(all(b < a for a, b in zip(before, after)))

    def test_air_patrol_does_not_spawn_inside_port_safe_zone(self):
        # Okręt może być poza samym nabrzeżem (0,5 Mm), ale nadal pod osłoną bazy.
        self.data.game_minutes = 12 * 60
        self.data.position_x_nm = 1.0
        self.data.depth = 0.0
        self.data.campaign_state["world"] = {
            "weather": "clear", "weather_remaining": 35.0,
            "engine_temperature": 25.0, "noise_level": 0.0,
            "visibility_nm": 18.0, "sea_state": 1,
            "day_phase": "day", "active_watch": "Wachta IV",
            "watch_remaining": 240.0, "air_patrol_remaining": 0.01,
            "air_alert": 0.0, "incident_remaining": 100.0,
            "overheat_log_remaining": 0.0, "air_patrols_evaded": 0,
            "air_patrols_detected": 0, "journal": [], "events": 0,
            "daylight": 1.0, "seed": 12, "aircraft_patrols": [],
        }

        advance_world(self.data, 1.0)
        world = self.data.campaign_state["world"]
        self.assertEqual(world["air_patrols_detected"], 0)
        self.assertEqual(world["aircraft_patrols"], [])
        self.assertEqual(world["air_alert"], 0.0)

    def test_air_patrol_is_suppressed_near_scapa_flow_after_departing_another_port(self):
        self.data.game_minutes = 12 * 60
        self.data.position_x_nm = 20.0
        self.data.position_y_nm = 20.0
        self.data.world_latitude, self.data.world_longitude = advance_position(
            *PORTS["Scapa Flow"][:2], 90.0, 1.0
        )
        chance = 0.35 + 18.0 / 80.0
        seed = next(
            value for value in range(10000)
            if (lambda rng: (rng.uniform(70.0, 130.0), rng.random())[1] < chance)(
                random.Random(f"{value}:air:1")
            )
        )
        self.data.campaign_state["world"] = {
            "weather": "clear", "weather_remaining": 35.0,
            "engine_temperature": 25.0, "noise_level": 0.0,
            "visibility_nm": 18.0, "sea_state": 1,
            "day_phase": "day", "active_watch": "Wachta VI",
            "watch_remaining": 240.0, "air_patrol_remaining": 0.01,
            "air_alert": 0.0, "incident_remaining": 100.0,
            "overheat_log_remaining": 0.0, "air_patrols_evaded": 0,
            "air_patrols_detected": 0, "journal": [], "events": 0,
            "daylight": 1.0, "seed": seed, "aircraft_patrols": [],
        }

        advance_world(self.data, 1.0)
        world = self.data.campaign_state["world"]
        self.assertEqual(world["air_patrols_detected"], 0)
        self.assertEqual(world["aircraft_patrols"], [])
        self.assertEqual(world["air_alert"], 0.0)

    def test_returning_to_port_cancels_an_active_air_attack(self):
        self.data.position_x_nm = 1.0
        self.data.depth = 0.0
        self.data.campaign_state["world"] = {
            "weather": "clear", "weather_remaining": 35.0,
            "engine_temperature": 25.0, "noise_level": 0.0,
            "visibility_nm": 18.0, "sea_state": 1,
            "day_phase": "day", "active_watch": "Wachta I",
            "watch_remaining": 240.0, "air_patrol_remaining": 60.0,
            "air_alert": 1.0, "incident_remaining": 100.0,
            "overheat_log_remaining": 0.0, "air_patrols_evaded": 0,
            "air_patrols_detected": 1, "journal": [], "events": 0,
            "daylight": 1.0, "seed": 12,
            "aircraft_patrols": [{
                "id": "A-1-1", "x_nm": 1.5, "y_nm": 0.0,
                "course": 270.0, "altitude": 8.5, "age_seconds": 4.0,
            }],
        }

        advance_world(self.data, 2.0)
        world = self.data.campaign_state["world"]
        self.assertEqual(world["air_alert"], 0.0)
        self.assertEqual(world["aircraft_patrols"], [])
        self.assertFalse(any(event["kind"] == "AIR_ATTACK" for event in self.data.combat_events))
        self.assertEqual(self.data.hull_integrity, 100.0)

    def test_fog_is_more_likely_at_dawn_than_during_day(self):
        dawn_weights = weather_weights(6)
        daytime_weights = weather_weights(14)
        self.assertGreater(dawn_weights[3], daytime_weights[3])
        self.assertEqual(len(dawn_weights), 5)

    def test_fog_remains_possible_outside_dawn(self):
        self.assertGreater(weather_weights(14)[3], 0)


if __name__ == "__main__":
    unittest.main()
