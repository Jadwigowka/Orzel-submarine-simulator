"""Wspólne okno OpenGL dla testów uruchomieniowych.

Testy działają na prawdziwym kontekście i prawdziwej pętli GameView, ale okno
jest niewidoczne. Bez ekranu lub bez Arcade zostają pominięte, a nie zaliczone.
"""
import unittest

_window = None
_error = None


def window():
    global _window, _error
    if _window is None and _error is None:
        try:
            import arcade
            _window = arcade.Window(1280, 720, "test", visible=False)
        except Exception as error:  # brak ekranu, sterownika lub biblioteki
            _error = f"{type(error).__name__}: {error}"
    if _window is None:
        raise unittest.SkipTest(f"brak środowiska graficznego ({_error})")
    return _window


class GuiTestCase(unittest.TestCase):
    def setUp(self):
        self.window = window()
        import main
        from campaign_management import ensure_campaign_data
        from game_core import GameData, initialize_sonar_contacts
        self.main = main
        self.data = GameData()
        self.data.set_boat("orzel")
        self.data.starting_port = "Gdynia"
        self.data.captain = "Dowódca testowy"
        self.data.crew = {
            "test_sailor": {
                "id": "test_sailor",
                "name": "Marynarz testowy",
                "role": "Marynarz",
                "specialty": "torpedowy",
            }
        }
        ensure_campaign_data(self.data)
        self.data.campaign_state["mission_selected"] = True
        initialize_sonar_contacts(self.data)
        self.view = main.GameView(self.data)
        self.window.show_view(self.view)

    def event(self, name, *args):
        """Zdarzenie przechodzi tę samą drogę co w grze: kolejkę okna i stos widoku."""
        self.window.dispatch_event(name, *args)
        self.window.dispatch_pending_events()

    def press(self, *symbols):
        for symbol in symbols:
            self.event("on_key_press", symbol, 0)
            self.event("on_key_release", symbol, 0)

    def hold(self, symbol, seconds):
        self.event("on_key_press", symbol, 0)
        self.run_frames(seconds)
        self.event("on_key_release", symbol, 0)

    def run_frames(self, seconds, step=1 / 30):
        for _ in range(max(1, round(seconds / step))):
            self.window.current_view.on_update(step)

    def draw(self):
        self.window.switch_to()
        self.window.current_view.on_draw()
        self.assertEqual(self.window.ctx.error, None)
