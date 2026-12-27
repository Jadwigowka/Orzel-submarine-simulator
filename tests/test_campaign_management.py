import sys
import types
import unittest
from unittest.mock import patch

try:
    import arcade  # noqa: F401
except ModuleNotFoundError:
    arcade_stub = types.ModuleType("arcade")
    arcade_stub.View = object
    sys.modules["arcade"] = arcade_stub

from game_core import GameData, current_max_speed
from combat_ai import mission_status, objective_text
from save_system import from_dict, to_dict
from ship_commands import execute
from campaign_management import (
    advance_crew,
    advance_side_mission,
    MISSIONS,
    buy_supply,
    choose_mission,
    crew_members,
    crew_readiness,
    ensure_campaign_data,
    PortManagementView,
    assign_role,
    assign_watch,
    hire_member,
    promote_member,
    record_mission,
    repair_system,
    treat_crew,
    service_ship,
)


class CampaignManagementTests(unittest.TestCase):
    def make_game(self):
        data = GameData()
        data.set_boat("orzel")
        data.captain = "Jan Grudziński"
        ensure_campaign_data(data)
        return data

    def test_port_tab_hover_uses_smooth_animation_state(self):
        view = PortManagementView.__new__(PortManagementView)
        view.tab = "crew"
        view.hover_target = None
        view.hover_amounts = {}
        view.mouse_x = -1.0
        view.mouse_y = -1.0

        view.on_mouse_motion(80, 580, 0, 0)
        self.assertEqual(view.hover_target, ("tab", "crew"))
        view.on_update(1 / 60)
        first_amount = view.hover_amounts[("tab", "crew")]
        self.assertGreater(first_amount, 0.0)
        self.assertLess(first_amount, 1.0)

        view.on_mouse_motion(700, 300, 0, 0)
        self.assertIsNone(view.hover_target)
        view.on_update(1 / 60)
        self.assertLess(view.hover_amounts[("tab", "crew")], first_amount)

    def test_port_action_hover_tracks_the_active_section(self):
        view = PortManagementView.__new__(PortManagementView)
        view.tab = "crew"
        view.data = self.make_game()
        view.hover_target = None
        view.hover_amounts = {}
        view.mouse_x = -1.0
        view.mouse_y = -1.0

        view.on_mouse_motion(100, 100, 0, 0)
        self.assertEqual(
            view.hover_target,
            ("action", "crew", "ZACIĄG: MARYNARZ"),
        )

    def test_depth_command_changes_target_in_one_metre_steps(self):
        data = self.make_game()
        data.ballast_level = 0.0
        ok, message = execute(data, "depth_step", 1)
        self.assertTrue(ok)
        self.assertAlmostEqual(data.ballast_level * 2.0, 1.0)
        self.assertIn("krok 1 m", message)
        ok, _ = execute(data, "depth_step", -1)
        self.assertTrue(ok)
        self.assertAlmostEqual(data.ballast_level * 2.0, 0.0)

    def test_side_patrol_objective_requires_ten_minutes_and_return(self):
        data = self.make_game()
        choose_mission(data, "patrol")
        data.position_x_nm = 2.0
        data.depth = 30.0
        advance_side_mission(data, 600.0)
        self.assertFalse(data.campaign_state["side_mission"]["completed"])
        data.position_x_nm = 0.0
        data.depth = 0.0
        advance_side_mission(data, 1.0)
        self.assertTrue(data.campaign_state["side_mission"]["completed"])
        before = data.money
        record_mission(data, "WON")
        self.assertEqual(data.money - before, MISSIONS["patrol"]["reward"] + 400)

    def test_initial_roster_respects_ship_complement(self):
        data = self.make_game()
        total, officers, morale = crew_readiness(data)
        self.assertGreater(total, 0)
        self.assertLessEqual(total, data.crew_capacity)
        self.assertEqual(officers, data.officer_capacity)
        self.assertGreaterEqual(morale, 0)

    def test_recruit_sailor_and_enforce_capacity(self):
        data = self.make_game()
        before = len(crew_members(data))
        ok, _ = hire_member(data, officer=False)
        self.assertTrue(ok)
        self.assertEqual(len(crew_members(data)), before + 1)
        data.crew_capacity = len(crew_members(data))
        ok, _ = hire_member(data, officer=False)
        self.assertFalse(ok)

    def test_officer_capacity_is_enforced(self):
        data = self.make_game()
        ok, message = hire_member(data, officer=True)
        self.assertFalse(ok)
        self.assertIn("etat", message)

    def test_selected_crew_member_can_change_station(self):
        data = self.make_game()
        sailor = next(member for member in crew_members(data) if not member["officer"])
        previous_role = sailor["role"]
        ok, _ = assign_role(data, sailor["id"])
        self.assertTrue(ok)
        self.assertNotEqual(sailor["role"], previous_role)

    def test_watch_assignment_cycles_through_six_watches(self):
        data = self.make_game()
        member = crew_members(data)[0]
        expected = ("Wachta I", "Wachta II", "Wachta III", "Wachta IV", "Wachta V", "Wachta VI", "Wachta I")
        observed = []
        for _ in range(7):
            ok, _ = assign_watch(data, member["id"])
            self.assertTrue(ok)
            observed.append(member["assigned_watch"])
        self.assertEqual(tuple(observed), expected)

    def test_promotion_requires_an_open_officer_post(self):
        data = self.make_game()
        sailor = next(member for member in crew_members(data) if not member["officer"])
        ok, _ = promote_member(data, sailor["id"])
        self.assertFalse(ok)
        data.officer_capacity += 1
        ok, _ = promote_member(data, sailor["id"])
        self.assertTrue(ok)
        self.assertTrue(data.crew[sailor["id"]]["officer"])

    def test_supplies_and_workshop_repairs(self):
        data = self.make_game()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50
        ok, _ = buy_supply(data, "spare_parts")
        self.assertTrue(ok)
        ok, _ = repair_system(data, "Silniki diesla")
        self.assertTrue(ok)
        self.assertEqual(data.campaign_state["maintenance"]["Silniki diesla"], 50)
        from repair_system import advance_repair_tasks
        advance_repair_tasks(data, 120.0)
        self.assertEqual(data.campaign_state["maintenance"]["Silniki diesla"], 85)

    def test_workshop_repairs_progress_while_port_view_is_open(self):
        data = self.make_game()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        ok, _ = repair_system(data, "Silniki diesla")
        self.assertTrue(ok)
        view = PortManagementView.__new__(PortManagementView)
        view.data = data
        view.hover_target = None
        view.hover_amounts = {}

        view.on_update(60.0)

        self.assertEqual(data.campaign_state["maintenance"]["Silniki diesla"], 85.0)

    def test_port_update_advances_repair_once_per_frame(self):
        from pump_system import get_crew_task_scheduler

        data = self.make_game()
        data.campaign_state["maintenance"]["Silniki diesla"] = 50.0
        self.assertTrue(repair_system(data, "Silniki diesla")[0])
        view = PortManagementView.__new__(PortManagementView)
        view.data = data
        view.hover_target = None
        view.hover_amounts = {}

        view.on_update(10.0)

        task = get_crew_task_scheduler(data).list_tasks(states=("running",))[0]
        member = data.crew[task["assigned_crew_id"]]
        efficiency = (
            (0.5 + float(member.get("skill", 45)) / 100.0)
            * (0.5 + float(member.get("health", 100)) / 200.0)
            * max(0.25, 1.0 - float(member.get("fatigue", 0)) / 125.0)
        )
        # Jedno wywołanie on_update ma naliczyć dokładnie jeden delta_time.
        self.assertAlmostEqual(task["progress"], 10.0 * efficiency)

    def test_hydraulics_are_available_in_workshop_repairs(self):
        data = self.make_game()
        self.assertIn("Hydraulika", data.campaign_state["maintenance"])
        data.campaign_state["maintenance"]["Hydraulika"] = 50.0
        ok, _ = buy_supply(data, "spare_parts")
        self.assertTrue(ok)
        ok, _ = repair_system(data, "Hydraulika")
        self.assertTrue(ok)
        self.assertEqual(data.campaign_state["maintenance"]["Hydraulika"], 50.0)
        from repair_system import advance_repair_tasks
        advance_repair_tasks(data, 120.0)
        self.assertEqual(data.campaign_state["maintenance"]["Hydraulika"], 85.0)

    def test_dock_repairs_hull_flooding_and_oxygen(self):
        data = self.make_game()
        data.hull_integrity = 80
        data.flooding_percent = 20
        ok, _ = service_ship(data, "hull")
        self.assertTrue(ok)
        self.assertEqual(data.hull_integrity, 100)
        self.assertEqual(data.flooding_percent, 0)
        data.oxygen_percent = 50
        ok, _ = service_ship(data, "oxygen")
        self.assertTrue(ok)
        self.assertEqual(data.oxygen_percent, 100)

    def test_mission_selection_and_report_reward(self):
        data = self.make_game()
        ok, _ = choose_mission(data, "patrol")
        self.assertTrue(ok)
        self.assertFalse(data.campaign_state["mission_selected"])
        record_mission(data, "WON")
        self.assertEqual(data.campaign_state["missions_completed"], 1)
        self.assertEqual(data.campaign_state["mission_history"][-1]["mission"], "Patrol bojowy")
        self.assertEqual(data.money, 4950)

    def test_food_consumption_and_medical_treatment(self):
        data = self.make_game()
        food_before = data.campaign_state["supplies"]["food"]
        data.position_x_nm = 1.0
        advance_crew(data, 3600)
        self.assertEqual(data.campaign_state["supplies"]["food"], food_before - 2)
        member = crew_members(data)[0]
        member["health"] = 50
        ok, _ = treat_crew(data)
        self.assertTrue(ok)
        self.assertEqual(member["health"], 75)

    def test_engine_maintenance_changes_performance(self):
        data = self.make_game()
        healthy = current_max_speed(data)
        data.campaign_state["maintenance"]["Silniki diesla"] = 50
        damaged = current_max_speed(data)
        self.assertLess(damaged, healthy)

    def test_patrol_and_reconnaissance_require_return_to_port(self):
        data = self.make_game()
        data.campaign_state.update({
            "mission_id": "patrol", "mission_selected": True, "has_left_port": True,
            "sea_seconds": 10800.0, "patrol_start_sea_seconds": 0.0,
        })
        data.game_minutes = 180
        data.campaign_state["has_left_port"] = False
        self.assertEqual(mission_status(data), "ACTIVE")
        data.campaign_state["has_left_port"] = True
        data.interior_systems["engines"] = "PRACUJĄ"
        self.assertEqual(mission_status(data), "ACTIVE")
        data.interior_systems["engines"] = "ZATRZYMANE"
        self.assertEqual(mission_status(data), "WON")
        data.campaign_state.update({"mission_id": "recon", "has_left_port": True})
        data.sonar_contacts = [{"detected": True}, {"detected": True}]
        self.assertEqual(mission_status(data), "WON")

    def test_patrol_time_only_advances_while_at_sea(self):
        data = self.make_game()
        data.campaign_state.update({
            "mission_id": "patrol",
            "mission_selected": True,
            "has_left_port": True,
            "sea_seconds": 0.0,
            "patrol_start_sea_seconds": 0.0,
        })
        data.game_minutes = 180.0
        data.interior_systems["engines"] = "ZATRZYMANE"

        advance_crew(data, 3 * 60 * 60)
        self.assertEqual(data.campaign_state["sea_seconds"], 0.0)
        self.assertEqual(mission_status(data), "ACTIVE")
        self.assertIn("180 min", objective_text(data))

        data.position_x_nm = 1.0
        advance_crew(data, 6000.0)
        self.assertEqual(mission_status(data), "ACTIVE")
        self.assertIn("80 min", objective_text(data))

        advance_crew(data, 4800.0)
        data.position_x_nm = 0.0
        self.assertEqual(data.campaign_state["sea_seconds"], 10800.0)
        self.assertEqual(mission_status(data), "WON")

    def test_old_campaign_migrates_patrol_clock_without_free_progress(self):
        data = self.make_game()
        data.campaign_state["sea_seconds"] = 5400.0
        data.campaign_state.pop("patrol_start_sea_seconds", None)

        ensure_campaign_data(data)

        self.assertEqual(data.campaign_state["sea_seconds"], 5400.0)
        self.assertEqual(data.campaign_state["patrol_start_sea_seconds"], 5400.0)

    def test_failed_mission_preparation_does_not_charge_wages_or_clear_contacts(self):
        data = self.make_game()
        old_money = data.money
        old_morale = [member["morale"] for member in crew_members(data)]
        old_contacts = [{"id": "previous-contact"}]
        data.sonar_contacts = old_contacts
        view = PortManagementView.__new__(PortManagementView)
        view.data = data
        view.return_view = None
        view.message = ""
        view.message_color = None

        with patch("game_core.initialize_sonar_contacts", side_effect=RuntimeError("test failure")):
            view._start_mission()

        self.assertEqual(data.money, old_money)
        self.assertEqual([member["morale"] for member in crew_members(data)], old_morale)
        self.assertEqual(data.sonar_contacts, old_contacts)
        self.assertIn("Nie udało się przygotować kontaktów", view.message)

    def test_campaign_state_survives_save_round_trip(self):
        data = self.make_game()
        data.campaign_state["supplies"]["food"] = 23
        data.campaign_state["mission_id"] = "recon"
        data.campaign_state["sea_seconds"] = 4567.0
        data.campaign_state["patrol_start_sea_seconds"] = 1234.0
        restored = from_dict(to_dict(data))
        self.assertEqual(restored.campaign_state["supplies"]["food"], 23)
        self.assertEqual(restored.campaign_state["mission_id"], "recon")
        self.assertEqual(restored.campaign_state["sea_seconds"], 4567.0)
        self.assertEqual(restored.campaign_state["patrol_start_sea_seconds"], 1234.0)


    def test_port_update_invokes_repair_advancement_once(self):
        from repair_system import advance_repair_tasks

        data = self.make_game()
        view = PortManagementView.__new__(PortManagementView)
        view.data = data
        view.hover_target = None
        view.hover_amounts = {}

        with patch(
            "repair_system.advance_repair_tasks",
            wraps=advance_repair_tasks,
        ) as advance_repairs:
            view.on_update(1.0)

        self.assertEqual(advance_repairs.call_count, 1)
        self.assertEqual(advance_repairs.call_args.args, (data, 1.0))


if __name__ == "__main__":
    unittest.main()
