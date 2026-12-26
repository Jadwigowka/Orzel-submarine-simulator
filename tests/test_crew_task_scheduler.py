"""Testy niezależnego schedulera zadań załogi."""
import unittest

from crew_task_scheduler import CrewTaskError, CrewTaskScheduler


class CrewTaskSchedulerTests(unittest.TestCase):
    def setUp(self):
        self.crew = {
            "mechanic": {"id": "mechanic", "name": "Mechanik", "specialty": "mechanik", "fatigue": 20},
            "torpedoman": {"id": "torpedoman", "name": "Torpedysta", "specialty": "torpedowy", "fatigue": 5},
            "sailor": {"id": "sailor", "name": "Marynarz", "role": "Marynarz", "fatigue": 10},
        }
        self.scheduler = CrewTaskScheduler(self.crew)

    def test_assignment_reserves_crew_member(self):
        self.scheduler.add_task("pump-1", "pump", "bilge-a")
        self.scheduler.assign("pump-1", "mechanic")
        self.assertEqual(self.scheduler.reservations, {"mechanic": "pump-1"})
        self.assertNotIn("mechanic", self.scheduler.available_crew("pump-1"))

    def test_one_member_cannot_receive_two_tasks(self):
        self.scheduler.add_task("pump-1", "pump", "bilge-a")
        self.scheduler.add_task("repair-1", "repair", "engine")
        self.scheduler.assign("pump-1", "mechanic")
        with self.assertRaises(CrewTaskError):
            self.scheduler.assign("repair-1", "mechanic")

    def test_assign_next_selects_highest_priority_compatible_task(self):
        self.scheduler.add_task("low", "watch", "sonar", priority=1)
        self.scheduler.add_task("high", "repair", "engine", priority=9,
                                required_specialties=("mechanik",))
        task = self.scheduler.assign_next("mechanic")
        self.assertEqual(task["task_id"], "high")

    def test_specialty_is_enforced(self):
        self.scheduler.add_task("repair-1", "repair", "engine", required_specialties=("mechanik",))
        with self.assertRaises(CrewTaskError):
            self.scheduler.assign("repair-1", "torpedoman")
        self.scheduler.assign("repair-1", "mechanic")

    def test_assign_best_prefers_less_fatigued_qualified_member(self):
        self.scheduler.add_task("reload", "reload", "bow-tubes", required_specialties=("torpedowy",))
        task = self.scheduler.assign_best("reload")
        self.assertEqual(task["assigned_crew_id"], "torpedoman")

    def test_task_progress_completes_and_releases_member(self):
        self.scheduler.add_task("repair", "repair", "engine", duration=3.0)
        self.scheduler.assign("repair", "mechanic")
        self.scheduler.start("repair")
        self.assertFalse(self.scheduler.advance("repair", 1.0))
        self.assertTrue(self.scheduler.advance("repair", 2.0))
        task = self.scheduler.get_task("repair")
        self.assertEqual(task["state"], "completed")
        self.assertIsNone(task["assigned_crew_id"])
        self.assertEqual(self.scheduler.reservations, {})

    def test_indefinite_task_can_be_completed_explicitly(self):
        self.scheduler.add_task("watch", "watch", "sonar")
        self.scheduler.assign("watch", "sailor")
        self.scheduler.start("watch")
        self.assertTrue(self.scheduler.complete("watch"))
        self.assertEqual(self.scheduler.get_task("watch")["state"], "completed")
        self.assertEqual(self.scheduler.reservations, {})

    def test_alarm_interrupts_and_preserves_progress(self):
        self.scheduler.add_task("pump", "pump", "bilge-a", duration=10.0)
        self.scheduler.assign("pump", "mechanic")
        self.scheduler.start("pump")
        self.scheduler.advance("pump", 4.0)
        self.assertEqual(self.scheduler.interrupt_all("alarm"), ["pump"])
        task = self.scheduler.get_task("pump")
        self.assertEqual(task["state"], "paused")
        self.assertEqual(task["progress"], 4.0)
        self.assertEqual(task["interrupt_reason"], "alarm")
        self.assertEqual(self.scheduler.reservations, {})

    def test_non_interruptible_task_ignores_alarm(self):
        self.scheduler.add_task("critical", "critical", "valve", interruptible=False)
        self.scheduler.assign("critical", "mechanic")
        self.scheduler.start("critical")
        self.assertEqual(self.scheduler.interrupt_all("alarm"), [])
        self.assertEqual(self.scheduler.get_task("critical")["state"], "running")

    def test_cancel_releases_crew(self):
        self.scheduler.add_task("task", "repair", "engine")
        self.scheduler.assign("task", "mechanic")
        self.assertTrue(self.scheduler.cancel("task"))
        self.assertEqual(self.scheduler.reservations, {})
        self.assertEqual(self.scheduler.get_task("task")["state"], "cancelled")

    def test_save_restore_keeps_valid_reservations(self):
        self.scheduler.add_task("pump", "pump", "bilge-a", duration=8.0)
        self.scheduler.assign("pump", "mechanic")
        self.scheduler.start("pump")
        self.scheduler.advance("pump", 2.5)
        restored = CrewTaskScheduler.from_dict(self.crew, self.scheduler.to_dict())
        self.assertEqual(restored.reservations, {"mechanic": "pump"})
        self.assertEqual(restored.get_task("pump")["progress"], 2.5)

    def test_restore_discards_duplicate_or_unknown_reservations(self):
        raw = {"tasks": [
            {"task_id": "one", "task_type": "repair", "target": "engine",
             "state": "running", "assigned_crew_id": "mechanic"},
            {"task_id": "two", "task_type": "pump", "target": "bilge",
             "state": "running", "assigned_crew_id": "mechanic"},
            {"task_id": "three", "task_type": "watch", "target": "bridge",
             "state": "running", "assigned_crew_id": "missing"},
        ]}
        restored = CrewTaskScheduler.from_dict(self.crew, raw)
        self.assertEqual(restored.reservations, {"mechanic": "one"})
        self.assertEqual(restored.get_task("two")["state"], "queued")
        self.assertEqual(restored.get_task("three")["state"], "queued")

    def test_invalid_time_is_rejected(self):
        self.scheduler.add_task("task", "repair", "engine", duration=2.0)
        self.scheduler.assign("task", "mechanic")
        self.scheduler.start("task")
        with self.assertRaises(CrewTaskError):
            self.scheduler.advance("task", float("nan"))

    def test_tasks_are_sorted_by_priority(self):
        self.scheduler.add_task("low", "watch", "sonar", priority=1)
        self.scheduler.add_task("high", "repair", "engine", priority=10)
        self.assertEqual([task["task_id"] for task in self.scheduler.list_tasks()], ["high", "low"])


if __name__ == "__main__":
    unittest.main()
