import unittest

from game_core import GameData, advance_sonar
from periscope import PeriscopeView, can_use_periscope, compass_bearing, contact_bearing, measure_range
from save_system import from_dict, to_dict


class PeriscopeTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        self.data.interior_systems["periscope"] = "PODNIESIONY"

    def test_periscope_requires_raised_column(self):
        self.data.interior_systems["periscope"] = "SCHOWANY"
        self.assertFalse(can_use_periscope(self.data))

    def test_periscope_is_available_at_surface_and_periscope_depth(self):
        self.data.depth = 0
        self.assertTrue(can_use_periscope(self.data))
        self.data.depth = 12
        self.assertTrue(can_use_periscope(self.data))

    def test_periscope_is_unavailable_below_operating_depth(self):
        self.data.depth = 12.01
        self.assertFalse(can_use_periscope(self.data))

    def test_periscope_rejects_invalid_depth(self):
        self.data.depth = float("nan")
        self.assertFalse(can_use_periscope(self.data))

    def test_mouse_rotation_wraps_yaw_and_clamps_pitch(self):
        view = PeriscopeView()
        view.rotate(5000, 1000)
        self.assertGreaterEqual(view.yaw_degrees, -180)
        self.assertLess(view.yaw_degrees, 180)
        self.assertEqual(view.pitch_degrees, 35)
        view.rotate(0, -1000)
        self.assertEqual(view.pitch_degrees, -20)

    def test_zoom_is_clamped(self):
        view = PeriscopeView()
        view.zoom(100)
        self.assertEqual(view.fov_degrees, 6)
        view.zoom(-100)
        self.assertEqual(view.fov_degrees, 28)

    def test_reset_restores_default_optics(self):
        view = PeriscopeView()
        view.rotate(50, 20)
        view.zoom(4)
        view.reset()
        self.assertEqual((view.yaw_degrees, view.pitch_degrees, view.fov_degrees), (0, 0, 18))


class RangefinderTests(unittest.TestCase):
    def setUp(self):
        self.data = GameData()
        self.data.set_boat("orzel")
        self.contact = {"id": "C-01", "name": "K", "kind": "MERCHANT", "x_nm": 0.0, "y_nm": 3.0, "course": 0.0,
                        "speed": 5.0, "noise": 1.0, "confidence": 0.0, "detected": False}
        self.data.sonar_contacts = [self.contact]
        self.view = PeriscopeView()

    def test_bearing_is_a_true_compass_bearing(self):
        self.assertEqual(compass_bearing(0, 0), 90)
        self.view.yaw_degrees = -90
        self.assertEqual(compass_bearing(self.data.heading_degrees, self.view.yaw_degrees), 0)
        self.assertAlmostEqual(contact_bearing(self.data, self.contact)[0], 0)

    def test_target_must_be_in_the_crosshair(self):
        self.assertIsNone(measure_range(self.data, self.view))
        self.assertFalse(self.contact["detected"])

    def test_range_is_accurate_when_zoomed_in(self):
        self.view.yaw_degrees = -90
        self.view.zoom(100)
        contact, distance, identified = measure_range(self.data, self.view)
        self.assertIs(contact, self.contact)
        self.assertAlmostEqual(distance, 3.0, delta=0.15)
        self.assertTrue(identified)
        self.assertTrue(contact["detected"])

    def test_distant_target_needs_magnification_to_be_identified(self):
        self.view.yaw_degrees = -90
        self.contact["y_nm"] = 5.0
        self.assertFalse(measure_range(self.data, self.view)[2])
        self.view.zoom(100)
        self.assertTrue(measure_range(self.data, self.view)[2])

    def test_fog_hides_the_target(self):
        self.view.yaw_degrees = -90
        self.data.campaign_state["world"] = {"visibility_nm": 2.5}
        self.assertIsNone(measure_range(self.data, self.view))

    def test_observation_survives_save(self):
        self.view.yaw_degrees = -90
        self.view.zoom(100)
        measure_range(self.data, self.view)
        restored = from_dict(to_dict(self.data)).sonar_contacts[0]
        self.assertTrue(restored["identified"])
        self.assertAlmostEqual(restored["range_nm"], self.contact["range_nm"])

    def test_submerged_boat_sees_only_through_a_raised_periscope(self):
        self.data.depth = 10.0
        for _ in range(5):
            advance_sonar(self.data, 1.0)
        self.assertFalse(self.contact["detected"])
        self.data.interior_systems["periscope"] = "PODNIESIONY"
        for _ in range(5):
            advance_sonar(self.data, 1.0)
        self.assertTrue(self.contact["detected"])


if __name__ == "__main__":
    unittest.main()
