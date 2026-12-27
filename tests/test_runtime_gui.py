"""Testy uruchomieniowe: prawdziwe okno, shadery i obsługa klawiszy GameView."""
import unittest
from random import Random
from unittest.mock import patch

from world_map import PORTS, is_sea
from tests.gui_support import GuiTestCase
import interior_layout as layout
from torpedo_system import flood_torpedo_tubes
from torpedo_system import tube_status
from ship_inventory import weapon_state
from torpedo_tdc import record_observation

try:
    # Arcade 3.x używa klawiszy Pyglet; import bezpośredni działa również,
    # gdy pakiet arcade jest zastępowany atrapą przez testy jednostkowe.
    from pyglet.window import key as K
except ImportError:  # brak zależności graficznych w środowisku testowym
    K = None


class StabilityTests(GuiTestCase):
    def test_every_combat_event_can_be_displayed(self):
        for kind in ("SHELL", "DEPTH_CHARGE", "TORPEDO_HIT", "GUN_HIT", "MINE_HIT", "NIEZNANE"):
            with self.subTest(kind=kind):
                self.data.combat_events.append({"kind": kind, "x_nm": 0.1, "y_nm": 0.1})
                self.run_frames(0.1)
                self.draw()

    def test_deck_gun_does_not_crash_the_game(self):
        contact = self.data.sonar_contacts[0]
        self.data.position_x_nm = 3.0
        contact.update(x_nm=3.5, y_nm=0.0, detected=True, confidence=100.0)
        self.data.selected_target_id = contact["id"]
        self.press(K.C)
        self.run_frames(0.5)
        self.draw()
        self.assertEqual(self.data.gun_ammo, 29)


class FirstPersonTests(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.press(K.I)
        self.interior = self.view.interior_renderer

    def visit(self, key):
        """Dojście pieszo; jeśli trzeba, przejście przez właściwą drabinkę."""
        target = layout.STATION_BY_KEY[key]
        if target.level != self.interior.level:
            ladder_key = "ladder_down" if self.interior.level == 1 else "ladder_up"
            self.interior.go_to(key)
            self.run_frames(16.0)
            self.assertEqual(self.interior.nearby_station().key, ladder_key)
            self.press(K.F)
            self.run_frames(1.6)
            self.assertEqual(self.interior.level, target.level)
        self.interior.go_to(key)
        self.run_frames(16.0)
        self.assertEqual(self.interior.path, [])
        self.assertEqual(self.interior.nearby_station().key, key)

    def test_view_opens_and_cursor_is_captured(self):
        self.assertTrue(self.view.interior_active)
        self.assertTrue(self.view.mouse_captured)
        self.draw()

    def test_wasd_moves_relative_to_the_camera(self):
        self.visit("ladder_up")
        self.interior.position = [-8.0, layout.eye_y(0), 0.0]
        self.interior.yaw = 0.0
        x, _, z = self.interior.position
        self.hold(K.W, 1.0)
        self.assertGreater(self.interior.position[0], x + 2.0)
        self.interior.yaw = 1.5707963
        self.hold(K.S, 0.1)
        self.hold(K.D, 0.5)
        self.assertLess(self.interior.position[0], x + 2.0)
        still = tuple(self.interior.position)
        self.run_frames(0.5)
        self.assertLess(abs(self.interior.position[0] - still[0]), 0.05)
        self.assertLess(abs(self.interior.position[2] - still[2]), 0.05)

    def test_mouse_turns_the_camera_and_pitch_is_limited(self):
        self.event("on_mouse_motion", 640, 360, 100, 0)
        self.assertAlmostEqual(self.interior.yaw, 0.4)
        self.event("on_mouse_motion", 640, 360, 0, 5000)
        self.assertLess(self.interior.pitch, 1.5)

    def test_tower_entry_does_not_trap_the_player(self):
        self.press(K.ESCAPE, K.K)
        before = tuple(self.interior.position)
        self.hold(K.W, 0.5)
        self.assertNotEqual(tuple(self.interior.position), before)

    def test_walking_through_all_compartments(self):
        self.visit("ladder_up")
        rooms = set()
        self.interior.position[0], self.interior.position[2] = -13.0, 0.0
        self.interior.yaw = 0.0
        for _ in range(400):
            self.view.pressed_keys = {K.W}
            self.view.on_update(1 / 30)
            rooms.add(self.interior._room_name())
        self.assertEqual(len(rooms), 6)

    def test_every_station_is_reachable_on_foot(self):
        for key in ("torpedoes", "torpedoes_aft", "engines", "radio", "weapons", "sonar", "mines", "chart", "periscope", "navigation"):
            with self.subTest(station=key):
                self.visit(key)

    def test_ship_can_be_sailed_without_leaving_the_interior(self):
        self.visit("engines")
        self.press(K.F, K.G, K.F)
        self.assertEqual(self.data.interior_systems["engines"], "PRACUJĄ")
        self.visit("navigation")
        self.press(K.F)
        self.assertFalse(self.view.mouse_captured)
        self.draw()
        self.press(K.W, K.W)
        self.assertEqual(self.data.speed_level, 3)
        heading, spot = self.data.heading_degrees, tuple(self.interior.position)
        self.hold(K.D, 2.0)
        self.assertGreater(self.data.heading_degrees, heading + 3)
        self.assertEqual(tuple(self.interior.position), spot)
        self.press(K.E, K.E, K.E, K.E, K.E)
        self.run_frames(6.0)
        self.assertGreater(self.data.depth, 4)
        self.assertGreater(self.data.position_x_nm, 0)
        self.press(K.F)
        self.assertTrue(self.view.mouse_captured)

    def test_panel_buttons_do_the_same_as_keys(self):
        self.interior.place_at("navigation")
        self.data.interior_systems["engines"] = "PRACUJĄ"
        self.press(K.F)
        buttons = {symbol: (left + width / 2, bottom + 5)
                   for symbol, _label, left, bottom, width, _height in self.view._panel_buttons()}
        self.event("on_mouse_press", *buttons[K.W], 1, 0)
        self.event("on_mouse_release", *buttons[K.W], 1, 0)
        self.assertEqual(self.data.speed_level, 1)
        self.event("on_mouse_press", *buttons[K.D], 1, 0)
        self.run_frames(1.0)
        turned = self.data.heading_degrees
        self.assertGreater(turned, 0.5)
        self.event("on_mouse_release", *buttons[K.D], 1, 0)
        self.run_frames(1.0)
        self.assertEqual(self.data.heading_degrees, turned)
        self.event("on_mouse_press", *buttons[K.F], 1, 0)
        self.assertIsNone(self.interior.active_station)

    def test_b_key_floods_tubes_without_opening_port_inside_submarine(self):
        self.visit("torpedoes")
        self.press(K.F)
        self.press(K.B)
        self.assertGreater(tube_status(self.data)["flooded"], 0)
        self.assertTrue(self.view.interior_active)

    def test_manual_torpedo_reload_uses_a_walking_crew_member(self):
        self.visit("torpedoes")
        self.press(K.F)
        walker = next(
            (member for member in self.interior.crew_walkers if member["name"] == "Marynarz testowy"),
            None,
        )
        self.assertIsNotNone(walker)
        for member in self.interior.crew_walkers:
            member["x"] = -12.0
            member["z"] = 0.0
        walker["x"] = 10.8
        self.press(K.B, K.U, K.SPACE)
        self.assertTrue(self.view.interior_active)
        self.assertEqual(tube_status(self.data)["bow_loaded"], 3)
        self.press(K.R)
        self.assertIsNotNone(self.interior.torpedo_reload_task)
        self.run_frames(5.0)
        self.assertIsNone(self.interior.torpedo_reload_task)
        status = tube_status(self.data)
        self.assertEqual(status["bow_loaded"], 4)
        self.assertEqual(status["bow_flooded"], 3)
        self.press(K.B)
        self.assertEqual(tube_status(self.data)["bow_flooded"], 4)

    def test_sonar_and_torpedo_stations_control_the_real_systems(self):
        self.interior.place_at("sonar")
        self.press(K.F, K.H)
        self.assertEqual(self.data.sonar_mode, "PASSIVE")
        self.data.sonar_contacts[0].update(x_nm=3.0, y_nm=0.0, detected=True, confidence=100.0)
        record_observation(self.data, self.data.sonar_contacts[0])
        self.press(K.T, K.F)
        self.draw()
        self.interior.place_at("torpedoes")
        self.assertTrue(flood_torpedo_tubes(self.data, "DZIÓB")[0])
        self.press(K.F, K.SPACE)
        self.assertEqual(self.data.active_torpedoes, [])
        self.press(K.U, K.SPACE)
        self.draw()
        self.assertEqual(len(self.data.active_torpedoes), 1)

    def test_cursor_mode_and_station_bar(self):
        self.visit("ladder_up")
        self.event("on_mouse_press", 640, 360, 4, 0)
        self.assertFalse(self.view.mouse_captured)
        self.draw()
        self.event("on_mouse_press", 20 + 103 * 2 + 30, 40, 1, 0)
        self.assertTrue(self.view.mouse_captured)
        self.run_frames(8.0)
        self.assertEqual(self.interior.nearby_station().key, "engines")

    def test_inventory_uses_real_stock(self):
        next(iter(self.data.crew.values()))["health"] = 30
        self.press(K.TAB)
        self.draw()
        self.press(K._1, K.TAB)
        self.assertEqual(dict(self.main.inventory_items(self.data))["apteczki"], 3)
        self.assertTrue(self.view.mouse_captured)

    def test_hatch_opens_to_walkable_deck_and_returns_inside(self):
        self.visit("ladder_up")
        self.press(K.F)
        self.assertIsNotNone(self.interior.ladder_transition)
        self.run_frames(1.6)
        self.assertEqual(self.interior.level, 1)
        self.draw()
        self.visit("hatch")
        self.data.depth = 20.0
        self.press(K.F)
        self.assertTrue(self.view.interior_active)
        self.assertEqual(self.interior.mode, "first")
        self.data.depth = 0.0
        self.data.speed_level = 1
        self.press(K.F)
        self.run_frames(2.8)
        self.assertTrue(self.view.interior_active)
        self.assertEqual(self.interior.mode, "deck")
        self.assertEqual(self.interior.level, 2)
        before = tuple(self.interior.position)
        self.hold(K.W, 0.5)
        self.assertNotEqual(tuple(self.interior.position), before)
        self.interior.position = [0.60, 1.95, -1.20]
        self.interior.yaw = -1.5707963
        self.assertEqual(self.interior.nearby_station().key, "deck_hatch")
        before_k = tuple(self.interior.position)
        self.press(K.K)
        self.assertEqual(self.interior.mode, "deck")
        self.assertEqual(tuple(self.interior.position), before_k)
        self.press(K.F)
        self.run_frames(2.6)
        self.assertEqual(self.interior.mode, "first")
        self.assertEqual(self.interior.level, 1)
        self.draw()

    def test_rear_torpedo_station_has_its_own_full_control_panel(self):
        self.visit("torpedoes_aft")
        self.press(K.F)
        self.assertEqual(self.interior.active_station, "torpedoes_aft")
        buttons = {label: symbol for symbol, label, *_ in self.view._panel_buttons()}
        self.assertIn("SPACJA  RUFOWA", buttons)
        target = self.data.sonar_contacts[0]
        target.update(x_nm=-3.0, y_nm=0.0, detected=True, confidence=100.0, sunk=False)
        record_observation(self.data, target)
        self.data.sonar_contacts = [target]
        panel_left, panel_bottom, *_ = self.view._station_panel_geometry()
        self.view._panel_click(panel_left + 120, panel_bottom + 183)
        self.assertEqual(self.data.selected_target_id, target["id"])
        self.assertTrue(flood_torpedo_tubes(self.data, "RUFA")[0])
        self.press(K.U, K.SPACE)
        self.assertEqual(self.data.active_torpedoes[-1]["launcher"], "RUFA")
        self.draw()

    def test_kiosk_helm_can_steer_and_change_depth(self):
        self.visit("ladder_up")
        self.press(K.F)
        self.assertIsNotNone(self.interior.ladder_transition)
        self.run_frames(1.6)
        self.assertEqual(self.interior.level, 1)
        self.data.interior_systems["engines"] = "PRACUJĄ"
        self.data.speed_level = 1
        self.interior.go_to("tower_helm")
        self.run_frames(8.0)
        self.assertEqual(self.interior.nearby_station().key, "tower_helm")
        self.press(K.F)
        heading = self.data.heading_degrees
        self.hold(K.D, 1.0)
        self.assertGreater(self.data.heading_degrees, heading)
        self.press(K.W)
        self.assertEqual(self.data.speed_level, 2)
        self.draw()

    def test_combat_periscope_is_accessible_from_kiosk(self):
        self.visit("ladder_up")
        self.press(K.F)
        self.assertIsNotNone(self.interior.ladder_transition)
        self.run_frames(1.6)
        self.interior.go_to("combat_periscope")
        self.run_frames(8.0)
        self.assertEqual(self.interior.nearby_station().key, "combat_periscope")
        self.press(K.F, K.P)
        self.assertTrue(self.view.periscope_active)
        self.draw()

    def test_entering_from_deck_places_the_player_inside_the_kiosk_without_teleport(self):
        self.interior.mode = "deck"
        self.interior.level = 2
        self.interior.position = [0.60, 1.95, -1.20]
        self.data.depth = 0.0
        self.assertEqual(self.interior.nearby_station().key, "deck_hatch")
        self.press(K.F)
        self.run_frames(0.7)  # właz musi się otworzyć przed rozpoczęciem przejścia
        self.assertIsNotNone(self.interior.ladder_transition)
        self.run_frames(2.0)
        self.assertEqual(self.interior.mode, "first")
        self.assertEqual(self.interior.level, 1)
        self.assertEqual(self.interior.nearby_station().key, "hatch")
        self.assertIsNone(self.interior.ladder_transition)

    def test_vis_can_also_fire_from_the_deck_spacebar(self):
        self.press(K.TAB, K._3, K.TAB)
        self.interior.mode = "deck"
        self.interior.level = 2
        before = weapon_state(self.data)["magazine"]
        self.press(K.SPACE)
        self.assertEqual(weapon_state(self.data)["magazine"], before - 1)
        self.assertGreater(weapon_state(self.data)["shot_flash"], 0.0)

    def test_deck_vis_can_be_equipped_and_fired(self):
        self.press(K.TAB, K._3, K.TAB)
        self.assertEqual(weapon_state(self.data)["weapon"], "VIS wz. 35")
        self.interior.mode = "deck"
        self.interior.level = 2
        before = weapon_state(self.data)["magazine"]
        self.event("on_mouse_press", 640, 360, 1, 0)
        self.assertEqual(weapon_state(self.data)["magazine"], before - 1)
        self.draw()

    def test_deck_heading_and_controls_follow_the_ship_axis(self):
        self.interior.mode = "deck"
        self.interior.level = 2
        self.interior.position = [0.60, 1.95, -1.20]
        self.interior.yaw = 0.0
        before_x, before_z = self.interior.position[0], self.interior.position[2]
        self.hold(K.W, 0.9)
        self.assertGreater(self.interior.position[0], before_x + 1.8)
        self.assertAlmostEqual(self.interior.position[2], before_z, delta=0.05)
        before_x, before_z = self.interior.position[0], self.interior.position[2]
        self.hold(K.D, 0.3)
        self.assertGreater(self.interior.position[2], before_z + 0.2)
        self.assertAlmostEqual(self.interior.position[0], before_x, delta=0.05)

    def test_deck_gun_is_reachable_and_has_operational_panel(self):
        self.interior.mode = "deck"
        self.interior.level = 2
        self.interior.position = [0.60, 1.95, -1.45]
        self.interior.go_to("deck_gun")
        self.run_frames(8.0)
        self.assertEqual(self.interior.path, [])
        self.assertEqual(self.interior.nearby_station().key, "deck_gun")
        self.press(K.F)
        self.assertEqual(self.interior.active_station, "deck_gun")
        contact = self.data.sonar_contacts[0]
        self.data.position_x_nm = 3.0
        contact.update(x_nm=3.5, y_nm=0.0, detected=True, confidence=100.0)
        self.data.selected_target_id = contact["id"]
        before_ammo = self.data.gun_ammo
        self.press(K.D, K.D, K.D)
        self.assertEqual(self.data.gun_bearing_degrees, 15.0)
        self.press(K.A, K.A, K.A)
        self.press(K.SPACE)
        self.assertEqual(self.data.gun_ammo, before_ammo - 1)
        self.assertGreater(self.interior.deck_gun_recoil, 0.0)
        self.draw()

    def test_cursor_returns_after_every_overlay(self):
        for key in (K.F1, K.F2, K.M):
            self.press(key)
            self.assertFalse(self.view.mouse_captured)
            self.draw()
            self.press(K.ESCAPE)
            self.assertTrue(self.view.mouse_captured)
        self.assertTrue(self.view.interior_active)

    def test_view_changes_release_and_restore_the_cursor(self):
        self.press(K.I, K.ESCAPE)
        self.assertIsInstance(self.window.current_view, self.main.PauseView)
        self.assertFalse(self.view.mouse_captured)
        self.draw()
        self.press(K.ESCAPE)
        self.assertIs(self.window.current_view, self.view)
        self.assertTrue(self.view.mouse_captured)

    def test_all_boats_have_a_working_interior(self):
        for boat in ("orzel", "wilk", "sokol", "jastrzab"):
            with self.subTest(boat=boat):
                self.data.set_boat(boat)
                view = self.main.GameView(self.data)
                self.window.show_view(view)
                view._enter_interior()
                self.draw()


class PeriscopeRuntimeTests(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.press(K.I)
        self.view.interior_renderer.place_at("periscope")

    def test_full_attack_through_the_periscope(self):
        self.data.position_x_nm = 10.0
        self.data.heading_degrees = 90.0  # na południe
        # Z zanurzenia: wynurzony okręt spłoszyłby cel i torpeda by chybiła.
        self.data.depth, self.data.ballast_level = 10.0, 5.0
        target = self.data.sonar_contacts[0]
        target.update(x_nm=10.0, y_nm=-1.5, speed=0.0, detected=True, confidence=100.0)
        self.press(K.P)
        self.assertFalse(self.view.periscope_active)
        self.press(K.F, K.P)
        self.assertTrue(self.view.periscope_active)
        self.draw()
        x, _y = self.view.renderer.project(target["x_nm"], target["y_nm"], 1.0)
        self.assertAlmostEqual(x, 640, delta=2)
        self.event("on_mouse_scroll", 640, 360, 0, 20)
        self.event("on_mouse_press", 640, 360, 1, 0)
        self.assertAlmostEqual(target["range_nm"], 1.5, delta=0.1)
        self.assertAlmostEqual(target["bearing"], 180.0)
        record_observation(self.data, target)
        self.assertTrue(flood_torpedo_tubes(self.data, "DZIÓB")[0])
        self.press(K.T, K.U, K.SPACE)
        self.draw()
        self.assertEqual(len(self.data.active_torpedoes), 1)
        for _ in range(700):
            self.view.on_update(0.25)
        self.assertTrue(target["sunk"])
        self.press(K.ESCAPE)
        self.assertFalse(self.view.periscope_active)
        self.assertTrue(self.view.interior_active)

    def test_periscope_screen_buttons_arm_and_fire_torpedo(self):
        self.assertTrue(flood_torpedo_tubes(self.data, "DZIÓB")[0])
        self.data.depth = 8.0
        self.data.ballast_level = 4.0
        self.press(K.F, K.P)
        self.assertTrue(self.view.periscope_active)
        self.assertTrue(self.view.mouse_captured)

        self.event("on_mouse_press", 640, 360, self.main.arcade.MOUSE_BUTTON_RIGHT, 0)
        self.assertFalse(self.view.mouse_captured)
        buttons = self.view._periscope_control_buttons()

        left, bottom, width, height = buttons["tubes_arm"]
        self.event("on_mouse_press", left + width / 2, bottom + height / 2, self.main.arcade.MOUSE_BUTTON_LEFT, 0)
        self.assertEqual(self.data.interior_systems["torpedoes"], "UZBROJONE")

        left, bottom, width, height = buttons["torpedo_fire"]
        self.event("on_mouse_press", left + width / 2, bottom + height / 2, self.main.arcade.MOUSE_BUTTON_LEFT, 0)
        self.assertEqual(len(self.data.active_torpedoes), 1)
        self.assertEqual(self.data.active_torpedoes[0]["guidance"], "STRAIGHT")
        self.assertEqual(self.data.torpedos_in_magazine, self.data.max_torpedo_in_magazine - 1)
        self.draw()

        self.event("on_mouse_press", 640, 360, self.main.arcade.MOUSE_BUTTON_RIGHT, 0)
        self.assertTrue(self.view.mouse_captured)

    def test_diving_closes_the_periscope(self):
        self.press(K.F, K.P)
        self.data.ballast_level = 20.0
        self.run_frames(15.0)
        self.assertFalse(self.view.periscope_active)
        self.draw()

    def test_periscope_needs_the_station(self):
        self.press(K.F)
        self.view.interior_renderer.place_at("engines")
        self.press(K.P)
        self.assertFalse(self.view.periscope_active)


class TimeControlTests(GuiTestCase):
    def test_time_skip_advances_the_campaign_exactly(self):
        minutes = self.data.game_minutes
        self.press(K.F6)
        self.run_frames(3.0)
        self.assertEqual(self.view.time_skip_remaining, 0.0)
        # 1 h przewinięta + 3 s zwykłej gry
        self.assertAlmostEqual(self.data.game_minutes - minutes, 60.05, places=3)

    def test_time_skip_is_refused_and_interrupted_when_engines_run(self):
        self.press(K.G, K.F6)
        self.assertEqual(self.view.time_skip_remaining, 0.0)
        self.press(K.G, K.F7)
        self.assertGreater(self.view.time_skip_remaining, 0.0)
        self.press(K.G)
        self.run_frames(0.1)
        self.assertEqual(self.view.time_skip_remaining, 0.0)

    def test_air_alert_restores_normal_time_and_can_be_evaded(self):
        self.data.position_x_nm = 9.0
        self.run_frames(0.1)  # inicjalizuje stan środowiska kampanii
        self.data.campaign_state["calendar"]["elapsed_seconds"] = 12 * 60 * 60
        self.data.sonar_contacts.clear()
        world = self.data.campaign_state["world"]
        self.press(K.X, K.X)
        self.assertEqual(self.view.time_scale, 20)
        world["air_patrol_remaining"] = 0.0
        # Izoluj test alarmu od geograficznej osłony portu i losowości generatora.
        with patch("world_simulation.within_port_safe_zone", return_value=False), \
             patch("world_simulation._next_rng", side_effect=lambda *_args: Random(4)):
            self.view.on_update(1 / 30)
        self.assertGreater(world["air_alert"], 15)
        self.assertEqual(self.view.time_scale, 1)
        self.draw()
        self.press(K.E)
        self.run_frames(20.0)
        self.assertEqual(self.data.hull_integrity, 100)

    def test_time_acceleration_steps(self):
        scales = []
        for _ in range(4):
            self.press(K.X)
            scales.append(self.view.time_scale)
        self.assertEqual(scales, [5, 20, 60, 120])

    def test_journal_opens_in_every_view(self):
        self.press(K.L)
        self.draw()
        self.press(K.L, K.I, K.L)
        self.draw()


class ChartTests(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.data.sonar_contacts.clear()

    def click(self, x, y):
        self.event("on_mouse_press", x, y, 1, 0)
        self.event("on_mouse_release", x, y, 1, 0)

    def click_geo(self, latitude, longitude):
        self.click(*self.view._open_chart().to_screen(latitude, longitude))

    def targets(self):
        return [p["name"] for p in self.data.campaign_state["navigation_route"] if not p.get("via")]

    def test_route_is_plotted_edited_and_drawn(self):
        self.press(K.M)
        self.draw()
        self.click_geo(*PORTS["Scapa Flow"][:2])
        self.assertEqual(self.targets(), ["Scapa Flow"])
        self.assertGreater(len(self.data.campaign_state["navigation_route"]), 1)
        self.click_geo(52.0, 25.0)  # ląd
        self.assertEqual(self.targets(), ["Scapa Flow"])
        self.assertIn("lądzie", self.view.map_message)
        self.click_geo(60.5, -2.0)
        self.assertEqual(len(self.targets()), 2)
        self.draw()
        self.press(K.BACKSPACE)
        self.assertEqual(self.targets(), ["Scapa Flow"])
        self.press(K.DELETE)
        self.assertEqual(self.data.campaign_state["navigation_route"], [])

    def test_wheel_zooms_at_the_cursor_and_drag_pans_without_adding_points(self):
        self.press(K.M)
        chart = self.view._open_chart()
        before = chart.to_geo(400, 300)
        self.event("on_mouse_scroll", 400, 300, 0, 3)
        self.assertAlmostEqual(chart.to_geo(400, 300)[0], before[0], places=6)
        self.event("on_mouse_press", 400, 300, 1, 0)
        self.event("on_mouse_drag", 460, 330, 60, 30, 1, 0)
        self.event("on_mouse_release", 460, 330, 1, 0)
        self.assertAlmostEqual(chart.to_geo(460, 330)[0], before[0], places=6)
        self.assertEqual(self.data.campaign_state.get("navigation_route", []), [])
        for scale in (0.0, 60000.0, 1e9):
            chart.scale = scale
            chart.center_on_ship()
            self.draw()

    def sail(self, port, hours):
        self.press(K.M)
        self.click_geo(*PORTS[port][:2])
        if self.data.interior_systems["engines"] != "PRACUJĄ":
            self.press(K.G)
        self.press(K.P)
        self.assertTrue(self.data.autopilot, self.view.map_message)
        self.view.speed_level = 4
        # Pięciosekundowe kroki przyspieszają długie rejsy; ruch nadal sprawdza
        # pośrednie pozycje co 0,05 Mm, więc nie pomija wąskich korytarzy.
        for _ in range(int(hours * 3600 / 5)):
            self.view._navigate(5.0)
            self.assertTrue(
                is_sea(self.data.world_latitude, self.data.world_longitude),
                f"{port}: autopilot crossed land at "
                f"({self.data.world_latitude:.5f}, {self.data.world_longitude:.5f}); "
                f"route_index={self.data.campaign_state.get('navigation_route_index')}",
            )
            if not self.data.autopilot:
                break
        route = self.data.campaign_state.get("navigation_route", [])
        route_index = int(self.data.campaign_state.get("navigation_route_index", 0))
        route_window = route[max(0, route_index - 2):route_index + 3]
        target = route[route_index] if route_index < len(route) else None
        self.assertEqual(
            self.data.current_port,
            port,
            f"{self.view.map_message}; warning={self.data.last_system_warning}; "
            f"autopilot={self.data.autopilot}; speed={self.data.speed_level}; "
            f"heading={self.data.heading_degrees:.2f}; "
            f"position=({self.data.position_x_nm:.2f},{self.data.position_y_nm:.2f}); "
            f"world=({self.data.world_latitude:.5f},{self.data.world_longitude:.5f}); "
            f"route_index={route_index}; target={target}; route_window={route_window}",
        )
        self.assertEqual((self.data.position_x_nm, self.data.speed_level), (0.0, 0))

    def test_autopilot_does_not_skip_via_waypoint_one_half_mile_early(self):
        self.data.world_latitude, self.data.world_longitude = PORTS["Gdynia"][:2]
        self.data.campaign_state["navigation_route"] = [
            {
                "latitude": self.data.world_latitude + 0.5 / 60.0,
                "longitude": self.data.world_longitude,
                "name": "Punkt pośredni",
                "via": True,
            },
            {
                "latitude": self.data.world_latitude + 1.0 / 60.0,
                "longitude": self.data.world_longitude,
                "name": "Cel",
            },
        ]
        self.data.campaign_state["navigation_route_index"] = 0
        self.data.autopilot = True
        self.data.interior_systems["engines"] = "PRACUJĄ"
        self.data.speed_level = 4
        self.view.speed_level = 4

        self.view._navigate(2.0)

        self.assertEqual(self.data.campaign_state["navigation_route_index"], 0)

    def test_autopilot_sails_to_neighbouring_ports_and_back(self):
        for port in ("Hel", "Gdynia", "Gdańsk", "Gdynia"):
            self.sail(port, 12)
            self.press(K.M)

    def test_autopilot_reaches_scapa_flow(self):
        self.sail("Scapa Flow", 60)

    def test_autopilot_returns_from_scapa_flow_to_gdynia(self):
        self.view._moor("Scapa Flow")
        self.sail("Gdynia", 60)

    def test_entering_another_port_by_hand_makes_it_current(self):
        self.data.world_latitude, self.data.world_longitude = PORTS["Hel"][:2]
        self.data.position_x_nm, self.data.position_y_nm = 9.4, 5.3
        self.run_frames(0.2)
        self.assertEqual(self.data.current_port, "Hel")
        self.assertLess(abs(self.data.position_x_nm), 0.5)


if __name__ == "__main__":
    unittest.main()
