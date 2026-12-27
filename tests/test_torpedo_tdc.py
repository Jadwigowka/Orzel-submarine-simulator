import unittest
from types import SimpleNamespace

from game_core import GameData, advance_sonar, advance_torpedoes, fire_torpedo
from save_system import from_dict, to_dict
from ship_commands import execute
from torpedo_tdc import (
    advance_report_age,
    contact_report,
    manual_tdc_solution,
    record_observation,
    set_manual_tdc_data,
)


class TorpedoTdcTests(unittest.TestCase):
    def setUp(self):
        self.data = SimpleNamespace(
            position_x_nm=0.0,
            position_y_nm=0.0,
            campaign_state={},
        )
        self.contact = {
            "id": "C-01",
            "x_nm": 4.0,
            "y_nm": 0.0,
            "course": 90.0,
            "speed": 8.0,
            "confidence": 90.0,
        }

    def test_observation_records_bearing_and_range_without_exposing_live_target_fields(self):
        record_observation(self.data, self.contact)
        report = contact_report(self.contact)
        self.assertEqual(report["bearing_degrees"], 0.0)
        self.assertAlmostEqual(report["range_nm"], 4.0)
        self.assertEqual(report["age_seconds"], 0.0)
        self.assertFalse(report["velocity_known"])

    def test_velocity_is_estimated_from_two_observations(self):
        record_observation(self.data, self.contact)
        advance_report_age(self.contact, 3600.0)
        self.contact["x_nm"] = 4.0
        self.contact["y_nm"] = -8.0
        record_observation(self.data, self.contact)
        report = contact_report(self.contact)
        self.assertTrue(report["velocity_known"])
        self.assertAlmostEqual(report["speed_knots"], 8.0)
        self.assertAlmostEqual(report["course_degrees"], 90.0)

    def test_estimated_course_updates_after_target_maneuver(self):
        record_observation(self.data, self.contact)
        advance_report_age(self.contact, 3600.0)
        self.contact["y_nm"] = -8.0
        record_observation(self.data, self.contact)
        self.assertAlmostEqual(contact_report(self.contact)["course_degrees"], 90.0)
        advance_report_age(self.contact, 3600.0)
        self.contact["x_nm"] = 12.0
        record_observation(self.data, self.contact)
        report = contact_report(self.contact)
        self.assertAlmostEqual(report["speed_knots"], 8.0)
        self.assertAlmostEqual(report["course_degrees"], 0.0)

    def test_wrong_manual_speed_changes_solution(self):
        set_manual_tdc_data(self.data, "C-01", 0.0, 4.0, 90.0, 8.0)
        slower_estimate = manual_tdc_solution(self.data, self.contact)
        set_manual_tdc_data(self.data, "C-01", 0.0, 4.0, 90.0, 20.0)
        faster_estimate = manual_tdc_solution(self.data, self.contact)
        self.assertIsNotNone(slower_estimate)
        self.assertIsNotNone(faster_estimate)
        self.assertNotEqual(slower_estimate, faster_estimate)

    def test_report_confidence_decreases_with_age_and_stale_solution_is_rejected(self):
        record_observation(self.data, self.contact)
        self.assertIsNotNone(manual_tdc_solution(self.data, self.contact, use_manual_data=False))
        advance_report_age(self.contact, 601.0)
        self.assertLess(contact_report(self.contact)["confidence"], 90.0)
        self.assertIsNone(manual_tdc_solution(self.data, self.contact, use_manual_data=False))

    def test_lower_measurement_confidence_changes_the_firing_solution(self):
        record_observation(self.data, self.contact)
        accurate = manual_tdc_solution(self.data, self.contact, use_manual_data=False)
        self.contact["report_confidence"] = 20.0
        uncertain = manual_tdc_solution(self.data, self.contact, use_manual_data=False)
        self.assertIsNotNone(accurate)
        self.assertIsNotNone(uncertain)
        self.assertNotEqual(accurate, uncertain)

    def test_manual_data_produces_solution_without_reading_hidden_target_motion(self):
        set_manual_tdc_data(self.data, "C-01", 0.0, 4.0, 90.0, 8.0)
        self.contact.update(x_nm=999.0, y_nm=999.0, course=270.0, speed=40.0)
        solution = manual_tdc_solution(self.data, self.contact)
        self.assertIsNotNone(solution)
        self.assertGreater(solution[0], 0.0)
        self.assertLess(solution[0], 20.0)
        self.assertGreater(solution[1], 0.0)

    def test_invalid_manual_data_is_rejected(self):
        with self.assertRaises(ValueError):
            set_manual_tdc_data(self.data, "C-01", 0, -1, 0, 4)
        with self.assertRaises(ValueError):
            set_manual_tdc_data(self.data, "C-01", 0, 1, 0, 80)

    def test_legacy_contact_without_report_is_not_fire_solution(self):
        self.assertIsNone(manual_tdc_solution(self.data, {"id": "OLD"}))


class TorpedoTdcIntegrationTests(unittest.TestCase):
    def make_data(self):
        data = GameData()
        data.set_boat("orzel")
        data.sonar_contacts = [{
            "id": "C-01", "name": "Kontakt", "kind": "MERCHANT",
            "x_nm": 4.0, "y_nm": 0.0, "course": 90.0, "speed": 0.0,
            "noise": 1.0, "confidence": 100.0, "detected": True, "sunk": False,
        }]
        data.selected_target_id = "C-01"
        return data

    def test_manual_fire_uses_manual_measurement_instead_of_live_hidden_contact_position(self):
        data = self.make_data()
        data.campaign_state["tdc_mode"] = "MANUAL"
        execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 90.0, "speed_knots": 0.0,
        })
        contact = data.sonar_contacts[0]
        contact.update(x_nm=80.0, y_nm=40.0, course=270.0, speed=35.0)
        self.assertTrue(fire_torpedo(data, "DZIÓB"))
        self.assertAlmostEqual(data.active_torpedoes[-1]["course"], 0.0, places=4)

    def test_auto_mode_uses_observation_report_not_live_target_data(self):
        data = self.make_data()
        data.active_ping_timer = 8.0
        advance_sonar(data, 1.0)
        contact = data.sonar_contacts[0]
        contact.update(x_nm=80.0, y_nm=40.0, course=270.0, speed=35.0)
        self.assertTrue(fire_torpedo(data, "DZIÓB"))
        self.assertAlmostEqual(data.active_torpedoes[-1]["course"], 0.0, places=4)

    def test_auto_mode_refuses_contact_without_observation_report(self):
        data = self.make_data()
        self.assertFalse(fire_torpedo(data, "DZIÓB"))
        self.assertIn("DANYCH TDC", data.last_torpedo_message)

    def test_auto_mode_ignores_saved_manual_inputs(self):
        data = self.make_data()
        data.active_ping_timer = 8.0
        advance_sonar(data, 1.0)
        data.campaign_state["tdc_manual"] = {
            "target_id": "C-01", "bearing_degrees": 180.0,
            "range_nm": 4.0, "course_degrees": 0.0, "speed_knots": 0.0,
        }
        self.assertTrue(fire_torpedo(data, "DZIÓB"))
        self.assertAlmostEqual(data.active_torpedoes[-1]["course"], 0.0, places=4)

    def test_manual_tdc_data_ages_and_is_rejected_when_stale(self):
        data = self.make_data()
        execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 90.0, "speed_knots": 8.0,
        })
        advance_sonar(data, 601.0)
        self.assertIsNone(manual_tdc_solution(data, data.sonar_contacts[0]))

    def test_manual_tdc_uses_own_ship_position_at_measurement_time(self):
        data = self.make_data()
        execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 0.0, "speed_knots": 0.0,
        })
        data.position_x_nm = 1.0
        solution = manual_tdc_solution(data, data.sonar_contacts[0])
        self.assertIsNotNone(solution)
        self.assertAlmostEqual(solution[0], 0.0, places=5)

    def test_manual_mode_refuses_auto_report_without_manual_measurement(self):
        data = self.make_data()
        data.active_ping_timer = 8.0
        advance_sonar(data, 1.0)
        data.campaign_state["tdc_mode"] = "MANUAL"
        self.assertIsNotNone(contact_report(data.sonar_contacts[0]))
        self.assertFalse(fire_torpedo(data, "DZIÓB"))
        self.assertEqual(data.active_torpedoes, [])
        self.assertIn("wprowadź dane ręcznie", data.last_torpedo_message)

    def test_manual_tdc_command_accepts_explicit_officer_inputs(self):
        data = self.make_data()
        ok, _ = execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 90.0, "speed_knots": 8.0,
        })
        self.assertTrue(ok)
        self.assertEqual(data.campaign_state["tdc_mode"], "MANUAL")
        self.assertTrue(fire_torpedo(data, "DZIÓB"))

    def test_manual_tdc_command_rejects_unknown_or_undetected_contact(self):
        data = self.make_data()
        data.selected_target_id = None
        ok, message = execute(data, "tdc_manual_data", {
            "target_id": "UNKNOWN", "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 90.0, "speed_knots": 8.0,
        })
        self.assertFalse(ok)
        self.assertIn("WYKRYTEGO", message)
        self.assertNotIn("tdc_manual", data.campaign_state)

    def test_tdc_state_and_contact_report_survive_save_round_trip(self):
        data = self.make_data()
        data.active_ping_timer = 8.0
        advance_sonar(data, 1.0)
        data.depth = 30.0
        data.active_ping_timer = 0.0
        advance_sonar(data, 7.0)
        execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 90.0, "speed_knots": 8.0,
        })
        restored = from_dict(to_dict(data))
        self.assertEqual(restored.campaign_state["tdc_mode"], "MANUAL")
        self.assertEqual(restored.campaign_state["tdc_manual"]["target_id"], "C-01")
        restored_report = contact_report(restored.sonar_contacts[0])
        self.assertAlmostEqual(restored.sonar_contacts[0]["report_range_nm"], 4.0)
        self.assertEqual(restored_report["age_seconds"], 7.0)
        self.assertEqual(restored_report["confidence"], contact_report(data.sonar_contacts[0])["confidence"])
        self.assertEqual(restored.sonar_contacts[0]["report_own_x_nm"], 0.0)

    def test_report_ages_without_a_fresh_detection_and_keeps_measurement_confidence(self):
        data = self.make_data()
        data.depth = 30.0
        data.sonar_mode = "OFF"
        data.active_ping_timer = 0.0
        contact = data.sonar_contacts[0]
        record_observation(data, contact)
        original_confidence = contact["report_confidence"]
        advance_sonar(data, 12.0)
        self.assertEqual(contact["report_age_seconds"], 12.0)
        self.assertEqual(contact["report_confidence"], original_confidence)
        age_before_read = contact["report_age_seconds"]
        confidence_before_read = contact["report_confidence"]
        first_read = contact_report(contact)
        second_read = contact_report(contact)
        self.assertEqual(first_read, second_read)
        self.assertEqual(contact["report_age_seconds"], age_before_read)
        self.assertEqual(contact["report_confidence"], confidence_before_read)
        self.assertLess(first_read["confidence"], original_confidence)

    def test_reading_manual_solution_does_not_reset_age(self):
        data = self.make_data()
        set_manual_tdc_data(data, "C-01", 0.0, 4.0, 90.0, 8.0)
        advance_sonar(data, 45.0)
        contact = data.sonar_contacts[0]
        age_before = data.campaign_state["tdc_manual"]["age_seconds"]
        first = manual_tdc_solution(data, contact)
        second = manual_tdc_solution(data, contact)
        self.assertEqual(first, second)
        self.assertEqual(data.campaign_state["tdc_manual"]["age_seconds"], age_before)
        self.assertEqual(age_before, 45.0)

    def test_manual_tdc_age_handles_missing_campaign_state(self):
        data = SimpleNamespace(position_x_nm=0.0, position_y_nm=0.0, campaign_state=None)
        advance_sonar_data = data
        from torpedo_tdc import advance_manual_tdc_age
        advance_manual_tdc_age(advance_sonar_data, 0.25)
        self.assertIsNone(manual_tdc_solution(data, {"id": "C-01"}))

    def test_manual_tdc_solution_accepts_exact_age_limit_but_rejects_older_data(self):
        data = self.make_data()
        set_manual_tdc_data(data, "C-01", 0.0, 4.0, 90.0, 8.0)
        data.campaign_state["tdc_manual"]["age_seconds"] = 600.0
        self.assertIsNotNone(manual_tdc_solution(data, data.sonar_contacts[0]))
        data.campaign_state["tdc_manual"]["age_seconds"] = 600.001
        self.assertIsNone(manual_tdc_solution(data, data.sonar_contacts[0]))

    def test_empty_active_torpedo_list_is_safe(self):
        data = self.make_data()
        data.active_torpedoes = []
        advance_torpedoes(data, 10.0)
        self.assertEqual(data.active_torpedoes, [])
        restored = from_dict(to_dict(data))
        self.assertEqual(restored.active_torpedoes, [])

    def test_manual_tdc_fire_still_requires_flooded_and_armed_forward_tube(self):
        data = self.make_data()
        execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 0.0, "speed_knots": 0.0,
        })

        success, message = execute(data, "torpedo_fire_forward")
        self.assertFalse(success)
        self.assertIn("ZABEZPIECZONE", message)
        self.assertEqual(data.active_torpedoes, [])
        self.assertEqual(data.torpedos_in_magazine, 20)

        success, message = execute(data, "tubes_arm")
        self.assertFalse(success)
        self.assertIn("zalej", message.lower())
        self.assertTrue(execute(data, "tubes_flood_forward")[0])
        self.assertTrue(execute(data, "tubes_arm")[0])

        success, message = execute(data, "torpedo_fire_forward")
        self.assertTrue(success, message)
        self.assertEqual(data.active_torpedoes[-1]["launcher"], "DZIÓB")
        self.assertEqual(data.torpedos_in_magazine, 19)

    def test_manual_tdc_aft_fire_consumes_only_aft_tube(self):
        data = self.make_data()
        execute(data, "tdc_manual_data", {
            "bearing_degrees": 180.0, "range_nm": 4.0,
            "course_degrees": 0.0, "speed_knots": 0.0,
        })
        self.assertTrue(execute(data, "tubes_flood_aft")[0])
        self.assertTrue(execute(data, "tubes_arm")[0])

        success, message = execute(data, "torpedo_fire_aft")
        self.assertTrue(success, message)
        self.assertEqual(data.active_torpedoes[-1]["launcher"], "RUFA")
        tube_state = data.campaign_state["torpedo_tubes"]
        self.assertEqual(tube_state["bow_loaded"], 4)
        self.assertEqual(tube_state["stern_loaded"], 3)
        self.assertEqual(data.torpedos_in_magazine, 19)

    def test_manual_tdc_cannot_fire_when_magazine_is_empty(self):
        data = self.make_data()
        execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 0.0, "speed_knots": 0.0,
        })
        data.torpedos_in_magazine = 0
        self.assertTrue(execute(data, "tubes_flood_forward")[0])
        self.assertTrue(execute(data, "tubes_arm")[0])

        success, message = execute(data, "torpedo_fire_forward")
        self.assertFalse(success)
        self.assertIn("BRAK TORPED", message)
        self.assertEqual(data.active_torpedoes, [])
        self.assertEqual(data.torpedos_in_magazine, 0)
        self.assertEqual(data.campaign_state["torpedo_tubes"]["bow_loaded"], 4)

    def test_manual_mode_refuses_fire_after_contact_loses_detection_or_selection(self):
        for lost_detection in (True, False):
            with self.subTest(lost_detection=lost_detection):
                data = self.make_data()
                execute(data, "tdc_manual_data", {
                    "bearing_degrees": 0.0, "range_nm": 4.0,
                    "course_degrees": 90.0, "speed_knots": 0.0,
                })
                self.assertTrue(execute(data, "tubes_flood_forward")[0])
                self.assertTrue(execute(data, "tubes_arm")[0])
                if lost_detection:
                    data.sonar_contacts[0]["detected"] = False
                else:
                    data.selected_target_id = None

                success, message = execute(data, "torpedo_fire_forward")
                self.assertFalse(success)
                self.assertIn("MANUAL", message)
                self.assertEqual(data.active_torpedoes, [])
                self.assertEqual(data.torpedos_in_magazine, 20)

    def test_incomplete_manual_tdc_refuses_armed_fire_without_key_error(self):
        data = self.make_data()
        data.campaign_state["tdc_mode"] = "MANUAL"
        data.campaign_state["tdc_manual"] = {
            "target_id": "C-01",
            "bearing_degrees": 0.0,
            "range_nm": 4.0,
            "course_degrees": 90.0,
            # speed_knots intentionally missing
        }
        self.assertIsNone(manual_tdc_solution(data, data.sonar_contacts[0]))
        self.assertTrue(execute(data, "tubes_flood_forward")[0])
        self.assertTrue(execute(data, "tubes_arm")[0])
        success, message = execute(data, "torpedo_fire_forward")
        self.assertFalse(success)
        self.assertIn("MANUAL", message)
        self.assertEqual(data.active_torpedoes, [])

    def test_load_discards_malformed_manual_tdc_save_data(self):
        data = self.make_data()
        payload = to_dict(data)
        payload["campaign_state"]["tdc_mode"] = "MANUAL"
        payload["campaign_state"]["tdc_manual"] = {
            "target_id": "C-01",
            "bearing_degrees": 0.0,
            "range_nm": 4.0,
            "course_degrees": 90.0,
            # corrupted legacy/manual save: required speed is missing
        }
        restored = from_dict(payload)
        self.assertNotIn("tdc_manual", restored.campaign_state)
        self.assertEqual(restored.campaign_state["tdc_mode"], "MANUAL")
        self.assertIsNone(manual_tdc_solution(restored, restored.sonar_contacts[0]))

    def test_manual_tdc_command_rejects_incomplete_measurement(self):
        data = self.make_data()
        success, message = execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 0.0,
        })
        self.assertFalse(success)
        self.assertIn("speed_knots", message)
        self.assertNotIn("tdc_manual", data.campaign_state)

    def test_manual_fire_refuses_when_selected_contact_loses_detection(self):
        data = self.make_data()
        execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 0.0, "speed_knots": 0.0,
        })
        self.assertTrue(execute(data, "tubes_flood_forward")[0])
        self.assertTrue(execute(data, "tubes_arm")[0])
        data.sonar_contacts[0]["detected"] = False

        success, message = execute(data, "torpedo_fire_forward")
        self.assertFalse(success)
        self.assertIn("MANUAL", message)
        self.assertEqual(data.active_torpedoes, [])
        self.assertEqual(data.torpedos_in_magazine, 20)

    def test_manual_fire_refuses_when_target_selection_is_cleared(self):
        data = self.make_data()
        execute(data, "tdc_manual_data", {
            "bearing_degrees": 0.0, "range_nm": 4.0,
            "course_degrees": 0.0, "speed_knots": 0.0,
        })
        self.assertTrue(execute(data, "tubes_flood_forward")[0])
        self.assertTrue(execute(data, "tubes_arm")[0])
        data.selected_target_id = None

        success, message = execute(data, "torpedo_fire_forward")
        self.assertFalse(success)
        self.assertIn("MANUAL", message)
        self.assertEqual(data.active_torpedoes, [])

    def test_malformed_manual_tdc_is_rejected_without_key_error(self):
        data = self.make_data()
        data.campaign_state["tdc_mode"] = "MANUAL"
        data.campaign_state["tdc_manual"] = {"target_id": "C-01", "bearing_degrees": 0.0}
        self.assertIsNone(manual_tdc_solution(data, data.sonar_contacts[0]))
        success, message = execute(data, "torpedo_fire_forward")
        self.assertFalse(success)
        self.assertEqual(data.active_torpedoes, [])

    def test_save_discards_incomplete_manual_tdc_without_crashing(self):
        data = self.make_data()
        data.campaign_state["tdc_mode"] = "MANUAL"
        data.campaign_state["tdc_manual"] = {"target_id": "C-01", "bearing_degrees": 0.0}
        restored = from_dict(to_dict(data))
        self.assertNotIn("tdc_manual", restored.campaign_state)
        self.assertIsNone(manual_tdc_solution(restored, restored.sonar_contacts[0]))

    def test_legacy_save_without_tdc_fields_remains_loadable(self):
        data = self.make_data()
        payload = to_dict(data)
        payload["campaign_state"].pop("tdc_mode", None)
        payload["campaign_state"].pop("tdc_manual", None)
        restored = from_dict(payload)
        self.assertNotIn("tdc_manual", restored.campaign_state)
        self.assertEqual(restored.campaign_state.get("tdc_mode", "AUTO"), "AUTO")

if ( __name__ == "__main__" ):
    unittest.main()
