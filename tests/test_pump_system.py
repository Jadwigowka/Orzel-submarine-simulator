import unittest

from damage_model import COMPARTMENT_KEYS, ensure_damage_state
from game_core import GameData, advance_systems
from pump_system import get_crew_task_scheduler, save_crew_task_scheduler


class PumpCrewIntegrationTests(unittest.TestCase):
    def make_flooded_data(self, crew=None):
        data = GameData()
        data.set_boat("orzel")
        data.crew = crew or {}
        damage = ensure_damage_state(data)
        for key in COMPARTMENT_KEYS:
            damage[key]["flooding"] = 20.0
        data.flooding_percent = 20.0
        return data

    def mechanic(self, fatigue=0, skill=50, health=100):
        return {
            "id": "mechanic-1",
            "name": "Mechanik",
            "role": "Mechanik",
            "specialty": "mechanika",
            "skill": skill,
            "health": health,
            "fatigue": fatigue,
        }

    def test_pump_task_is_assigned_and_shared_with_interior_scheduler(self):
        data = self.make_flooded_data({"mechanic-1": self.mechanic()})
        scheduler = get_crew_task_scheduler(data)

        advance_systems(data, 1.0)

        self.assertIs(get_crew_task_scheduler(data), scheduler)
        tasks = scheduler.list_tasks(states=("running",))
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["task_type"], "pump")
        self.assertEqual(tasks[0]["assigned_crew_id"], "mechanic-1")
        self.assertEqual(scheduler.reservations, {"mechanic-1": tasks[0]["task_id"]})
        self.assertGreater(tasks[0]["metadata"]["work_seconds"], 0.0)

    def test_pump_task_waits_when_no_qualified_crew_is_available(self):
        sailor = {"id": "sailor-1", "name": "Marynarz", "role": "Marynarz"}
        data = self.make_flooded_data({"sailor-1": sailor})

        advance_systems(data, 1.0)

        tasks = get_crew_task_scheduler(data).list_tasks(states=("queued",))
        self.assertEqual(len(tasks), 1)
        self.assertIsNone(tasks[0]["assigned_crew_id"])
        self.assertEqual(get_crew_task_scheduler(data).reservations, {})

    def test_air_alarm_pauses_pump_and_releases_crew_then_resumes(self):
        data = self.make_flooded_data({"mechanic-1": self.mechanic()})
        scheduler = get_crew_task_scheduler(data)
        advance_systems(data, 1.0)
        task_id = scheduler.list_tasks(states=("running",))[0]["task_id"]

        data.campaign_state["world"] = {"air_alert": 30}
        advance_systems(data, 1.0)
        paused = scheduler.get_task(task_id)
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["interrupt_reason"], "alarm_lotniczy")
        self.assertEqual(scheduler.reservations, {})

        data.campaign_state["world"]["air_alert"] = 0
        advance_systems(data, 1.0)
        resumed = scheduler.get_task(task_id)
        self.assertEqual(resumed["state"], "running")
        self.assertEqual(resumed["assigned_crew_id"], "mechanic-1")

    def test_pump_condition_scales_crew_output(self):
        healthy = self.make_flooded_data({"mechanic-1": self.mechanic()})
        damaged = self.make_flooded_data({"mechanic-1": self.mechanic()})
        damaged.campaign_state["maintenance"] = {"Pompy": 50.0}

        advance_systems(healthy, 1.0)
        advance_systems(damaged, 1.0)

        healthy_task = get_crew_task_scheduler(healthy).list_tasks(states=("running",))[0]
        damaged_task = get_crew_task_scheduler(damaged).list_tasks(states=("running",))[0]
        self.assertAlmostEqual(
            damaged_task["metadata"]["last_efficiency"],
            healthy_task["metadata"]["last_efficiency"] * 0.5,
        )

    def test_scheduler_state_round_trips_through_campaign_data(self):
        data = self.make_flooded_data({"mechanic-1": self.mechanic()})
        scheduler = get_crew_task_scheduler(data)
        advance_systems(data, 2.0)
        task_id = scheduler.list_tasks(states=("running",))[0]["task_id"]
        saved = data.campaign_state["crew_tasks"]

        del data._crew_task_scheduler
        restored = get_crew_task_scheduler(data)
        task = restored.get_task(task_id)

        self.assertEqual(task["state"], "running")
        self.assertEqual(task["assigned_crew_id"], "mechanic-1")
        self.assertEqual(task["metadata"]["work_seconds"], saved["tasks"][0]["metadata"]["work_seconds"])
        self.assertEqual(restored.reservations, {"mechanic-1": task_id})

    def test_old_campaign_without_scheduler_keeps_legacy_pump_rate(self):
        data = self.make_flooded_data()
        self.assertNotIn("crew_tasks", data.campaign_state)
        advance_systems(data, 1.0)
        self.assertNotIn("crew_tasks", data.campaign_state)
        self.assertLess(data.flooding_percent, 20.0)


if __name__ == "__main__":
    unittest.main()
