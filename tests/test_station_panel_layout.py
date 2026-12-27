"""Testy rozmieszczenia wierszy statusu pulpitów."""
import unittest

from station_panel_layout import (
    PANEL_HEIGHT,
    visible_status_rows,
    status_row_y,
)


class StationPanelLayoutTests(unittest.TestCase):
    def test_ballast_panel_displays_all_four_status_rows(self):
        rows = (
            "DZIOB — 20%",
            "RUFA — 30%",
            "TRYM +1.0°",
            "POWIETRZE SPRĘŻONE 80% | AKUMULATORY 70% | HYDRAULIKA 95%",
        )
        visible = visible_status_rows("ballast", rows)
        self.assertEqual(visible, rows)
        self.assertIn("HYDRAULIKA", visible[3])

    def test_contact_panels_reserve_space_for_contact_list(self):
        rows = ("status 1", "status 2", "status 3", "status 4")
        for station in ("torpedoes", "torpedoes_aft", "deck_gun", "sonar"):
            with self.subTest(station=station):
                self.assertEqual(
                    visible_status_rows(station, rows),
                    rows[:3],
                )

    def test_fourth_ballast_row_does_not_overlap_panel_buttons(self):
        bottom = 88
        top = bottom + PANEL_HEIGHT
        fourth_row_y = status_row_y(top, 3)
        button_row_top = bottom + 62 + 34
        self.assertGreater(fourth_row_y, button_row_top + 20)

    def test_negative_row_index_is_rejected(self):
        with self.assertRaises(ValueError):
            status_row_y(478, -1)


if __name__ == "__main__":
    unittest.main()
