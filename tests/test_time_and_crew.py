"""Czas, wachty, silniki, paliwo i zdarzenia: bez pomijania i podwójnego naliczania."""
import unittest

from campaign_management import advance_crew, ensure_campaign_data, record_mission
from combat_ai import mission_status
from game_core import GameData, advance_sonar, advance_systems, initialize_sonar_contacts, set_engine_state
from save_system import from_dict, to_dict
from world_map import advance_campaign_calendar, ensure_campaign_calendar
from world_simulation import (advance_radio, advance_world, active_watch, clock_minutes, daylight_factor, log_event)


def make_game():
    data = GameData()
    data.set_boat("orzel")
    data.captain = "Jan Grudziński"
    ensure_campaign_data(data)
    ensure_campaign_calendar(data)
    initialize_sonar_contacts(data)
    data.position_x_nm = 8.0
    return data


def simulate(data, hours, step):
    for _ in range(round(hours * 3600 / step)):
        data.game_minutes += step / 60
        advance_campaign_calendar(data, step)
        advance_world(data, step)
        advance_crew(data, step)


class TimeTests(unittest.TestCase):
    def test_result_does_not_depend_on_step_length(self):
        fine, coarse = make_game(), make_game()
        for data in (fine, coarse):
            advance_world(data, 0.001)
            data.campaign_state["world"].update(seed=1234)
            data.depth = 20.0
        simulate(fine, 6, 5.0)
        simulate(coarse, 6, 60.0)
        a, b = fine.campaign_state["world"], coarse.campaign_state["world"]
        for key in ("rolls_weather", "rolls_incident", "rolls_air"):
            self.assertEqual(a[key], b[key])
        self.assertEqual(a["weather"], b["weather"])
        self.assertAlmostEqual(a["engine_temperature"], b["engine_temperature"], places=1)
        self.assertEqual(fine.campaign_state["supplies"], coarse.campaign_state["supplies"])

    def test_watches_change_exactly_once_each(self):
        data = make_game()
        simulate(data, 24, 30.0)
        changes = [entry for entry in data.campaign_state["world"]["journal"] if "Zmiana służby" in entry["message"]]
        self.assertIn(len(changes), (6, 7))

    def test_clock_continues_across_missions(self):
        data = make_game()
        simulate(data, 9, 60.0)
        watch = active_watch(data)
        data.game_minutes = 0.0
        self.assertEqual(active_watch(data), watch)
        self.assertEqual(int(clock_minutes(data) // 60), 15)

    def test_clock_survives_save(self):
        data = make_game()
        simulate(data, 30, 300.0)
        self.assertEqual(clock_minutes(from_dict(to_dict(data))), clock_minutes(data))
        self.assertEqual(data.date, "1939-09-02")

    def test_dawn_and_dusk_are_gradual(self):
        self.assertEqual((daylight_factor(0), daylight_factor(12 * 60)), (0.0, 1.0))
        self.assertAlmostEqual(daylight_factor(6 * 60), 0.5)
        self.assertAlmostEqual(daylight_factor(20 * 60), 0.5)

    def test_journal_has_campaign_date(self):
        data = make_game()
        log_event(data, "Wpis")
        self.assertEqual(data.campaign_state["world"]["journal"][-1]["stamp"], "01.09 06:00")

    def test_report_day_comes_from_the_calendar(self):
        data = make_game()
        simulate(data, 50, 600.0)
        record_mission(data, "LOST")
        self.assertEqual(data.campaign_state["mission_history"][-1]["day"], 3)


class CrewTests(unittest.TestCase):
    def test_crew_can_sustain_a_patrol(self):
        data = make_game()
        data.campaign_state["supplies"]["food"] = 300
        simulate(data, 24 * 5, 300.0)
        fatigue = [member["fatigue"] for member in data.crew.values()]
        average = sum(fatigue) / len(fatigue)
        self.assertGreater(average, 5)
        self.assertLess(average, 50)

    def test_only_the_active_watch_gets_tired(self):
        data = make_game()
        for member in data.crew.values():
            member["fatigue"] = 50.0
        advance_world(data, 60.0)
        watch = data.campaign_state["world"]["active_watch"]
        for member in data.crew.values():
            self.assertEqual(member["fatigue"] > 50.0, member["assigned_watch"] == watch)

    def test_crew_rests_in_port(self):
        data = make_game()
        data.position_x_nm = 0.0
        for member in data.crew.values():
            member["fatigue"] = 60.0
        simulate(data, 4, 60.0)
        # Pojedynczy wypadek może zmęczyć jedną osobę, więc liczy się średnia.
        self.assertLess(sum(member["fatigue"] for member in data.crew.values()) / len(data.crew), 35)


class MachineryTests(unittest.TestCase):
    def test_engine_temperature_settles_below_the_limit(self):
        data = make_game()
        set_engine_state(data, True)
        data.speed_level = 4
        simulate(data, 24, 60.0)
        self.assertGreater(data.campaign_state["world"]["engine_temperature"], 90)
        self.assertLess(data.campaign_state["world"]["engine_temperature"], 100)

    def test_worn_engine_overheats_at_full_power(self):
        data = make_game()
        set_engine_state(data, True)
        data.speed_level = 4
        data.campaign_state["maintenance"]["Silniki diesla"] = 60.0
        simulate(data, 12, 60.0)
        self.assertGreater(data.campaign_state["world"]["engine_temperature"], 100)
        self.assertLess(data.campaign_state["maintenance"]["Silniki diesla"], 60)

    def test_fuel_allows_an_ocean_passage(self):
        data = make_game()
        set_engine_state(data, True)
        data.speed_level = 2
        for _ in range(24 * 10):
            advance_systems(data, 3600.0)
        self.assertGreater(data.fuel_percent, 50)
        self.assertLess(data.fuel_percent, 80)

    def test_idling_diesel_charges_the_battery(self):
        data = make_game()
        data.battery_percent = 40.0
        set_engine_state(data, True)
        data.speed_level = 0
        advance_systems(data, 3600.0)
        self.assertGreater(data.battery_percent, 45)


class MissionTests(unittest.TestCase):
    def test_reconnaissance_can_be_completed(self):
        data = make_game()
        data.campaign_state.update(mission_id="recon", mission_selected=True, has_left_port=True)
        for contact in data.sonar_contacts[:2]:
            contact.update(x_nm=8.5, y_nm=0.5)
        for _ in range(5):
            advance_sonar(data, 1.0)
        for contact in data.sonar_contacts:
            contact.update(x_nm=40.0, y_nm=20.0)
        for _ in range(60):
            advance_sonar(data, 1.0)
        self.assertFalse(any(contact["detected"] for contact in data.sonar_contacts))
        data = from_dict(to_dict(data))
        data.position_x_nm = 0.0
        self.assertEqual(mission_status(data), "WON")

    def test_radio_reports_only_when_it_can_receive(self):
        data = make_game()
        self.assertIsNone(advance_radio(data, 1.0))
        data.interior_systems["radio"] = "WŁĄCZONE"
        data.depth = 30.0
        self.assertIsNone(advance_radio(data, 1.0))
        data.depth = 0.0
        self.assertIn("statek handlowy", advance_radio(data, 1.0))
        self.assertIsNone(advance_radio(data, 1.0))
        self.assertEqual(len(data.campaign_state["intel_reports"]), 1)


if __name__ == "__main__":
    unittest.main()
