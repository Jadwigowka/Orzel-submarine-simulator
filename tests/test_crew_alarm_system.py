"""Testy centralnej reakcji zadań załogi na alarm lotniczy."""
import unittest
from types import SimpleNamespace

from crew_alarm_system import advance_crew_alarm_response
from damage_model import COMPARTMENT_KEYS, ensure_damage_state
from game_core import GameData, advance_systems
from pump_system import get_crew_task_scheduler


class CrewAlarmResponseTests(unittest.TestCase):
    def make_data(self, alert=0.0):
        return SimpleNamespace(
            crew={
                "mechanic": {"id": "mechanic", "specialty": "mechanika", "health": 100, "fatigue": 10},
                "sailor": {"id": "sailor", "role": "Marynarz", "health": 100, "fatigue": 5},
            },
            campaign_state={"world": {"air_alert": alert}},
        )

    def start_task(self, scheduler, task_id, task_type, crew_id, interruptible=True):
        scheduler.add_task(
            task_id, task_type, task_id, priority=10, duration=20.0,
            interruptible=interruptible,
        )
        scheduler.assign(task_id, crew_id)
        scheduler.start(task_id)

    def test_alarm_pauses_different_task_types_and_releases_reservations(self):
        data = self.make_data(alert=15.0)
        scheduler = get_crew_task_scheduler(data)
        self.start_task(scheduler, "repair-engine", "repair", "mechanic")
        self.start_task(scheduler, "watch-sonar", "watch", "sailor")
        scheduler.advance("repair-engine", 4.0)
        scheduler.advance("watch-sonar", 2.0)

        interrupted = advance_crew_alarm_response(data)

        self.assertEqual(set(interrupted), {"repair-engine", "watch-sonar"})
        self.assertEqual(scheduler.reservations, {})
        for task_id, progress in (("repair-engine", 4.0), ("watch-sonar", 2.0)):
            task = scheduler.get_task(task_id)
            self.assertEqual(task["state"], "paused")
            self.assertEqual(task["interrupt_reason"], "alarm_lotniczy")
            self.assertEqual(task["progress"], progress)
            self.assertIsNone(task["assigned_crew_id"])
        self.assertEqual(data.campaign_state["crew_tasks"], scheduler.to_dict())

    def test_non_interruptible_task_keeps_its_reservation(self):
        data = self.make_data(alert=5.0)
        scheduler = get_crew_task_scheduler(data)
        self.start_task(scheduler, "critical-valve", "critical", "mechanic", interruptible=False)

        self.assertEqual(advance_crew_alarm_response(data), [])
        self.assertEqual(scheduler.get_task("critical-valve")["state"], "running")
        self.assertEqual(scheduler.reservations, {"mechanic": "critical-valve"})

    def test_repeated_alarm_steps_also_interrupt_tasks_started_during_alarm(self):
        data = self.make_data(alert=8.0)
        scheduler = get_crew_task_scheduler(data)
        self.start_task(scheduler, "repair-one", "repair", "mechanic")
        self.assertEqual(advance_crew_alarm_response(data), ["repair-one"])
        self.assertEqual(advance_crew_alarm_response(data), [])

        self.start_task(scheduler, "repair-two", "repair", "mechanic")
        self.assertEqual(advance_crew_alarm_response(data), ["repair-two"])
        self.assertEqual(scheduler.get_task("repair-two")["state"], "paused")
        self.assertEqual(scheduler.reservations, {})

    def test_clearing_alarm_leaves_task_paused_and_adapter_can_resume_it(self):
        data = self.make_data(alert=2.0)
        scheduler = get_crew_task_scheduler(data)
        self.start_task(scheduler, "repair-engine", "repair", "mechanic")
        advance_crew_alarm_response(data)

        data.campaign_state["world"]["air_alert"] = 0.0
        self.assertEqual(advance_crew_alarm_response(data), [])
        self.assertEqual(scheduler.get_task("repair-engine")["state"], "paused")
        scheduler.assign("repair-engine", "mechanic")
        scheduler.start("repair-engine")
        self.assertEqual(scheduler.get_task("repair-engine")["state"], "running")

    def test_game_simulation_applies_alarm_response_before_station_adapters(self):
        data = GameData()
        data.set_boat("orzel")
        data.crew = {
            "mechanic": {"id": "mechanic", "specialty": "mechanika", "health": 100, "fatigue": 10},
        }
        data.campaign_state["world"] = {"air_alert": 5.0}
        scheduler = get_crew_task_scheduler(data)
        self.start_task(scheduler, "repair-engine", "repair", "mechanic")

        advance_systems(data, 1.0)

        self.assertEqual(scheduler.get_task("repair-engine")["state"], "paused")
        self.assertEqual(scheduler.reservations, {})

    def test_alarm_pauses_real_pump_adapter_and_preserves_work_progress(self):
        data = GameData()
        data.set_boat("orzel")
        data.crew = {
            "mechanic": {
                "id": "mechanic", "role": "Mechanik", "specialty": "mechanika",
                "skill": 50, "health": 100, "fatigue": 0,
            }
        }
        damage = ensure_damage_state(data)
        for compartment in COMPARTMENT_KEYS:
            damage[compartment]["flooding"] = 20.0
            damage[compartment]["leak_rate"] = 0.0
        data.flooding_percent = 20.0
        scheduler = get_crew_task_scheduler(data)

        advance_systems(data, 1.0)
        running = scheduler.list_tasks(states=("running",))
        self.assertEqual(len(running), 1)
        pump_task_id = running[0]["task_id"]
        work_before = running[0]["metadata"]["work_seconds"]
        progress_before = running[0]["progress"]

        data.campaign_state.setdefault("world", {})["air_alert"] = 20.0
        advance_systems(data, 1.0)

        paused = scheduler.get_task(pump_task_id)
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["interrupt_reason"], "alarm_lotniczy")
        self.assertEqual(paused["metadata"]["work_seconds"], work_before)
        self.assertEqual(paused["progress"], progress_before)
        self.assertEqual(paused["assigned_crew_id"], None)
        self.assertEqual(scheduler.reservations, {})

        data.campaign_state["world"]["air_alert"] = 0.0
        advance_systems(data, 1.0)
        resumed = scheduler.get_task(pump_task_id)
        self.assertEqual(resumed["state"], "running")
        self.assertEqual(resumed["progress"], progress_before)
        self.assertEqual(resumed["metadata"]["work_seconds"], work_before + 1.0)
        self.assertEqual(scheduler.reservations, {"mechanic": pump_task_id})
    def test_no_alarm_does_not_initialize_or_modify_scheduler(self):
        data = self.make_data(alert=0.0)
        self.assertEqual(advance_crew_alarm_response(data), [])
        self.assertFalse(hasattr(data, "_crew_task_scheduler"))
        self.assertNotIn("crew_tasks", data.campaign_state)


if __name__ == "__main__":
    unittest.main()
