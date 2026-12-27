"""Regresje odtwarzania rezerwacji po zmianie składu załogi."""

import unittest

from crew_task_scheduler import CrewTaskScheduler
from damage_model import COMPARTMENT_KEYS, ensure_damage_state
from game_core import GameData, advance_systems
from pump_system import get_crew_task_scheduler


class SchedulerRosterReconciliationTests(unittest.TestCase):
    def mechanic(self, member_id):
        return {
            "id": member_id,
            "name": member_id,
            "role": "Mechanik",
            "specialty": "mechanika",
            "skill": 50,
            "health": 100,
            "fatigue": 0,
        }

    def make_flooded_data(self, crew):
        data = GameData()
        data.set_boat("orzel")
        data.crew = crew
        damage = ensure_damage_state(data)
        for compartment in COMPARTMENT_KEYS:
            damage[compartment]["flooding"] = 20.0
        data.flooding_percent = 20.0
        return data

    def test_roster_change_keeps_valid_assignment_and_drops_orphan(self):
        crew = {"kept": self.mechanic("kept"), "removed": self.mechanic("removed")}
        data = GameData()
        data.set_boat("orzel")
        data.crew = crew
        scheduler = CrewTaskScheduler(crew, [
            {
                "task_id": "valid-task",
                "task_type": "repair",
                "target": "engine",
                "state": "running",
                "assigned_crew_id": "kept",
                "progress": 3.0,
                "duration": 10.0,
                "required_specialties": ["mechanika"],
            },
            {
                "task_id": "orphan-task",
                "task_type": "repair",
                "target": "radio",
                "state": "running",
                "assigned_crew_id": "removed",
                "progress": 2.0,
                "duration": 10.0,
                "required_specialties": ["mechanika"],
            },
        ])
        data._crew_task_scheduler = scheduler

        data.crew = {"kept": self.mechanic("kept")}
        refreshed = get_crew_task_scheduler(data)

        self.assertIs(refreshed, scheduler)
        self.assertEqual(refreshed.reservations, {"kept": "valid-task"})
        valid = refreshed.get_task("valid-task")
        orphan = refreshed.get_task("orphan-task")
        self.assertEqual(valid["state"], "running")
        self.assertEqual(valid["assigned_crew_id"], "kept")
        self.assertEqual(valid["progress"], 3.0)
        self.assertEqual(orphan["state"], "queued")
        self.assertIsNone(orphan["assigned_crew_id"])
        self.assertEqual(orphan["progress"], 2.0)

    def test_duplicate_assignment_reserves_member_only_once(self):
        data = GameData()
        data.set_boat("orzel")
        data.crew = {"mechanic": self.mechanic("mechanic")}
        data.campaign_state["crew_tasks"] = {"tasks": [
            {
                "task_id": "first",
                "task_type": "repair",
                "target": "engine",
                "state": "running",
                "assigned_crew_id": "mechanic",
            },
            {
                "task_id": "second",
                "task_type": "pump",
                "target": "bilge",
                "state": "running",
                "assigned_crew_id": "mechanic",
            },
        ]}

        scheduler = get_crew_task_scheduler(data)

        self.assertEqual(scheduler.reservations, {"mechanic": "first"})
        self.assertEqual(scheduler.get_task("first")["state"], "running")
        second = scheduler.get_task("second")
        self.assertEqual(second["state"], "queued")
        self.assertIsNone(second["assigned_crew_id"])

    def test_active_repair_task_keeps_progress_and_reserved_resources(self):
        old_crew = {"old-mechanic": self.mechanic("old-mechanic")}
        scheduler = CrewTaskScheduler(old_crew)
        scheduler.add_task(
            "repair-engine",
            "repair",
            "engine",
            required_specialties=("mechanika",),
            duration=10.0,
            metadata={"reserved_parts": 1, "reserved_money": 120},
        )
        scheduler.assign("repair-engine", "old-mechanic")
        scheduler.start("repair-engine")
        scheduler.advance("repair-engine", 4.0)

        restored = CrewTaskScheduler(
            {"new-mechanic": self.mechanic("new-mechanic")},
            scheduler.to_dict()["tasks"],
        )

        task = restored.get_task("repair-engine")
        self.assertEqual(task["state"], "queued")
        self.assertIsNone(task["assigned_crew_id"])
        self.assertEqual(task["progress"], 4.0)
        self.assertEqual(task["metadata"]["reserved_parts"], 1)
        self.assertEqual(task["metadata"]["reserved_money"], 120)
        self.assertEqual(restored.reservations, {})

    def test_active_pump_reconciles_to_new_crew_without_losing_work(self):
        data = self.make_flooded_data({"old-mechanic": self.mechanic("old-mechanic")})
        scheduler = get_crew_task_scheduler(data)

        advance_systems(data, 1.0)
        task = scheduler.list_tasks(states=("running",))[0]
        task_id = task["task_id"]
        worked_before = task["metadata"]["work_seconds"]
        self.assertEqual(task["assigned_crew_id"], "old-mechanic")

        data.crew = {"new-mechanic": self.mechanic("new-mechanic")}
        refreshed = get_crew_task_scheduler(data)

        self.assertEqual(refreshed.reservations, {})
        queued = refreshed.get_task(task_id)
        self.assertEqual(queued["state"], "queued")
        self.assertIsNone(queued["assigned_crew_id"])

        advance_systems(data, 1.0)

        resumed = refreshed.get_task(task_id)
        self.assertEqual(resumed["state"], "running")
        self.assertEqual(resumed["assigned_crew_id"], "new-mechanic")
        self.assertGreater(resumed["metadata"]["work_seconds"], worked_before)
        self.assertEqual(refreshed.reservations, {"new-mechanic": task_id})


if __name__ == "__main__":
    unittest.main()
