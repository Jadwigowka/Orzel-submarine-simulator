"""Testy uruchomieniowe: prawdziwe okno, shadery i obsługa klawiszy GameView."""
import unittest

from tests.gui_support import GuiTestCase

try:
    from arcade import key as K
except ModuleNotFoundError:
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


if __name__ == "__main__":
    unittest.main()
