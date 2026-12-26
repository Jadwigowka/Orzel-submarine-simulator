"""Dodatkowe testy regresji integracji pomp z CrewTaskScheduler (Z-46)."""
import unittest

from damage_model import COMPARTMENT_KEYS, ensure_damage_state
from game_core import GameData, advance_systems
from pump_system import get_crew_task_scheduler
from save_system import from_dict, to_dict


class PumpSchedulerRegressionTests(unittest.TestCase):
    def make_data(self, crew=None):
        data = GameData()
        data.set_boat("orzel")
        data.crew = crew or {}
        damage = ensure_damage_state(data)
        for key in COMPARTMENT_KEYS:
            damage[key]["flooding"] = 20.0
            damage[key]["leak_rate"] = 0.0
        data.flooding_percent = 20.0
        return data

    @staticmethod
    def mechanic():
        return {
            "id": "mechanic-1",
            "name": "Mechanik",
            "role": "Mechanik",
            "specialty": "mechanika",
            "skill": 50,
            "health": 100,
            "fatigue": 0,
        }

    def test_crew_bonus_is_applied_only_to_the_selected_compartment(self):
        data = self.make_data({"mechanic-1": self.mechanic()})
        before = {
            key: ensure_damage_state(data)[key]["flooding"]
            for key in COMPARTMENT_KEYS
        }

        advance_systems(data, 1.0)

        task = get_crew_task_scheduler(data).list_tasks(states=("running",))[0]
        target = task["metadata"]["compartment"]
        after = ensure_damage_state(data)
        for key in COMPARTMENT_KEYS:
            expected_drop = 0.08 if key == target else 0.05
            with self.subTest(compartment=key):
                self.assertAlmostEqual(before[key] - after[key]["flooding"], expected_drop)

    def test_unqualified_crew_receives_no_bonus_but_legacy_pump_rate_remains(self):
        sailor = {"id": "sailor-1", "name": "Marynarz", "role": "Marynarz"}
        data = self.make_data({"sailor-1": sailor})
        before = {
            key: ensure_damage_state(data)[key]["flooding"]
            for key in COMPARTMENT_KEYS
        }

        advance_systems(data, 1.0)

        scheduler = get_crew_task_scheduler(data)
        task = scheduler.list_tasks(states=("queued",))[0]
        self.assertEqual(task["task_type"], "pump")
        self.assertEqual(scheduler.reservations, {})
        after = ensure_damage_state(data)
        for key in COMPARTMENT_KEYS:
            with self.subTest(compartment=key):
                self.assertAlmostEqual(before[key] - after[key]["flooding"], 0.05)

    def test_existing_scheduler_reservation_prevents_double_assignment(self):
        data = self.make_data({"mechanic-1": self.mechanic()})
        scheduler = get_crew_task_scheduler(data)
        scheduler.add_task(
            "repair-1", "repair", "engine",
            required_specialties=("mechanika",),
        )
        scheduler.assign("repair-1", "mechanic-1")
        scheduler.start("repair-1")

        advance_systems(data, 1.0)

        pump_tasks = [
            task for task in scheduler.list_tasks()
            if task["task_type"] == "pump"
        ]
        self.assertEqual(len(pump_tasks), 1)
        self.assertEqual(pump_tasks[0]["state"], "queued")
        self.assertEqual(scheduler.reservations, {"mechanic-1": "repair-1"})

    def test_repeated_ticks_do_not_create_duplicate_pump_tasks(self):
        data = self.make_data({"mechanic-1": self.mechanic()})
        for _ in range(10):
            advance_systems(data, 1.0)

        tasks = [
            task for task in get_crew_task_scheduler(data).list_tasks()
            if task["task_type"] == "pump"
        ]
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["state"], "running")

    def test_alarm_stops_crew_work_but_preserves_mechanical_pumping(self):
        data = self.make_data({"mechanic-1": self.mechanic()})
        scheduler = get_crew_task_scheduler(data)
        advance_systems(data, 1.0)
        task = scheduler.list_tasks(states=("running",))[0]
        task_id = task["task_id"]
        target = task["metadata"]["compartment"]
        work_before = task["metadata"]["work_seconds"]
        water_before = ensure_damage_state(data)[target]["flooding"]

        data.campaign_state["world"] = {"air_alert": 30}
        advance_systems(data, 1.0)

        paused = scheduler.get_task(task_id)
        water_after = ensure_damage_state(data)[target]["flooding"]
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["metadata"]["work_seconds"], work_before)
        self.assertEqual(scheduler.reservations, {})
        self.assertAlmostEqual(water_before - water_after, 0.05)

    def test_failed_pump_pauses_task_and_disables_both_pump_rates(self):
        data = self.make_data({"mechanic-1": self.mechanic()})
        scheduler = get_crew_task_scheduler(data)
        advance_systems(data, 1.0)
        task = scheduler.list_tasks(states=("running",))[0]
        task_id = task["task_id"]
        before = {
            key: ensure_damage_state(data)[key]["flooding"]
            for key in COMPARTMENT_KEYS
        }
        data.campaign_state["maintenance"] = {"Pompy": 0.0}

        advance_systems(data, 1.0)

        paused = scheduler.get_task(task_id)
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["interrupt_reason"], "awaria_pompy")
        self.assertEqual(scheduler.reservations, {})
        after = ensure_damage_state(data)
        for key in COMPARTMENT_KEYS:
            with self.subTest(compartment=key):
                self.assertAlmostEqual(before[key], after[key]["flooding"])

    def test_full_campaign_save_round_trip_restores_active_pump_reservation(self):
        data = self.make_data({"mechanic-1": self.mechanic()})
        scheduler = get_crew_task_scheduler(data)
        advance_systems(data, 2.0)
        task = scheduler.list_tasks(states=("running",))[0]
        task_id = task["task_id"]
        work_seconds = task["metadata"]["work_seconds"]

        restored_data = from_dict(to_dict(data))
        restored = get_crew_task_scheduler(restored_data)
        restored_task = restored.get_task(task_id)

        self.assertEqual(restored_task["state"], "running")
        self.assertEqual(restored_task["assigned_crew_id"], "mechanic-1")
        self.assertEqual(restored_task["metadata"]["work_seconds"], work_seconds)
        self.assertEqual(restored.reservations, {"mechanic-1": task_id})

    def test_zero_delta_does_not_create_or_advance_pump_tasks(self):
        data = self.make_data({"mechanic-1": self.mechanic()})
        advance_systems(data, 0.0)
        self.assertNotIn("crew_tasks", data.campaign_state)
        self.assertFalse(hasattr(data, "_crew_task_scheduler"))
        self.assertAlmostEqual(data.flooding_percent, 20.0)


if __name__ == "__main__":
    unittest.main()
