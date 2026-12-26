"""Dodatkowe przypadki brzegowe dla integracji pomp Z-46."""
import unittest

from damage_model import COMPARTMENT_KEYS, ensure_damage_state
from game_core import GameData, advance_systems
from pump_system import get_crew_task_scheduler


class PumpSchedulerEdgeCaseTests(unittest.TestCase):
    def make_data(self):
        data = GameData()
        data.set_boat("orzel")
        data.crew = {
            "mechanic-1": {
                "id": "mechanic-1",
                "name": "Mechanik",
                "role": "Mechanik",
                "specialty": "mechanika",
                "skill": 50,
                "health": 100,
                "fatigue": 0,
            }
        }
        damage = ensure_damage_state(data)
        for key in COMPARTMENT_KEYS:
            damage[key]["flooding"] = 20.0
            damage[key]["leak_rate"] = 0.0
        data.flooding_percent = 20.0
        return data

    def test_existing_task_reservation_blocks_pump_assignment(self):
        data = self.make_data()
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

    def test_multiple_ticks_keep_one_pump_task_and_one_reservation(self):
        data = self.make_data()
        for _ in range(10):
            advance_systems(data, 1.0)

        scheduler = get_crew_task_scheduler(data)
        pump_tasks = [
            task for task in scheduler.list_tasks()
            if task["task_type"] == "pump"
        ]
        self.assertEqual(len(pump_tasks), 1)
        self.assertEqual(pump_tasks[0]["state"], "running")
        self.assertEqual(pump_tasks[0]["metadata"]["work_seconds"], 10.0)
        self.assertEqual(scheduler.reservations, {"mechanic-1": pump_tasks[0]["task_id"]})

    def test_alarm_pauses_crew_bonus_but_not_existing_mechanical_rate(self):
        data = self.make_data()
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

    def test_failed_pump_disables_base_and_crew_pump_rates(self):
        data = self.make_data()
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
        after = ensure_damage_state(data)
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["interrupt_reason"], "awaria_pompy")
        self.assertEqual(scheduler.reservations, {})
        for key in COMPARTMENT_KEYS:
            with self.subTest(compartment=key):
                self.assertAlmostEqual(before[key], after[key]["flooding"])

    def test_zero_delta_does_not_initialize_scheduler_or_change_flooding(self):
        data = self.make_data()
        advance_systems(data, 0.0)

        self.assertFalse(hasattr(data, "_crew_task_scheduler"))
        self.assertNotIn("crew_tasks", data.campaign_state)
        self.assertAlmostEqual(data.flooding_percent, 20.0)


if __name__ == "__main__":
    unittest.main()
