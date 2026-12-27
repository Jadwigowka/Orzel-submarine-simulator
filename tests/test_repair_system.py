import unittest
from unittest.mock import patch

from campaign_management import advance_crew, ensure_campaign_data, field_repair, repair_system
from damage_model import ensure_damage_state
from game_core import GameData, advance_systems
from pump_system import get_crew_task_scheduler
from repair_system import advance_repair_tasks, cancel_repair_task
from save_system import from_dict, to_dict
from ship_inventory import ensure_inventory


class RepairCrewIntegrationTests(unittest.TestCase):
    def make_data(self, crew=None):
        data = GameData()
        data.set_boat("orzel")
        data.money = 10000
        data.crew = crew if crew is not None else {
            "mechanic": {
                "id": "mechanic",
                "name": "Mechanik",
                "role": "Mechanik",
                "specialty": "mechanika",
                "skill": 100,
                "health": 100,
                "fatigue": 0,
            }
        }
        ensure_campaign_data(data)
        return data

    def test_system_repair_is_scheduled_and_applied_only_after_work(self):
        data = self.make_data()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        before_money = data.money
        before_kits = ensure_inventory(data)["zestawy naprawcze"]

        ok, message = repair_system(data, "Silniki diesla")

        self.assertTrue(ok)
        self.assertIn("Zlecono naprawę", message)
        self.assertEqual(data.campaign_state["maintenance"]["Silniki diesla"], 50.0)
        self.assertEqual(data.money, before_money)
        self.assertEqual(ensure_inventory(data)["zestawy naprawcze"], before_kits)

        advance_crew(data, 60.0)

        self.assertEqual(data.campaign_state["maintenance"]["Silniki diesla"], 85.0)
        self.assertEqual(data.money, before_money - 420)
        self.assertEqual(ensure_inventory(data)["zestawy naprawcze"], before_kits - 1)
        tasks = get_crew_task_scheduler(data).list_tasks(states=("completed",))
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["assigned_crew_id"], None)

    def test_specialty_is_required_and_unavailable_crew_does_not_consume_resources(self):
        data = self.make_data({
            "sonarist": {
                "id": "sonarist", "name": "Sonarzysta", "role": "Sonarzysta",
                "specialty": "sonar", "skill": 90, "health": 100, "fatigue": 0,
            }
        })
        data.campaign_state["maintenance"]["Silniki diesla"] = 40.0
        before_money = data.money
        before_kits = ensure_inventory(data)["zestawy naprawcze"]

        self.assertTrue(repair_system(data, "Silniki diesla")[0])
        advance_crew(data, 120.0)

        task = get_crew_task_scheduler(data).list_tasks(states=("queued",))[0]
        self.assertEqual(task["required_specialties"], ["mechanika"])
        self.assertIsNone(task["assigned_crew_id"])
        self.assertEqual(data.campaign_state["maintenance"]["Silniki diesla"], 40.0)
        self.assertEqual(data.money, before_money)
        self.assertEqual(ensure_inventory(data)["zestawy naprawcze"], before_kits)

    def test_health_and_fatigue_control_repair_eligibility(self):
        data = self.make_data()
        member = data.crew["mechanic"]
        member["health"] = 10
        member["fatigue"] = 99
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0

        self.assertTrue(repair_system(data, "Silniki diesla")[0])
        advance_crew(data, 20.0)
        task = get_crew_task_scheduler(data).list_tasks(states=("queued",))[0]
        self.assertEqual(task["state"], "queued")
        self.assertEqual(get_crew_task_scheduler(data).reservations, {})

        member["health"] = 100
        member["fatigue"] = 0
        member["available"] = False
        advance_crew(data, 20.0)
        self.assertEqual(
            get_crew_task_scheduler(data).list_tasks(states=("queued",))[0]["state"],
            "queued",
        )

        member["available"] = True
        advance_crew(data, 60.0)
        self.assertEqual(data.campaign_state["maintenance"]["Silniki diesla"], 85.0)

    def test_losing_specialty_interrupts_active_repair(self):
        data = self.make_data()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        repair_system(data, "Silniki diesla")
        advance_crew(data, 1.0)
        scheduler = get_crew_task_scheduler(data)
        task = scheduler.list_tasks(states=("running",))[0]
        member = data.crew["mechanic"]
        member["specialty"] = "sonar"
        member["role"] = "Sonarzysta"

        advance_crew(data, 1.0)

        paused = scheduler.get_task(task["task_id"])
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["interrupt_reason"], "qualification_lost")
        self.assertEqual(scheduler.reservations, {})

    def test_skill_changes_repair_progress_rate(self):
        fast = self.make_data()
        slow = self.make_data()
        fast.crew["mechanic"]["skill"] = 100
        slow.crew["mechanic"]["skill"] = 0
        fast.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        slow.campaign_state["maintenance"]["Silniki diesla"] = 50.0

        repair_system(fast, "Silniki diesla")
        repair_system(slow, "Silniki diesla")
        advance_crew(fast, 10.0)
        advance_crew(slow, 10.0)

        fast_task = get_crew_task_scheduler(fast).list_tasks(states=("running",))[0]
        slow_task = get_crew_task_scheduler(slow).list_tasks(states=("running",))[0]
        self.assertGreater(fast_task["progress"], slow_task["progress"])

    def test_alarm_pauses_repair_and_releases_then_resumes_crew(self):
        data = self.make_data()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        repair_system(data, "Silniki diesla")
        scheduler = get_crew_task_scheduler(data)

        advance_crew(data, 10.0)
        task_id = scheduler.list_tasks(states=("running",))[0]["task_id"]
        progress_before_alarm = scheduler.get_task(task_id)["progress"]

        data.campaign_state["world"] = {"air_alert": 30}
        advance_crew(data, 10.0)
        paused = scheduler.get_task(task_id)
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["interrupt_reason"], "alarm")
        self.assertEqual(paused["progress"], progress_before_alarm)
        self.assertEqual(scheduler.reservations, {})

        data.campaign_state["world"]["air_alert"] = 0
        advance_crew(data, 40.0)
        self.assertEqual(scheduler.get_task(task_id)["state"], "completed")
        self.assertEqual(data.campaign_state["maintenance"]["Silniki diesla"], 85.0)

    def test_repair_respects_reservations_from_other_scheduler_tasks(self):
        data = self.make_data()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        scheduler = get_crew_task_scheduler(data)
        scheduler.add_task(
            "pump-test", "pump", "bow",
            required_specialties=("mechanika",), duration=0,
        )
        scheduler.assign("pump-test", "mechanic")
        scheduler.start("pump-test")

        repair_system(data, "Silniki diesla")
        advance_crew(data, 10.0)
        repair_task = next(
            task for task in scheduler.list_tasks()
            if task["task_type"] == "repair"
        )
        self.assertEqual(repair_task["state"], "queued")
        self.assertEqual(scheduler.reservations, {"mechanic": "pump-test"})

        scheduler.complete("pump-test")
        advance_crew(data, 60.0)
        self.assertEqual(data.campaign_state["maintenance"]["Silniki diesla"], 85.0)

    def test_repair_respects_actual_pump_task_reservation(self):
        data = self.make_data()
        damage = ensure_damage_state(data)
        for compartment in damage.values():
            compartment["flooding"] = 20.0
        data.flooding_percent = 20.0

        advance_systems(data, 1.0)
        scheduler = get_crew_task_scheduler(data)
        pump_task = scheduler.list_tasks(states=("running",))[0]
        self.assertEqual(pump_task["task_type"], "pump")
        self.assertEqual(pump_task["assigned_crew_id"], "mechanic")

        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        self.assertTrue(repair_system(data, "Silniki diesla")[0])
        advance_crew(data, 10.0)

        repair_task = next(
            task for task in scheduler.list_tasks()
            if task["task_type"] == "repair"
        )
        self.assertEqual(repair_task["state"], "queued")
        self.assertIsNone(repair_task["assigned_crew_id"])
        self.assertEqual(
            scheduler.reservations,
            {"mechanic": pump_task["task_id"]},
        )

        scheduler.complete(pump_task["task_id"])
        advance_crew(data, 60.0)
        self.assertEqual(
            data.campaign_state["maintenance"]["Silniki diesla"],
            85.0,
        )

    def test_global_air_alarm_interrupts_pump_and_repair_once(self):
        data = self.make_data({
            "mechanic-1": {
                "id": "mechanic-1", "name": "Mechanik 1", "role": "Mechanik",
                "specialty": "mechanika", "skill": 100, "health": 100, "fatigue": 0,
            },
            "mechanic-2": {
                "id": "mechanic-2", "name": "Mechanik 2", "role": "Mechanik",
                "specialty": "mechanika", "skill": 100, "health": 100, "fatigue": 0,
            },
        })
        damage = ensure_damage_state(data)
        for compartment in damage.values():
            compartment["flooding"] = 20.0
        data.flooding_percent = 20.0

        advance_systems(data, 1.0)
        scheduler = get_crew_task_scheduler(data)
        pump_task = scheduler.list_tasks(states=("running",))[0]
        self.assertEqual(pump_task["task_type"], "pump")

        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        self.assertTrue(repair_system(data, "Silniki diesla")[0])
        advance_crew(data, 1.0)
        repair_task = next(
            task for task in scheduler.list_tasks(states=("running",))
            if task["task_type"] == "repair"
        )
        pump_work_before_alarm = pump_task["metadata"]["work_seconds"]
        repair_progress_before_alarm = repair_task["progress"]

        data.campaign_state["world"] = {"air_alert": 15.0}
        with patch.object(scheduler, "interrupt", wraps=scheduler.interrupt) as interrupt:
            advance_systems(data, 1.0)
            advance_crew(data, 1.0)

        self.assertEqual(interrupt.call_count, 2)
        self.assertCountEqual(
            [call.args[0] for call in interrupt.call_args_list],
            [pump_task["task_id"], repair_task["task_id"]],
        )
        self.assertEqual(scheduler.get_task(pump_task["task_id"])["state"], "paused")
        self.assertEqual(scheduler.get_task(repair_task["task_id"])["state"], "paused")
        self.assertEqual(
            scheduler.get_task(pump_task["task_id"])["metadata"]["work_seconds"],
            pump_work_before_alarm,
        )
        self.assertEqual(
            scheduler.get_task(repair_task["task_id"])["progress"],
            repair_progress_before_alarm,
        )
        self.assertEqual(scheduler.reservations, {})

    def test_alarm_interruption_and_progress_survive_save_load(self):
        data = self.make_data()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        repair_system(data, "Silniki diesla")
        advance_crew(data, 10.0)
        scheduler = get_crew_task_scheduler(data)
        task_id = scheduler.list_tasks(states=("running",))[0]["task_id"]
        progress = scheduler.get_task(task_id)["progress"]

        payload = to_dict(data)
        restored_data = from_dict(payload)
        restored_scheduler = get_crew_task_scheduler(restored_data)
        restored_task = restored_scheduler.get_task(task_id)

        self.assertEqual(restored_task["state"], "running")
        self.assertEqual(restored_task["progress"], progress)
        self.assertEqual(restored_scheduler.reservations, {"mechanic": task_id})
        advance_crew(restored_data, 40.0)
        self.assertEqual(
            restored_data.campaign_state["maintenance"]["Silniki diesla"], 85.0
        )

    def test_field_hull_repair_uses_existing_damage_model(self):
        data = self.make_data()
        data.hull_integrity = 60.0
        data.flooding_percent = 30.0
        ensure_damage_state(data)

        ok, _ = field_repair(data)
        self.assertTrue(ok)
        self.assertEqual(data.hull_integrity, 60.0)
        advance_repair_tasks(data, 60.0)

        self.assertEqual(data.hull_integrity, 70.0)
        self.assertEqual(data.flooding_percent, 10.0)

    def test_cancelled_repair_releases_crew_and_refunds_reserved_resources(self):
        data = self.make_data()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        before_money = data.money
        before_kits = ensure_inventory(data)["zestawy naprawcze"]
        repair_system(data, "Silniki diesla")
        advance_crew(data, 1.0)
        scheduler = get_crew_task_scheduler(data)
        task = scheduler.list_tasks(states=("running",))[0]

        self.assertEqual(data.money, before_money - 420)
        self.assertEqual(ensure_inventory(data)["zestawy naprawcze"], before_kits - 1)
        progress_before_alarm = task["progress"]
        data.campaign_state["world"] = {"air_alert": 15.0}
        advance_crew(data, 1.0)
        paused = scheduler.get_task(task["task_id"])
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(paused["progress"], progress_before_alarm)
        self.assertEqual(scheduler.reservations, {})
        # Alarm zwalnia marynarza, ale zasoby pozostają zarezerwowane do końca/anulowania.
        self.assertEqual(data.money, before_money - 420)
        self.assertEqual(ensure_inventory(data)["zestawy naprawcze"], before_kits - 1)

        self.assertTrue(cancel_repair_task(data, task["task_id"]))
        self.assertEqual(data.money, before_money)
        self.assertEqual(ensure_inventory(data)["zestawy naprawcze"], before_kits)
        self.assertEqual(scheduler.reservations, {})

    def test_old_campaign_without_scheduler_state_migrates_lazily(self):
        data = self.make_data()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        payload = to_dict(data)
        payload["campaign_state"].pop("crew_tasks", None)

        restored = from_dict(payload)
        self.assertNotIn("crew_tasks", restored.campaign_state)
        self.assertTrue(repair_system(restored, "Silniki diesla")[0])
        advance_crew(restored, 60.0)

        self.assertEqual(restored.campaign_state["maintenance"]["Silniki diesla"], 85.0)
        self.assertIn("crew_tasks", restored.campaign_state)


if __name__ == "__main__":
    unittest.main()
