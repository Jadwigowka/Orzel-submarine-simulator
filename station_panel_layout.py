"""Czyste reguły rozmieszczenia informacji w pulpitach stanowisk.

Moduł nie zależy od Arcade, dzięki czemu ograniczenia układu można testować
bez inicjalizowania okna ani renderera.
"""

CONTACT_LIST_STATIONS = frozenset({
    "torpedoes", "torpedoes_aft", "deck_gun", "sonar",
})
MAX_STATUS_ROWS = 4
CONTACT_PANEL_STATUS_ROWS = 3
PANEL_HEIGHT = 390
STATUS_FIRST_ROW_OFFSET = 105
STATUS_ROW_SPACING = 25


def visible_status_rows(station, rows):
    """Zwraca wszystkie wiersze mieszczące się nad sekcją kontaktów/przyciskami."""
    limit = CONTACT_PANEL_STATUS_ROWS if station in CONTACT_LIST_STATIONS else MAX_STATUS_ROWS
    return tuple(rows[:limit])


def status_row_y(panel_top, index):
    """Pozycja bazowa wiersza liczona od górnej krawędzi karty pulpitu."""
    index = int(index)
    if index < 0:
        raise ValueError("Indeks wiersza nie może być ujemny.")
    return float(panel_top) - STATUS_FIRST_ROW_OFFSET - index * STATUS_ROW_SPACING
