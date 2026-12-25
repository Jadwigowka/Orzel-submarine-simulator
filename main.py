# Importy
import math
import copy
from pathlib import Path
import arcade
import arcade.gui
from arcade import shape_list
from pyglet.graphics import Batch
from submarine_3d import Submarine3DRenderer
from submarine_interior import SubmarineInteriorRenderer
from game_core import GameData, autopilot_goal, compass_degrees, current_max_speed, intercept_solution, advance_navigation, advance_systems, advance_sonar, advance_torpedoes, fire_deck_gun, set_engine_state, set_propulsion_mode, set_sonar_mode, trigger_active_sonar, select_sonar_target, fire_torpedo, teleport_near_nearest_enemy
from combat_ai import (PORT_RADIUS_NM, PORT_SAFE_ZONE_NM, advance_enemies, is_hunted,
                       mission_status, objective_text, port_distance, service_in_port)
from historical_data import HISTORICAL_COMMANDERS, commander_matches_boat
from save_system import save_game, load_game, SaveError, MAX_CAPTAIN_LENGTH
from campaign_management import PortManagementView, ensure_campaign_data, record_mission, advance_crew
from world_simulation import advance_world, world_report, log_event
from periscope import PeriscopeView, can_use_periscope
from mine_warfare import ensure_mine_inventory, deploy_minefield, advance_minefields
from world_map import (PORTS, NAVAL_BASES, LAND_POLYGONS, ensure_world_position, port_position, distance_and_bearing,
                       ensure_campaign_calendar, advance_campaign_calendar, naval_bases_for_campaign)

# Importy

# Zmienne
WIDTH = 1280  # Szerokość
HEIGHT = 720  # Wyskość
TITLE = "Orzeł - The Submarine Simulator"  # Tytuł okna
BASE_DIR = Path(__file__).resolve().parent


def asset(relative_path):
    """Ścieżka zasobu niezależna od katalogu, z którego uruchomiono grę."""
    return BASE_DIR / relative_path

# Zmienne



UI_COLORS = {
    "panel": (7, 27, 44, 225), "button": (18, 68, 91, 255),
    "hover": (28, 112, 137, 255), "text": (235, 246, 248, 255),
    "muted": (177, 204, 211, 255)
}

def make_button(text, width=250, height=52):
    clear = (0, 0, 0, 0)
    style = {
        "normal": arcade.gui.UIFlatButton.UIStyle(font_size=16, font_name=("Arial",), font_color=UI_COLORS["text"], bg=clear),
        "hover": arcade.gui.UIFlatButton.UIStyle(font_size=16, font_name=("Arial",), font_color=(255, 255, 255, 255), bg=clear),
        "press": arcade.gui.UIFlatButton.UIStyle(font_size=16, font_name=("Arial",), font_color=(255, 255, 255, 255), bg=clear),
        "disabled": arcade.gui.UIFlatButton.UIStyle(font_size=16, font_name=("Arial",), font_color=UI_COLORS["muted"], bg=clear),
    }
    return arcade.gui.UIFlatButton(text=text, width=width, height=height, style=style)

_box_cache = {}

def draw_rounded_box(x, y, width, height, color, radius=12):
    """Rysuje panel z pamięci podręcznej; triangulacja co klatkę była zbyt wolna."""
    key = (arcade.get_window(), x, y, width, height, color, radius)
    shape = _box_cache.get(key)
    if shape is None:
        radius = min(radius, width / 2, height / 2)
        points = [(x + width / 2, y + height / 2)]
        for cx, cy, start in (
            (x + width - radius, y + radius, -90),
            (x + width - radius, y + height - radius, 0),
            (x + radius, y + height - radius, 90),
            (x + radius, y + radius, 180),
        ):
            for step in range(5):
                angle = math.radians(start + step * 90 / 4)
                points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
        points.append(points[1])
        shape = shape_list.ShapeElementList()
        shape.append(shape_list.create_triangles_filled_with_colors(
            [corner for i in range(1, len(points) - 1) for corner in (points[0], points[i], points[i + 1])],
            [color] * (3 * (len(points) - 2))))
        _box_cache[key] = shape
    shape.draw()


class TextLayer:
    """Napisy HUD rysowane jednym poleceniem; zmieniane tylko przy nowej treści."""

    def __init__(self):
        self.batch = Batch()
        self.items = {}
        self.used = set()

    def add(self, text, x, y, color, size, anchor_x="left", bold=False, key=None):
        key = key or (x, y, size, anchor_x, bold)
        self.used.add(key)
        item = self.items.get(key)
        if item is None:
            self.items[key] = arcade.Text(text, x, y, color, size, anchor_x=anchor_x, bold=bold, batch=self.batch)
            return
        if item.text != text:
            item.text = text
        if item.color != color:
            item.color = color
        if (item.x, item.y) != (x, y):
            item.position = (x, y)

    def draw(self):
        for key, item in self.items.items():
            if key not in self.used and item.text:
                item.text = ""
        self.used.clear()
        self.batch.draw()


def draw_button_group(*buttons):
    for button in buttons:
        rect = button.rect
        color = UI_COLORS["hover"] if button.hovered else UI_COLORS["button"]
        draw_rounded_box(rect.left, rect.bottom, rect.width, rect.height, color)

DIFFICULTY_NAMES = {"Easy": "Łatwy", "Normal": "Normalny", "Hard": "Trudny"}

_fit_cache = {}

def fit_text(text, size, max_width, bold=False):
    """Zmniejsza czcionkę, a w ostateczności skraca napis, by zmieścił się w szerokości."""
    key = (text, size, max_width, bold)
    if key not in _fit_cache:
        if len(_fit_cache) > 500:
            _fit_cache.clear()
        smallest = max(9, int(size * 0.65))
        fitted, font = text, size
        probe = arcade.Text(fitted, 0, 0, font_size=font, bold=bold)
        while probe.content_width > max_width and font > smallest:
            font -= 1
            probe.font_size = font
        while probe.content_width > max_width and len(fitted) > 1:
            fitted = fitted[:-2].rstrip("… ") + "…"
            probe.text = fitted
        _fit_cache[key] = fitted, font
    return _fit_cache[key]

def draw_fitted(text, x, y, color, size, max_width, anchor_x="left", bold=False):
    text, size = fit_text(text, size, max_width, bold)
    arcade.draw_text(text, x, y, color, size, anchor_x=anchor_x, bold=bold)

def draw_message(text, y, color=(255, 205, 120, 255), x=WIDTH // 2, max_width=1160):
    """Wyśrodkowany komunikat na ciemnym tle, czytelny na każdym zdjęciu."""
    text, size = fit_text(text, 15, max_width)
    draw_rounded_box(x - max_width / 2 - 20, y - 13, max_width + 40, 38, UI_COLORS["panel"], 10)
    arcade.draw_text(text, x, y, color, size, anchor_x="center")

def draw_panel(x, y, width, height):
    draw_rounded_box(x, y, width, height, UI_COLORS["panel"], 16)


print(f"Arcade version: {arcade.__version__}")  # Sprawdzenie wersji Arcade (Silnika)


class MainMenu(arcade.View):  # główne menu
    def __init__(self):  # inicjalizacja
        super().__init__()
        self.manager = arcade.gui.UIManager()
        self.background = arcade.load_texture(asset("assets/backgrounds/background_1.jpg"))  # Załadowania tła
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=16,
            x=(WIDTH - 280) // 2,
            y=205
        )

        self.new_game_button = make_button(text="NOWA GRA", width=280, height=58)
        self.load_game_button = make_button(text="WCZYTAJ GRĘ", width=280, height=58)
        self.test_game_button = make_button(text="TEST GRY", width=280, height=58)
        self.exit_button = make_button(text="WYJŚCIE", width=280, height=58)
        self.message = ""

        @self.new_game_button.event("on_click")
        def on_new_game(event):  # Rozpoczęcie nowej gry
            game_data = GameData()
            self.window.show_view(GameCreation(game_data))

        @self.load_game_button.event("on_click")
        def on_load_game(event):
            try:
                game_data = load_game()
            except SaveError as error:
                self.message = str(error)
                return
            self.window.show_view(GameView(game_data))

        @self.test_game_button.event("on_click")
        def on_test_game(event):
            # Szybki, odrębny scenariusz do sprawdzenia sterowania i podstawowej rozgrywki.
            game_data = GameData()
            game_data.set_boat("orzel")
            game_data.starting_port = "Gdynia"
            game_data.captain = "Dowódca testowy"
            game_data.difficulty = "Easy"
            ensure_campaign_data(game_data)
            game_data.campaign_state["mission_selected"] = True
            from game_core import initialize_sonar_contacts
            initialize_sonar_contacts(game_data)
            self.window.show_view(GameView(game_data))

        @self.exit_button.event("on_click")
        def on_exit_game(event):
            self.window.close()

        self.button_layout.add(self.new_game_button)
        self.button_layout.add(self.load_game_button)
        self.button_layout.add(self.test_game_button)
        self.button_layout.add(self.exit_button)
        self.button_layout.do_layout()
        self.manager.add(self.button_layout)

    def on_show_view(self):  # Włączenie widoku menu
        arcade.set_background_color(arcade.color.NAVY_BLUE)
        self.manager.enable()
        self.manager.execute_layout()

    def on_hide_view(self):  # Wyłączenie widoku menu
        self.manager.disable()

    def on_draw(self):  # Rysowanie elementów menu
        self.clear()

        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )

        draw_button_group(
            self.new_game_button, self.load_game_button,
            self.test_game_button, self.exit_button
        )
        self.manager.draw()
        draw_panel(240, 630, 800, 66)
        arcade.draw_text(
            TITLE,
            WIDTH // 2,
            650,
            UI_COLORS["text"],
            30,
            anchor_x="center",
            bold=True
        )
        if self.message:
            draw_message(self.message, 150)


class GameCreation(arcade.View):  # Widok tworzenia i konfiguracji gry
    def __init__(self, game_data: GameData):
        super().__init__()
        self.game_data = game_data
        self.manager = arcade.gui.UIManager()

        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=14,
            x=105,
            y=105
        )

        self.select_boat = make_button(text="Wybierz okręt", width=250)  # Wybór łodzi
        self.select_starting_port = make_button(text="Wybierz port", width=250)  # Wybór portu
        self.select_difficulty = make_button(text="Zmień trudność", width=250)  # Wybór trudności
        self.Captain_selection = make_button(text="Wybierz kapitana", width=250)  # Wybór kapitana
        self.start_mission_button = make_button(text="ROZPOCZNIJ MISJĘ", width=250)
        self.back_button = make_button(text="Wróć", width=250)  # Powrót do menu
        self.message = ""
        self.background = arcade.load_texture(asset("assets/backgrounds/background_1.jpg"))  # Tło

        @self.select_boat.event("on_click")
        def on_select_boat(event):  # Przejście do wyboru okrętu
            self.window.show_view(BoatSelection(self.game_data))

        @self.Captain_selection.event("on_click")
        def on_captain_selection(event):
            self.window.show_view(CaptainSelection(self.game_data))

        @self.select_difficulty.event("on_click")
        def on_select_difficulty(event):
            levels = ["Easy", "Normal", "Hard"]
            current = levels.index(self.game_data.difficulty)
            self.game_data.difficulty = levels[(current + 1) % len(levels)]

        @self.start_mission_button.event("on_click")
        def on_start_mission(event):
            missing = []
            if not self.game_data.boat:
                missing.append("okręt")
            if not self.game_data.starting_port:
                missing.append("port startowy")
            if not self.game_data.captain:
                missing.append("kapitan")
            if missing:
                self.message = "Uzupełnij: " + ", ".join(missing) + "."
                return
            ensure_campaign_data(self.game_data)
            self.game_data.campaign_state["mission_selected"] = True
            self.window.show_view(GameView(self.game_data))

        @self.back_button.event("on_click")
        def on_back(event):  # Powrót do głównego menu
            self.window.show_view(MainMenu())

        @self.select_starting_port.event("on_click")
        def on_select_starting_port(event):
            self.window.show_view(Starting_port_selection(self.game_data))

        self.button_layout.add(self.select_boat)
        self.button_layout.add(self.select_starting_port)
        self.button_layout.add(self.select_difficulty)
        self.button_layout.add(self.Captain_selection)
        self.button_layout.add(self.start_mission_button)
        self.button_layout.add(self.back_button)
        self.button_layout.do_layout()
        self.manager.add(self.button_layout)

    def on_show_view(self):  # Włączenie menedżera UI
        arcade.set_background_color(arcade.color.NAVY_BLUE)
        self.manager.enable()
        self.manager.execute_layout()

    def on_hide_view(self):  # Wyłączenie menedżera UI
        self.manager.disable()

    def on_draw(self):  # Rysowanie konfiguracji
        self.clear()
        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )

        wybrany_okret = self.game_data.boat if self.game_data.boat else "Brak"
        port = self.game_data.starting_port or "Brak"
        captain = self.game_data.captain or "Brak"
        draw_panel(190, 602, 900, 98)
        draw_fitted(
            f"Konfiguracja misji | Okręt: {wybrany_okret}",
            WIDTH // 2, 660, UI_COLORS["text"], 25, 860, anchor_x="center", bold=True
        )
        draw_fitted(
            f"Trudność: {DIFFICULTY_NAMES[self.game_data.difficulty]}   Port: {port}   Kapitan: {captain}",
            WIDTH // 2, 622, UI_COLORS["muted"], 16, 860, anchor_x="center"
        )
        draw_button_group(self.select_boat, self.select_starting_port, self.select_difficulty, self.Captain_selection, self.start_mission_button, self.back_button)
        self.manager.draw()
        if self.message:
            draw_message(self.message, 50, (255, 150, 130, 255), max_width=700)


class BoatSelection(arcade.View):
    def __init__(self, game_data: GameData):
        super().__init__()
        self.fade_alpha = 255
        self.fade_speed = 300
        self.background_alpha = 0
        self.transition_alpha = 0
        self.preview_key = None
        self.current_boat = None

        self.game_data = game_data
        self.boat_preview_data = {}
        for boat_key in ("orzel", "sep", "wilk", "sokol", "dzik", "jastrzab", "rys"):
            preview_data = copy.copy(game_data)
            preview_data.set_boat(boat_key)
            self.boat_preview_data[boat_key] = preview_data

        self.manager = arcade.gui.UIManager()

        self.boat_to_hover = None

        # Tło domyślne
        self.default_background = arcade.load_texture(asset("assets/backgrounds/background_1.jpg"))

        self.background = self.default_background

        # Tła poszczególnych okrętów
        self.orzel_background = arcade.load_texture(asset("assets/backgrounds/pictures_of_boats/background_orzel.jpg"))
        self.sep_background = arcade.load_texture(asset("assets/backgrounds/pictures_of_boats/background_sep.jpg"))
        self.wilk_background = arcade.load_texture(asset("assets/backgrounds/pictures_of_boats/background_wilk.jpg"))
        self.sokol_background = arcade.load_texture(asset("assets/backgrounds/pictures_of_boats/background_sokol.jpg"))
        self.dzik_background = arcade.load_texture(asset("assets/backgrounds/pictures_of_boats/background_dzik.jpg"))
        self.jastrzab_background = arcade.load_texture(asset("assets/backgrounds/pictures_of_boats/background_jastrzab.jpg"))
        self.rys_background = arcade.load_texture(asset("assets/backgrounds/pictures_of_boats/background_rys.jpg"))

        # Układ przycisków
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=False,
            space_between=6,
            x=23,
            y=85
        )

        # Przyciski okrętów
        self.orzel = make_button(text="ORP Orzeł", width=149)
        self.sep = make_button(text="ORP Sęp", width=149)
        self.wilk = make_button(text="ORP Wilk", width=149)
        self.sokol = make_button(text="ORP Sokół", width=149)
        self.dzik = make_button(text="ORP Dzik", width=149)
        self.jastrzab = make_button(text="ORP Jastrząb", width=149)
        self.rys = make_button(text="ORP Ryś", width=149)
        self.back = make_button(text="Wróć", width=149)

        # Wybór ORP Orzeł
        @self.orzel.event("on_click")
        def on_orzel(event):
            self.game_data.set_boat("orzel")
            self.window.show_view(GameCreation(self.game_data))

        # Wybór ORP Sęp
        @self.sep.event("on_click")
        def on_sep(event):
            self.game_data.set_boat("sep")
            self.window.show_view(GameCreation(self.game_data))

        # Wybór ORP Wilk
        @self.wilk.event("on_click")
        def on_wilk(event):
            self.game_data.set_boat("wilk")
            self.window.show_view(GameCreation(self.game_data))

        # Wybór ORP Sokół
        @self.sokol.event("on_click")
        def on_sokol(event):
            self.game_data.set_boat("sokol")
            self.window.show_view(GameCreation(self.game_data))

        # Wybór ORP Dzik
        @self.dzik.event("on_click")
        def on_dzik(event):
            self.game_data.set_boat("dzik")
            self.window.show_view(GameCreation(self.game_data))

        # Wybór ORP Jastrząb
        @self.jastrzab.event("on_click")
        def on_jastrzab(event):
            self.game_data.set_boat("jastrzab")
            self.window.show_view(GameCreation(self.game_data))

        # Wybór ORP Ryś
        @self.rys.event("on_click")
        def on_rys(event):
            self.game_data.set_boat("rys")
            self.window.show_view(GameCreation(self.game_data))

        # Powrót do konfiguracji
        @self.back.event("on_click")
        def on_back(event):
            self.window.show_view(GameCreation(self.game_data))

        # Dodanie przycisków do układu
        self.button_layout.add(self.orzel)
        self.button_layout.add(self.sep)
        self.button_layout.add(self.wilk)
        self.button_layout.add(self.sokol)
        self.button_layout.add(self.dzik)
        self.button_layout.add(self.jastrzab)
        self.button_layout.add(self.rys)
        self.button_layout.add(self.back)

        self.button_layout.do_layout()
        self.manager.add(self.button_layout)

    def on_show_view(self):
        self.manager.enable()
        self.manager.execute_layout()

    def on_hide_view(self):
        self.manager.disable()

    def on_update(self, delta_time):
        if self.fade_alpha > 0:
            self.fade_alpha = max(0, self.fade_alpha - self.fade_speed * delta_time)

        hovered = None
        for key, button, texture in (
            ("orzel", self.orzel, self.orzel_background),
            ("sep", self.sep, self.sep_background),
            ("wilk", self.wilk, self.wilk_background),
            ("sokol", self.sokol, self.sokol_background),
            ("dzik", self.dzik, self.dzik_background),
            ("jastrzab", self.jastrzab, self.jastrzab_background),
            ("rys", self.rys, self.rys_background),
        ):
            if button.hovered:
                hovered = (key, texture)
                break

        new_key = hovered[0] if hovered else None
        if new_key != self.preview_key:
            self.preview_key = new_key
            self.background = hovered[1] if hovered else self.default_background
            self.transition_alpha = 115

        self.transition_alpha = max(0, self.transition_alpha - 420 * delta_time)


    def on_draw(self):
        self.clear()

        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )

        draw_panel(390, 632, 500, 62)
        arcade.draw_text(
            "Wybierz okręt podwodny",
            WIDTH // 2,
            650,
            UI_COLORS["text"],
            28,
            anchor_x="center"
        )

        boat_keys = {
            "orzel": "orzel",
            "sep": "sep",
            "wilk": "wilk",
            "sokol": "sokol",
            "dzik": "dzik",
            "jastrzab": "jastrzab",
            "rys": "rys",
        }

        if self.preview_key in boat_keys:
            # Podgląd korzysta z danych przygotowanych przy tworzeniu ekranu.
            preview_data = self.boat_preview_data[self.preview_key]

            draw_panel(28, 260, 438, 330)
            arcade.draw_text(preview_data.boat, 52, 545, UI_COLORS["text"], 23, bold=True)
            arcade.draw_text(f"Typ: {preview_data.type}", 52, 505, UI_COLORS["muted"], 17)
            draw_fitted(
                f"Wyporność: {preview_data.water_displacement[0]} t naw. / "
                f"{preview_data.water_displacement[1]} t pod wodą",
                52, 465, UI_COLORS["text"], 15, 390
            )
            arcade.draw_text(
                f"Załoga: {preview_data.crew_capacity}   |   Oficerowie: {preview_data.officer_capacity}",
                52, 430, UI_COLORS["text"], 15
            )
            arcade.draw_text(
                f"Prędkość: {preview_data.speed[0]} w. naw. / {preview_data.speed[-1]} w. pod wodą",
                52, 395, UI_COLORS["text"], 14
            )
            arcade.draw_text(
                f"Wyrzutnie: {preview_data.torpedo_launchers}  "
                f"({preview_data.front_torpedo_launchers} dziobowe / "
                f"{preview_data.back_torpedo_launchers} rufowe)",
                52, 360, UI_COLORS["text"], 13
            )
            arcade.draw_text(
                f"Pojemność magazynu: {preview_data.max_torpedo_in_magazine} torped",
                52, 325, UI_COLORS["text"], 14
            )
            profiles = {
                "orzel": "Profil: duży okręt oceaniczny",
                "sep": "Profil: duży okręt oceaniczny",
                "wilk": "Profil: jednostka średnia, wyrzutnie dziobowe i rufowe",
                "rys": "Profil: jednostka średnia, wyrzutnie dziobowe i rufowe",
                "sokol": "Profil: jednostka typu U, wyrzutnie dziobowe",
                "dzik": "Profil: jednostka typu U, wyrzutnie dziobowe",
                "jastrzab": "Profil: jednostka typu S-1, wyrzutnie dziobowe",
            }
            draw_fitted(profiles[self.preview_key], 52, 290, UI_COLORS["muted"], 12, 390)
        else:
            draw_panel(28, 420, 390, 145)
            arcade.draw_text(
                "Najedź na okręt, aby zobaczyć jego statystyki",
                52, 490, UI_COLORS["text"], 16, width=340, multiline=True
            )

        draw_button_group(self.orzel, self.sep, self.wilk, self.sokol, self.dzik, self.jastrzab, self.rys, self.back)
        self.manager.draw()
        if self.transition_alpha > 0:
            arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (0, 10, 18, int(self.transition_alpha)))
        if self.fade_alpha > 0:
            arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (0, 0, 0, int(self.fade_alpha)))

class Starting_port_selection(arcade.View):
    """Wybór portu startowego z listy głównych baz europejskich."""
    PORT_CHOICES = (
        "Gdynia", "Hel", "Gdańsk", "Świnoujście",
        "Kiel", "Wilhelmshaven", "Rotterdam", "Antwerpia",
        "Rosyth", "Scapa Flow", "Portsmouth", "Plymouth",
        "Brest", "Cherbourg", "Bergen", "Oslo",
        "Kopenhaga", "Sztokholm", "Helsinki", "Malta",
    )

    def __init__(self, game_data: GameData):
        super().__init__()
        self.game_data = game_data
        self.selected = game_data.starting_port or "Gdynia"
        self.message = "Wybierz bazę początkową."

    def on_show_view(self):
        arcade.set_background_color((5, 20, 32))

    def on_mouse_press(self, x, y, button, modifiers):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        for index, name in enumerate(self.PORT_CHOICES):
            column, row = index % 4, index // 4
            x0, y0 = 35 + column * 195, 520 - row * 82
            if x0 <= x <= x0 + 180 and y0 <= y <= y0 + 58:
                self.selected = name
                self.game_data.starting_port = name
                self.game_data.current_port = name
                self.game_data.world_latitude, self.game_data.world_longitude = port_position(name)
                self.game_data.position_x_nm = 0.0
                self.game_data.position_y_nm = 0.0
                self.window.show_view(GameCreation(self.game_data))
                return
        if 875 <= x <= 1225 and 130 <= y <= 190:
            self.window.show_view(GameCreation(self.game_data))

    def on_draw(self):
        self.clear()
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (5, 20, 32, 255))
        arcade.draw_text("WYBIERZ PORT STARTOWY", WIDTH // 2, 665,
                         UI_COLORS["text"], 25, anchor_x="center", bold=True)
        draw_panel(20, 125, 825, 500)
        draw_panel(865, 125, 395, 500)
        arcade.draw_text("GŁÓWNE PORTY I BAZY EUROPEJSKIE", 42, 590,
                         UI_COLORS["muted"], 12, bold=True)
        for index, name in enumerate(self.PORT_CHOICES):
            column, row = index % 4, index // 4
            x = 35 + column * 195
            y = 520 - row * 82
            active = name == self.selected
            color = (42, 105, 117, 255) if active else (14, 47, 62, 255)
            arcade.draw_lrbt_rectangle_filled(x, x + 180, y, y + 58, color)
            arcade.draw_lrbt_rectangle_outline(x, x + 180, y, y + 58,
                                               (110, 150, 155, 255), 1)
            latitude, longitude, country = PORTS[name]
            arcade.draw_text(name, x + 10, y + 34, UI_COLORS["text"], 12, bold=active)
            arcade.draw_text(country, x + 10, y + 13, UI_COLORS["muted"], 9)
        latitude, longitude, country = PORTS[self.selected]
        arcade.draw_text(self.selected, 895, 565, UI_COLORS["text"], 24, bold=True)
        arcade.draw_text(country.upper(), 895, 535, UI_COLORS["muted"], 12)
        arcade.draw_text(f"POZYCJA: {latitude:.3f}° N  {longitude:.3f}° E",
                         895, 500, UI_COLORS["text"], 11)
        arcade.draw_text("Po rozpoczęciu rejsu możesz odwiedzać pozostałe porty.",
                         895, 450, UI_COLORS["muted"], 12, width=320, multiline=True)
        arcade.draw_text("Kliknij port, aby go wybrać.", 895, 400,
                         (255, 220, 145, 255), 12)
        arcade.draw_lrbt_rectangle_filled(875, 1225, 130, 190, (20, 65, 80, 255))
        arcade.draw_text("WRÓĆ", 1050, 153, UI_COLORS["text"], 14, anchor_x="center")
        arcade.draw_text("Mapa świata dostępna podczas rejsu pod klawiszem M.",
                         WIDTH // 2, 70, UI_COLORS["muted"], 11, anchor_x="center")


class CaptainSelection(arcade.View):
    """Archiwalna kartoteka personalna dowódców okrętu."""

    def __init__(self, game_data: GameData):
        super().__init__()
        self.game_data = game_data
        self.manager = arcade.gui.UIManager()
        self.background = arcade.load_texture(asset("assets/backgrounds/background_1.jpg"))
        self.historical_commanders = HISTORICAL_COMMANDERS.get(self.game_data.boat, [])
        self.commander_index = -1
        self.message = ""
        self.name_input = arcade.gui.UIInputText(
            width=330, height=42, text=self.game_data.captain or "",
            font_size=18, text_color=arcade.color.BLACK
        )
        self.historical_button = make_button(text="NASTĘPNY OFICER", width=330, height=46)
        self.save_button = make_button(text="WYBIERZ DOWÓDCĘ", width=330, height=46)
        self.back_button = make_button(text="WRÓĆ", width=330, height=46)

        @self.historical_button.event("on_click")
        def on_historical(event):
            if not self.historical_commanders:
                self.message = "Brak potwierdzonej listy dla tego okrętu. Wpisz nazwisko ręcznie."
                return
            self.commander_index = (self.commander_index + 1) % len(self.historical_commanders)
            self.name_input.text = self.historical_commanders[self.commander_index]
            self.message = "Załadowano akta oficera. Zapisz wybór, aby przypisać go do kampanii."

        @self.save_button.event("on_click")
        def on_save(event):
            name = self.name_input.text.strip()
            if not name:
                self.message = "Wpisz nazwisko lub wybierz oficera z kartoteki."
                return
            if len(name) > MAX_CAPTAIN_LENGTH:
                self.message = f"Nazwisko może mieć najwyżej {MAX_CAPTAIN_LENGTH} znaków."
                return
            if self.game_data.boat and not commander_matches_boat(name, self.game_data.boat):
                self.message = "Ten historyczny dowódca nie służył na wybranym okręcie."
                return
            self.game_data.captain = name
            self.window.show_view(GameCreation(self.game_data))

        @self.back_button.event("on_click")
        def on_back(event):
            self.window.show_view(GameCreation(self.game_data))

        self.layout = arcade.gui.UIBoxLayout(
            vertical=True, space_between=12, x=790, y=205
        )
        self.layout.add(self.name_input)
        self.layout.add(self.historical_button)
        self.layout.add(self.save_button)
        self.layout.add(self.back_button)
        self.layout.do_layout()
        self.manager.add(self.layout)

    def on_show_view(self):
        self.manager.enable()
        self.manager.execute_layout()

    def on_hide_view(self):
        self.manager.disable()

    def on_draw(self):
        self.clear()
        arcade.draw_texture_rect(
            self.background, arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )

        # Teczka archiwalna.
        draw_panel(115, 115, 1050, 500)
        arcade.draw_text(
            "ARCHIWUM PERSONALNE  •  MARYNARKA WOJENNA",
            150, 575, UI_COLORS["text"], 21, bold=True
        )
        arcade.draw_text(
            f"AKTA DOWÓDCY  /  {self.game_data.boat or 'NIE WYBRANO JEDNOSTKI'}",
            150, 540, UI_COLORS["muted"], 13
        )
        arcade.draw_line(150, 520, 1130, 520, (177, 204, 211, 170), 1)

        # Ramka fotografii. Oryginalne fotografie będą ładowane z assets/portraits.
        photo_x, photo_y, photo_w, photo_h = 165, 190, 245, 300
        arcade.draw_lrbt_rectangle_filled(
            photo_x, photo_x + photo_w, photo_y, photo_y + photo_h,
            (24, 34, 39, 255)
        )
        arcade.draw_lrbt_rectangle_outline(
            photo_x, photo_x + photo_w, photo_y, photo_y + photo_h,
            (190, 173, 132, 255), 3
        )
        arcade.draw_text(
            "FOTOGRAFIA\nARCHIWALNA",
            photo_x + photo_w / 2, photo_y + 145,
            (210, 210, 195, 255), 17, anchor_x="center",
            align="center", multiline=True, width=photo_w - 20
        )
        arcade.draw_text(
            "MIEJSCE NA PORTRET",
            photo_x + photo_w / 2, photo_y + 25,
            (170, 180, 175, 255), 10, anchor_x="center"
        )

        selected_name = self.name_input.text.strip() or "NIE WYBRANO"
        arcade.draw_text("NAZWISKO I IMIĘ", 455, 475, UI_COLORS["muted"], 11)
        draw_fitted(
            selected_name.upper(), 455, 438, UI_COLORS["text"], 25, 310, bold=True
        )
        arcade.draw_text("STOPIEŃ / FUNKCJA", 455, 385, UI_COLORS["muted"], 11)
        draw_fitted(
            "OFICER MARYNARKI WOJENNEJ  •  DOWÓDCA",
            455, 357, UI_COLORS["text"], 15, 310
        )
        arcade.draw_text("PRZYDZIAŁ", 455, 310, UI_COLORS["muted"], 11)
        arcade.draw_text(
            self.game_data.boat or "Nie przypisano", 455, 283,
            UI_COLORS["text"], 16
        )
        arcade.draw_text("STATUS AKT", 455, 235, UI_COLORS["muted"], 11)
        draw_fitted(
            "DANE HISTORYCZNE — WERYFIKACJA W TOKU",
            455, 208, (222, 194, 126, 255), 12, 310
        )

        # Jasne tło pola, bo wpisywany tekst jest czarny.
        field = self.name_input.rect
        arcade.draw_lrbt_rectangle_filled(field.left, field.right, field.bottom, field.top, (235, 238, 235, 255))
        draw_button_group(
            self.historical_button, self.save_button, self.back_button
        )
        self.manager.draw()
        arcade.draw_text(
            "DANE BIOGRAFICZNE I FOTOGRAFIE BĘDĄ DODAWANE WYŁĄCZNIE ZE ŹRÓDEŁ ARCHIWALNYCH",
            WIDTH // 2, 130, UI_COLORS["muted"], 10, anchor_x="center"
        )
        if self.message:
            draw_message(self.message, 60, max_width=1010)


class GameView(arcade.View):
    """Główny ekran nawigacyjny i podstawowa symulacja ruchu okrętu."""

    def __init__(self, data: GameData):
        super().__init__()
        self.data = data
        if not getattr(data, "current_port", None):
            data.current_port = data.starting_port or "Gdynia"
        ensure_world_position(data)
        legacy_campaign = not bool(getattr(data, "campaign_state", {}))
        ensure_campaign_calendar(data)
        ensure_campaign_data(self.data)
        ensure_mine_inventory(self.data)
        if legacy_campaign:
            self.data.campaign_state["mission_selected"] = True
        self.background = arcade.load_texture(asset("assets/backgrounds/background_1.jpg"))
        self.pressed_keys = set()
        # Zachowaj nastawę prędkości z wczytanej kampanii.
        self.speed_level = data.speed_level
        self.depth_step = 5.0
        self.scene_time = 0.0
        self.renderer = None
        self.renderer_error = None
        self.interior_renderer = None
        self.interior_error = None
        self.interior_active = False
        self.interior_mode = "first"
        self.periscope_active = False
        self.periscope_view = PeriscopeView()
        self.engine_warning_timer = 0.0
        self.map_active = False
        self.mouse_captured = False
        self.map_message = 'Kliknij mapę, aby wyznaczyć punkt trasy.'
        self.time_scale = 1
        self.time_skip_remaining = 0.0
        self.time_skip_steps_per_frame = 60
        self.journal_open = False
        self.help_open = False
        self.help_tab = 0
        self.cheats_open = False
        self.combat_event_cursor = len(data.combat_events)
        self.labels = TextLayer()
        self.notice = "MISJA: zatop oba statki handlowe i wróć do portu. G — uruchom silniki."
        self.notice_timer = 12.0
        self._last_messages = (data.last_system_warning, data.last_torpedo_message)

    @property
    def max_speed(self):
        return current_max_speed(self.data)

    @property
    def speed_level(self):
        """Jedno źródło prawdy dla nastawy silników."""
        return self.data.speed_level

    @speed_level.setter
    def speed_level(self, value):
        self.data.speed_level = max(0, min(4, int(value)))

    def _set_mouse_capture(self, captured):
        """Przechwytuje kursor podczas rozgrywki i zwalnia go na mapie/menu."""
        captured = bool(captured)
        try:
            self.window.set_exclusive_mouse(captured)
            self.window.set_mouse_visible(not captured)
            self.mouse_captured = captured
        except Exception as error:
            self.mouse_captured = False
            print(f"Nie udało się zmienić trybu myszy: {error}")

    def on_show_view(self):
        arcade.set_background_color((5, 22, 35))
        if self.renderer is None and self.renderer_error is None:
            try:
                self.renderer = Submarine3DRenderer(
                    self.window, self.data.type or "Orzeł", self.data.current_port or self.data.starting_port or "Gdynia")
            except Exception as error:
                self.renderer_error = str(error)
                print(f"Nie udało się uruchomić renderera 3D: {error}")
        if self.interior_renderer is None:
            try:
                self.interior_renderer = SubmarineInteriorRenderer(self.window, self.data)
            except Exception as error:
                self.interior_error = str(error)
                print(f"Nie udało się uruchomić renderera wnętrza: {error}")
        self._set_mouse_capture(not self.map_active)

    def on_hide_view(self):
        self.pressed_keys.clear()
        self._set_mouse_capture(False)

    def on_deactivate(self):
        # Po utracie fokusu okno nie dostanie zdarzeń puszczenia klawiszy.
        self.pressed_keys.clear()

    def on_mouse_motion(self, x, y, dx, dy):
        if self.map_active:
            return
        if self.periscope_active:
            self.periscope_view.rotate(dx, dy)
        elif self.interior_active and self.interior_renderer:
            self.interior_renderer.on_mouse_motion(x, y, dx, dy)
        elif self.renderer:
            self.renderer.on_mouse_motion(x, y, dx, dy)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.map_active:
            return
        if self.periscope_active:
            self.periscope_view.rotate(dx, dy)
        elif self.interior_active and self.interior_renderer:
            self.interior_renderer.on_mouse_drag(x, y, dx, dy, buttons, modifiers)
        elif self.renderer:
            self.renderer.on_mouse_drag(x, y, dx, dy, buttons, modifiers)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.map_active:
            return
        if self.periscope_active:
            self.periscope_view.zoom(scroll_y)
        elif self.interior_active and self.interior_renderer:
            self.interior_renderer.on_mouse_scroll(x, y, scroll_x, scroll_y)
        elif self.renderer:
            self.renderer.on_mouse_scroll(x, y, scroll_x, scroll_y)

    def on_key_press(self, symbol, modifiers):
        if self.cheats_open:
            if symbol in (arcade.key.F2, arcade.key.ESCAPE):
                self.cheats_open = False
                return
            if symbol == arcade.key.KEY_1:
                self.data.money += 10000
                self._notify("CHEAT: dodano 10 000 kredytów.")
            elif symbol == arcade.key.KEY_2:
                self.data.fuel_percent = self.data.battery_percent = self.data.oxygen_percent = 100.0
                self.data.torpedos_in_magazine = self.data.max_torpedo_in_magazine
                self.data.gun_ammo = max(self.data.gun_ammo, 30)
                self._notify("CHEAT: uzupełniono paliwo, baterie, tlen i uzbrojenie.")
            elif symbol == arcade.key.KEY_3:
                self.data.hull_integrity, self.data.flooding_percent = 100.0, 0.0
                self._notify("CHEAT: kadłub naprawiony, zalanie usunięte.")
            elif symbol == arcade.key.KEY_4:
                self.data.crew_morale = 100.0
                for sailor in self.data.crew.values():
                    if isinstance(sailor, dict):
                        sailor["health"], sailor["morale"], sailor["fatigue"] = 100.0, 100.0, 0.0
                self._notify("CHEAT: załoga wypoczęta.")
            elif symbol == arcade.key.KEY_5:
                self.data.torpedos_in_magazine = self.data.max_torpedo_in_magazine
                self.data.gun_ammo = max(self.data.gun_ammo, 30)
                self._notify("CHEAT: uzupełniono amunicję.")
            elif symbol == arcade.key.KEY_6:
                lat, lon, *_ = NAVAL_BASES["Scapa Flow"]
                self.data.world_latitude, self.data.world_longitude = lat, lon
                self.data.current_port = "Scapa Flow"
                self.data.position_x_nm = self.data.position_y_nm = 0.0
                self.data.depth = self.data.ballast_level = 0.0
                self.data.speed_level = 0
                self.data.autopilot = False
                self.data.interior_systems["engines"] = "ZATRZYMANE"
                self.data.campaign_state["navigation_route"] = []
                self.data.campaign_state["navigation_route_index"] = 0
                self._notify("CHEAT: przeniesiono okręt do Scapa Flow.")
            elif symbol == arcade.key.KEY_7:
                self.data.depth = self.data.ballast_level = 0.0
                self.data.speed_level = 0
                self.data.autopilot = False
                self._notify("CHEAT: awaryjne wynurzenie i zatrzymanie okrętu.")
            elif symbol == arcade.key.KEY_8:
                success, message = teleport_near_nearest_enemy(self.data, 75.0)
                self._notify("CHEAT: " + message)
            return
        if symbol == arcade.key.F2:
            self.cheats_open = True
            self.map_active = False
            self.help_open = False
            self.pressed_keys.clear()
            self._set_mouse_capture(False)
            return
        if self.help_open:
            if symbol in (arcade.key.F1, arcade.key.ESCAPE):
                self.help_open = False
            elif symbol in (arcade.key.KEY_1, arcade.key.KEY_2, arcade.key.KEY_3):
                self.help_tab = symbol - arcade.key.KEY_1
            return
        if symbol == arcade.key.F1:
            self.help_open = True
            return
        if self.interior_active and symbol == arcade.key.P:
            if self.periscope_active:
                self.periscope_active = False
                self._notify("Powrót do wnętrza okrętu.")
            elif not can_use_periscope(self.data):
                if self.data.interior_systems.get("periscope") != "PODNIESIONY":
                    self._notify("Podejdź do peryskopu i podnieś go klawiszem F.")
                else:
                    self._notify("Peryskop wymaga zanurzenia nie większego niż 12 metrów.")
            elif self.renderer is None:
                self._notify("Widok optyczny niedostępny: renderer 3D nie działa.")
            else:
                self.periscope_view.reset()
                self.periscope_active = True
                self.pressed_keys.clear()
                self._notify("PERYSKOP: mysz — obrót, kółko — powiększenie, P — powrót.")
            return
        movement_keys = (
            arcade.key.UP, arcade.key.DOWN, arcade.key.LEFT, arcade.key.RIGHT,
            arcade.key.W, arcade.key.A, arcade.key.S, arcade.key.D
        )
        if symbol in movement_keys:
            if not self.map_active:
                helm = self.interior_active and self.interior_renderer and self.interior_renderer.helm_control
                if helm and symbol in (arcade.key.W, arcade.key.UP):
                    if self.data.interior_systems["engines"] == "PRACUJĄ":
                        self.speed_level = min(4, self.speed_level + 1)
                    else:
                        self._notify("Najpierw uruchom silniki przy stanowisku maszynowym (F).")
                elif helm and symbol in (arcade.key.S, arcade.key.DOWN):
                    self.speed_level = max(0, self.speed_level - 1)
                else:
                    self.pressed_keys.add(symbol)
                    if (symbol in (arcade.key.W, arcade.key.UP) and not self.interior_active
                            and self.speed_level == 0
                            and self.data.interior_systems["engines"] == "PRACUJĄ"):
                        self.speed_level = 1
            return

        if symbol == arcade.key.F5:
            try:
                path = save_game(self.data)
                self._notify(f"Zapisano kampanię: {path}")
            except (SaveError, OSError) as error:
                self._notify(f"Nie udało się zapisać: {error}")
            return

        if symbol == arcade.key.ESCAPE:
            if self.periscope_active:
                self.periscope_active = False
                self.pressed_keys.clear()
                self._notify("Powrót do wnętrza okrętu.")
            elif self.map_active:
                self.map_active = False
                self._set_mouse_capture(True)
            elif self.interior_active:
                self.interior_active = False
                if self.interior_renderer:
                    self.interior_renderer.helm_control = False
                self.pressed_keys.clear()
            else:
                self._set_mouse_capture(False)
                self.window.show_view(PauseView(self))
        elif symbol == arcade.key.X:
            self.time_scale = {1: 5, 5: 20, 20: 60}.get(self.time_scale, 1)
            self._notify(f"Tempo symulacji: x{self.time_scale}. X zmienia prędkość.")
        elif not self.interior_active and symbol == arcade.key.F6:
            self._queue_time_skip(1)
        elif not self.interior_active and symbol == arcade.key.F7:
            self._queue_time_skip(6)
        elif not self.interior_active and symbol == arcade.key.L:
            self.journal_open = not self.journal_open
        elif not self.interior_active and symbol == arcade.key.B:
            docked = (port_distance(self.data) <= PORT_RADIUS_NM
                      and self.data.depth <= 1.0 and self.data.speed_level == 0)
            if docked and self.data.interior_systems["engines"] == "ZATRZYMANE":
                self.window.show_view(PortManagementView(self.data, self))
            elif docked:
                self._notify("ZATRZYMAJ SILNIKI (G), ABY OTWORZYĆ BAZĘ.")
            else:
                service_in_port(self.data)
                self._notify(self.data.last_system_warning)
        elif not self.interior_active and symbol == arcade.key.M:
            self.map_active = not self.map_active
            self.pressed_keys.clear()
            self._set_mouse_capture(not self.map_active)
        elif not self.interior_active and symbol == arcade.key.P:
            route = self.data.campaign_state.setdefault("navigation_route", [])
            if not route and self.data.world_waypoint_port in PORTS:
                lat, lon, _ = PORTS[self.data.world_waypoint_port]
                route.append({"latitude": lat, "longitude": lon, "name": self.data.world_waypoint_port})
            if not route:
                self.map_message = "Dodaj punkty na mapie świata (M), aby wyznaczyć trasę."
            elif self.data.interior_systems["engines"] != "PRACUJĄ":
                self.map_message = "Autopilot wymaga uruchomionych silników (G)."
            else:
                self.data.autopilot = not self.data.autopilot
                self.data.campaign_state["navigation_route_index"] = 0
                if self.data.autopilot and self.data.speed_level == 0:
                    self.data.speed_level = 2
                self.map_message = "AUTOPILOT TRASY WŁĄCZONY" if self.data.autopilot else "AUTOPILOT WYŁĄCZONY"
        elif not self.interior_active and symbol == arcade.key.BACKSPACE and self.data.campaign_state.get("navigation_route"):
            route = self.data.campaign_state["navigation_route"]
            route.pop()
            self.data.campaign_state["navigation_route_index"] = 0
            self.data.world_waypoint_port = None
            self.data.autopilot = False
            self.map_message = f"Usunięto punkt trasy. Pozostało: {len(route)}."
        elif not self.interior_active and symbol == arcade.key.DELETE:
            self.data.campaign_state["navigation_route"] = []
            self.data.campaign_state["navigation_route_index"] = 0
            self.data.world_waypoint_port = None
            self.data.autopilot = False
            self.map_message = "Wyczyszczono trasę nawigacyjną."
        elif symbol == arcade.key.I:
            if self.interior_renderer:
                self.interior_active = not self.interior_active
                if not self.interior_active:
                    self.interior_renderer.helm_control = False
                self.pressed_keys.clear()
                if self.map_active:
                    self.map_active = False
                    self._set_mouse_capture(True)
            else:
                self.interior_error = self.interior_error or "Renderer wnętrza nie został uruchomiony."
        elif symbol == arcade.key.K and self.interior_renderer:
            self.periscope_active = False
            self.interior_active = True
            self.interior_mode = "first"
            self.interior_renderer.set_mode("first")
            self.interior_renderer.helm_control = False
            self.interior_renderer.position = [-1.2, 0.12, -0.75]
            self.pressed_keys.clear()
            self.map_active = False
            self._set_mouse_capture(True)
            self.interior_renderer.message = "WEJŚCIE DO KIOSKU — centrala nawigacyjna."
            self.interior_renderer.message_timer = 5.0
        elif symbol == arcade.key.TAB and self.interior_active and self.interior_renderer:
            self.interior_renderer.inventory_open = not self.interior_renderer.inventory_open
            self.pressed_keys.clear()
        elif symbol == arcade.key.O and self.interior_active and self.interior_renderer:
            # O kieruje do fizycznego włazu; wyjście następuje dopiero po interakcji.
            self.interior_renderer.click_station(7)
            self.pressed_keys.clear()

        elif symbol == arcade.key.R:
            if self.interior_active and self.interior_renderer:
                self.interior_renderer.reset_camera()
            elif self.renderer:
                self.renderer.reset_camera()
        elif not self.interior_active and symbol == arcade.key.G:
            set_engine_state(self.data, self.data.interior_systems["engines"] != "PRACUJĄ")
            self.speed_level = self.data.speed_level
        elif not self.interior_active and symbol == arcade.key.V:
            set_propulsion_mode(self.data, not self.data.electric_motor)
        elif not self.interior_active and symbol == arcade.key.H:
            mode = "OFF" if self.data.sonar_mode == "PASSIVE" else "PASSIVE"
            set_sonar_mode(self.data, mode)
            self.map_message = "SONAR PASYWNY WŁĄCZONY" if mode == "PASSIVE" else "SONAR WYŁĄCZONY"
        elif not self.interior_active and symbol == arcade.key.J:
            if trigger_active_sonar(self.data):
                self.map_message = "IMPULS AKTYWNEGO SONARU — OKRĘT MOŻE ZOSTAĆ WYKRYTY"
            else:
                self.map_message = self.data.last_system_warning
        elif not self.interior_active and symbol == arcade.key.T:
            select_sonar_target(self.data)
            self.map_message = self.data.last_torpedo_message
        elif not self.interior_active and symbol == arcade.key.SPACE:
            fire_torpedo(self.data)
            self.map_message = self.data.last_torpedo_message
        elif not self.interior_active and symbol == arcade.key.C:
            fire_deck_gun(self.data)
            self.map_message = self.data.last_torpedo_message

        elif symbol == arcade.key.F and self.interior_active and self.interior_renderer:
            previous_engine_state = self.data.interior_systems["engines"]
            self.interior_renderer.interact()
            self.speed_level = self.data.speed_level
            if self.data.interior_systems["engines"] == "ZATRZYMANE":
                self.speed_level = 0
            elif previous_engine_state != "PRACUJĄ":
                self.speed_level = 1
            self.data.speed_level = self.speed_level
            if self.interior_renderer.exit_requested:
                self.interior_renderer.exit_requested = False
                self.interior_active = False
                self.interior_renderer.helm_control = False
                self.pressed_keys.clear()
                self._set_mouse_capture(True)
                self._notify("Wyszedłeś drabinką przez właz kiosku. Okręt jest na powierzchni i stoi.")
        elif (self.interior_active and self.interior_mode == "cutaway"
              and self.interior_renderer and symbol in (
                  arcade.key.KEY_1, arcade.key.KEY_2, arcade.key.KEY_3,
                  arcade.key.KEY_4, arcade.key.KEY_5
              )):
            self.interior_renderer.select_station(symbol - arcade.key.KEY_1)
        elif not self.interior_active and symbol == arcade.key.KEY_0:
            self.speed_level = 0
        elif (not self.interior_active and symbol in (
              arcade.key.KEY_1, arcade.key.KEY_2, arcade.key.KEY_3, arcade.key.KEY_4
        )):
            if self.data.interior_systems["engines"] != "PRACUJĄ":
                self.speed_level = 0
                self.engine_warning_timer = 3.0
            else:
                self.speed_level = symbol - arcade.key.KEY_0
        elif symbol == arcade.key.Q and (not self.interior_active or
                (self.interior_renderer and self.interior_renderer.helm_control)):
            self.data.ballast_level = max(0.0, self.data.ballast_level - 5.0)
        elif symbol == arcade.key.E and (not self.interior_active or
                (self.interior_renderer and self.interior_renderer.helm_control)):
            self.data.ballast_level = min(100.0, self.data.ballast_level + 5.0)

    def on_key_release(self, symbol, modifiers):
        self.pressed_keys.discard(symbol)

    def on_mouse_press(self, x, y, button, modifiers):
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        if self.help_open:
            if 492 <= y <= 535:
                if 250 <= x <= 480:
                    self.help_tab = 0
                elif 515 <= x <= 745:
                    self.help_tab = 1
                elif 780 <= x <= 1010:
                    self.help_tab = 2
            return
        if self.interior_active and self.interior_renderer and self.interior_mode == "first" and not self.periscope_active:
            if self.interior_renderer.helm_control and 155 <= y <= 245:
                if 790 <= x <= 900 and 205 <= y <= 245:
                    self.data.heading_degrees = (self.data.heading_degrees - 5.0) % 360.0
                elif 905 <= x <= 1015 and 205 <= y <= 245:
                    self.data.heading_degrees = (self.data.heading_degrees + 5.0) % 360.0
                elif 1020 <= x <= 1110 and 205 <= y <= 245:
                    self.speed_level = max(0, self.speed_level - 1)
                    self.data.speed_level = self.speed_level
                elif 1115 <= x <= 1225 and 205 <= y <= 245:
                    self.speed_level = min(4, self.speed_level + 1)
                    self.data.speed_level = self.speed_level
                elif 790 <= x <= 900 and 155 <= y <= 195:
                    self.data.ballast_level = max(0.0, self.data.ballast_level - 5.0)
                elif 905 <= x <= 1015 and 155 <= y <= 195:
                    self.data.ballast_level = min(100.0, self.data.ballast_level + 5.0)
                elif 1020 <= x <= 1225 and 155 <= y <= 195:
                    self.interior_renderer.helm_control = False
                return
            if 18 <= y <= 78:
                station_index = int((x - 20) // 155)
                if 0 <= station_index < len(self.interior_renderer.stations) and x < 20 + len(self.interior_renderer.stations) * 155:
                    self.interior_renderer.click_station(station_index)
                return
            # Kliknięcie w przestrzeń korytarza wybiera najbliższe stanowisko
            # po stronie, w którą wskazuje kursor; ruch wykonuje się automatycznie.
            if y > 125:
                self.interior_renderer.walk_toward_screen_point(x, y, WIDTH, HEIGHT)
                return
        if not self.map_active:
            return
        left, right, bottom, top = 55, 1225, 105, 615
        if not (left <= x <= right and bottom <= y <= top):
            return
        latitude = (y - bottom) / (top - bottom) * 145.0 - 60.0
        longitude = (x - left) / (right - left) * 360.0 - 180.0
        nearest_base = min(NAVAL_BASES, key=lambda name: distance_and_bearing(
            latitude, longitude, NAVAL_BASES[name][0], NAVAL_BASES[name][1])[0])
        base_lat, base_lon, *_ = NAVAL_BASES[nearest_base]
        base_distance, _ = distance_and_bearing(latitude, longitude, base_lat, base_lon)
        nearest = min(PORTS, key=lambda name: distance_and_bearing(
            latitude, longitude, PORTS[name][0], PORTS[name][1])[0])
        port_lat, port_lon, _ = PORTS[nearest]
        port_distance_nm, _ = distance_and_bearing(latitude, longitude, port_lat, port_lon)
        route = self.data.campaign_state.setdefault("navigation_route", [])
        if len(route) >= 16:
            self.map_message = "Limit trasy: 16 punktów. Usuń ostatni punkt klawiszem BACKSPACE."
            return
        if base_distance <= 35.0:
            point = {"latitude": base_lat, "longitude": base_lon, "name": nearest_base}
            self.data.world_waypoint_port = nearest_base if nearest_base in PORTS else None
            label = f"BAZA: {nearest_base}"
        elif port_distance_nm <= 35.0:
            point = {"latitude": port_lat, "longitude": port_lon, "name": nearest}
            self.data.world_waypoint_port = nearest
            label = nearest
        else:
            point = {"latitude": latitude, "longitude": longitude, "name": "Punkt nawigacyjny"}
            self.data.world_waypoint_port = None
            label = f"{latitude:.1f}°N, {longitude:.1f}°E"
        route.append(point)
        self.data.autopilot = False
        self.map_message = f"Dodano punkt {len(route)}: {label}. P — rozpocznij trasę; BACKSPACE — cofnij punkt."

    def _notify(self, text):
        self.notice, self.notice_timer = text, 6.0

    def on_update(self, delta_time):
        delta_time = min(delta_time, 0.25)
        self.scene_time += delta_time
        self.engine_warning_timer = max(0.0, self.engine_warning_timer - delta_time)
        self.notice_timer = max(0.0, self.notice_timer - delta_time)
        if self.interior_active and self.interior_renderer:
            self.interior_renderer.update(delta_time, self.pressed_keys)

        # Normalna symulacja używa krótkich kroków, by torpedy nie przeskakiwały celów.
        remaining = delta_time * self.time_scale
        while remaining > 1e-9:
            step = min(0.25, remaining)
            remaining -= step
            if self._advance_simulation_step(step):
                remaining = 0.0
        # Przewijanie czasu jest dostępne tylko przy zatrzymanym, bezpiecznym okręcie.
        # Większe kroki są dopuszczalne, bo nie ma wtedy aktywnego ruchu ani torped.
        skip_budget = min(self.time_skip_remaining, self.time_skip_steps_per_frame * 5.0)
        while skip_budget > 1e-9:
            step = min(5.0, skip_budget)
            skip_budget -= step
            self.time_skip_remaining = max(0.0, self.time_skip_remaining - step)
            if self._advance_simulation_step(step):
                self.time_skip_remaining = 0.0
                break
        if self.time_skip_remaining <= 0.0:
            self.time_skip_remaining = 0.0
        messages = (self.data.last_system_warning, self.data.last_torpedo_message)
        for new, old in zip(messages, self._last_messages):
            if new and new != old:
                self._notify(new)
        self._last_messages = messages
        if self.renderer:
            self.renderer.update(delta_time)
        status = mission_status(self.data)
        if status != "ACTIVE":
            self.window.show_view(MissionEndView(self.data, status == "WON"))

    def _queue_time_skip(self, hours):
        if self.speed_level != 0 or self.data.active_torpedoes or is_hunted(self.data):
            self._notify("Przewijanie czasu wymaga zatrzymanego okrętu i braku bezpośredniego zagrożenia.")
            return
        if self.data.interior_systems.get("engines") != "ZATRZYMANE":
            self._notify("Zatrzymaj silniki przed przewijaniem czasu.")
            return
        self.time_skip_remaining += float(hours) * 3600.0
        self._notify(f"Przewijanie czasu: {hours} h. F7/F6 nie przerywają symulacji zdarzeń.")

    def _advance_simulation_step(self, step):
        hunted = is_hunted(self.data)
        self._simulate(step)
        danger = bool(self.data.combat_events) or (not hunted and is_hunted(self.data))
        if danger:
            if not hunted and is_hunted(self.data):
                self._notify("WYKRYTO NAS! Zanurz się głębiej (E) i zwolnij (1).")
            self.time_scale = 1
            for event in self.data.combat_events:
                if self.renderer:
                    self.renderer.add_effect(event["kind"], event["x_nm"], event["y_nm"])
            self.data.combat_events.clear()
            self.combat_event_cursor = 0
            return True
        for event in self.data.combat_events:
            if self.renderer:
                self.renderer.add_effect(event["kind"], event["x_nm"], event["y_nm"])
        self.data.combat_events.clear()
        self.combat_event_cursor = 0
        return False

    def _simulate(self, delta_time):
        self.data.game_minutes += delta_time / 60.0
        calendar_event = advance_campaign_calendar(self.data, delta_time)
        if calendar_event:
            log_event(self.data, calendar_event, "WYWIAD")
            self.map_message = calendar_event
            self._notify(calendar_event)
        advance_world(self.data, delta_time)
        self.data.gun_cooldown = max(0.0, self.data.gun_cooldown - delta_time)
        advance_crew(self.data, delta_time)
        advance_systems(self.data, delta_time)
        advance_sonar(self.data, delta_time)
        advance_enemies(self.data, delta_time)
        advance_torpedoes(self.data, delta_time)
        advance_minefields(self.data, delta_time)
        new_combat_events = self.data.combat_events[self.combat_event_cursor:]
        for event in new_combat_events:
            kind = event.get("kind")
            if kind == "TORPEDO_HIT":
                log_event(self.data, "Torpeda trafiła cel nawodny.", "WALKA")
            elif kind == "SHELL":
                log_event(self.data, "Okręt został ostrzelany przez eskortę.", "USZKODZENIA")
            elif kind == "DEPTH_CHARGE":
                log_event(self.data, "Eksplozja bomby głębinowej w pobliżu okrętu.", "ZAGROŻENIE")
            elif kind == "GUN_HIT":
                log_event(self.data, "Działo pokładowe trafiło cel nawodny.", "WALKA")
            elif kind == "MINE_HIT":
                log_event(self.data, "Mina morska uszkodziła jednostkę przeciwnika.", "MINOWANIE")
        self.combat_event_cursor = len(self.data.combat_events)
        self._navigate(delta_time)
        if port_distance(self.data) > PORT_RADIUS_NM:
            self.data.campaign_state["has_left_port"] = True

    def _navigate(self, delta_time):
        turn_input = 0
        throttle_input = 0
        route = self.data.campaign_state.get("navigation_route", [])
        route_index = int(self.data.campaign_state.get("navigation_route_index", 0))
        if self.data.autopilot and route and route_index < len(route):
            waypoint = route[route_index]
            target_lat = float(waypoint["latitude"])
            target_lon = float(waypoint["longitude"])
            distance, bearing = distance_and_bearing(
                self.data.world_latitude, self.data.world_longitude, target_lat, target_lon
            )
            if distance <= 0.18:
                self.data.world_latitude, self.data.world_longitude = target_lat, target_lon
                self.data.campaign_state["navigation_route_index"] = route_index + 1
                name = waypoint.get("name", "Punkt nawigacyjny")
                self.map_message = f"OSIĄGNIĘTO PUNKT {route_index + 1}: {name}."
                self._notify(self.map_message)
                if route_index + 1 >= len(route):
                    self.data.autopilot = False
                    self.data.speed_level = 0
                    self.data.interior_systems["engines"] = "ZATRZYMANE"
                    if name in PORTS:
                        self.data.current_port = name
                        self.data.position_x_nm = 0.0
                        self.data.position_y_nm = 0.0
                        self.map_message = f"ZACUMOWANO W PORCIE: {name}."
                    self.data.world_waypoint_port = None
                    self.data.campaign_state["navigation_route"] = []
                    self.data.campaign_state["navigation_route_index"] = 0
                    self._notify(self.map_message)
                    return
                return
            desired_heading = (bearing - 90.0) % 360.0
            error = (desired_heading - self.data.heading_degrees + 180.0) % 360.0 - 180.0
            turn_input = 1 if error > 2.0 else -1 if error < -2.0 else 0
            throttle_input = 1
            if self.data.speed_level == 0:
                self.data.speed_level = 2
        elif self.data.autopilot and self.data.world_waypoint_port in PORTS:
            target_lat, target_lon, _ = PORTS[self.data.world_waypoint_port]
            distance, bearing = distance_and_bearing(
                self.data.world_latitude, self.data.world_longitude, target_lat, target_lon
            )
            desired_heading = (bearing - 90.0) % 360.0
            error = (desired_heading - self.data.heading_degrees + 180.0) % 360.0 - 180.0
            turn_input = 1 if error > 2.0 else -1 if error < -2.0 else 0
            throttle_input = 1
            if self.data.speed_level == 0:
                self.data.speed_level = 2
        elif self.data.autopilot and self.data.waypoint_x_nm is not None:
            distance = math.hypot(self.data.waypoint_x_nm - self.data.position_x_nm,
                                  self.data.waypoint_y_nm - self.data.position_y_nm)
            if distance < 0.25:
                self.data.autopilot = False
                self.data.waypoint_x_nm = None
                self.data.waypoint_y_nm = None
                self.speed_level = 0
                self.map_message = "PUNKT TRASY OSIĄGNIĘTY."
            else:
                goal_x, goal_y = autopilot_goal(self.data)
                dx = goal_x - self.data.position_x_nm
                dy = goal_y - self.data.position_y_nm
                desired_heading = math.degrees(math.atan2(-dy, dx)) % 360.0
                error = (desired_heading - self.data.heading_degrees + 180.0) % 360.0 - 180.0
                turn_input = 1 if error > 2.0 else -1 if error < -2.0 else 0
                throttle_input = 1

        helm_control = (
            self.interior_active and self.interior_renderer
            and self.interior_renderer.helm_control
        )
        if not self.data.autopilot and (not self.interior_active or helm_control):
            if arcade.key.A in self.pressed_keys or arcade.key.LEFT in self.pressed_keys:
                turn_input -= 1
            if arcade.key.D in self.pressed_keys or arcade.key.RIGHT in self.pressed_keys:
                turn_input += 1
            if arcade.key.W in self.pressed_keys or arcade.key.UP in self.pressed_keys:
                throttle_input += 1
            if arcade.key.S in self.pressed_keys or arcade.key.DOWN in self.pressed_keys:
                throttle_input -= 1

        turn_input = (turn_input > 0) - (turn_input < 0)
        throttle_input = (throttle_input > 0) - (throttle_input < 0)
        if (not throttle_input and self.speed_level > 0
                and self.data.interior_systems["engines"] == "PRACUJĄ"):
            throttle_input = 1
        if (turn_input or throttle_input) and self.data.interior_systems["engines"] != "PRACUJĄ":
            if self.data.autopilot:
                self.data.autopilot = False
                self.map_message = "AUTOPILOT WYŁĄCZONY: silniki zatrzymane."
            self.engine_warning_timer = max(self.engine_warning_timer, 1.0)
            return
        self.data.speed_level = self.speed_level
        advance_navigation(self.data, delta_time, throttle_input, turn_input)
        self.speed_level = self.data.speed_level

    def draw_tactical_map(self):
        left, right, bottom, top = 55, 1225, 105, 615
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (5, 17, 26, 255))
        campaign_date = ensure_campaign_calendar(self.data).strftime("%d.%m.%Y")
        arcade.draw_text(f"MAPA STRATEGICZNA  /  {campaign_date}  /  AKTUALIZACJA MIESIĘCZNA", WIDTH // 2, 675,
                         UI_COLORS["text"], 23, anchor_x="center", bold=True)
        arcade.draw_text("LPM: dodaj punkt  |  P: autopilot  |  BACKSPACE: cofnij  |  DELETE: wyczyść trasę",
                         WIDTH // 2, 650, UI_COLORS["muted"], 10, anchor_x="center")
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (12, 47, 64, 255))
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, (160, 190, 177, 255), 2)

        def project(latitude, longitude):
            x = left + (longitude + 180.0) / 360.0 * (right - left)
            y = bottom + (latitude + 60.0) / 145.0 * (top - bottom)
            return x, y

        for longitude in range(-180, 181, 30):
            x, _ = project(0, longitude)
            arcade.draw_line(x, bottom, x, top, (65, 98, 108, 120), 1)
            arcade.draw_text(str(longitude), x, 84, UI_COLORS["muted"], 8, anchor_x="center")
        for latitude in range(-60, 86, 30):
            _, y = project(latitude, 0)
            arcade.draw_line(left, y, right, y, (65, 98, 108, 120), 1)
            arcade.draw_text(str(latitude), 35, y - 4, UI_COLORS["muted"], 8, anchor_x="center")

        for polygon in LAND_POLYGONS:
            points = [project(lat, lon) for lon, lat in polygon]
            arcade.draw_polygon_filled(points, (105, 119, 105, 255))
            arcade.draw_polygon_outline(points, (151, 158, 133, 255), 1)

        # Trasa strategiczna: od pozycji okrętu przez wszystkie zapisane punkty.
        sx, sy = project(self.data.world_latitude, self.data.world_longitude)
        route = self.data.campaign_state.get("navigation_route", [])
        route_index = int(self.data.campaign_state.get("navigation_route_index", 0))
        route_points = [(sx, sy)]
        for waypoint in route:
            route_points.append(project(float(waypoint["latitude"]), float(waypoint["longitude"])))
        for index in range(len(route_points) - 1):
            start, end = route_points[index], route_points[index + 1]
            arcade.draw_line(*start, *end, (244, 202, 117, 230), 2)
        for index, (px, py) in enumerate(route_points[1:]):
            active = index == route_index
            arcade.draw_circle_filled(px, py, 7 if active else 5,
                                      (255, 210, 115, 255) if active else (190, 160, 105, 255))
            arcade.draw_text(str(index + 1), px + 7, py + 5, (255, 235, 190, 255), 9)

        for name, (latitude, longitude, country) in PORTS.items():
            px, py = project(latitude, longitude)
            selected = name == self.data.world_waypoint_port
            current = name == self.data.current_port
            color = (255, 218, 125, 255) if selected else (
                (130, 225, 190, 255) if current else (220, 230, 220, 255)
            )
            arcade.draw_circle_filled(px, py, 5 if selected or current else 3, color)
            if selected or current or country in {"Polska", "Niemcy", "Anglia", "Szkocja", "Francja", "Norwegia", "Włochy", "Grecja"}:
                arcade.draw_text(name, px + 6, py + 5, color, 8)
        base_colors = {"ALLIED": (105, 205, 255, 255), "AXIS": (235, 125, 105, 255),
                       "SOVIET": (220, 150, 220, 255), "NEUTRAL": (190, 190, 175, 255)}
        active_bases = naval_bases_for_campaign(self.data)
        for name, (latitude, longitude, country, faction, role) in active_bases.items():
            px, py = project(latitude, longitude)
            color = base_colors.get(faction, base_colors["NEUTRAL"])
            arcade.draw_polygon_filled([(px, py + 6), (px + 6, py), (px, py - 6), (px - 6, py)], color)
            if name in {"Scapa Flow", "Loch Ewe", "Rosyth", "Gibraltar", "Malta",
                        "Aleksandria", "Brest", "Lorient", "Saint-Nazaire", "Bordeaux",
                        "Kiel", "Wilhelmshaven", "Gdynia", "Kronsztad"}:
                arcade.draw_text(name, px + 8, py - 9, color, 8)

        sx, sy = project(self.data.world_latitude, self.data.world_longitude)
        heading = math.radians(compass_degrees(self.data.heading_degrees))
        arcade.draw_line(sx, sy, sx + math.sin(heading) * 22, sy + math.cos(heading) * 22,
                         (255, 235, 155, 255), 3)
        arcade.draw_circle_filled(sx, sy, 7, (255, 245, 190, 255))
        arcade.draw_circle_outline(sx, sy, 12, (20, 25, 30, 255), 2)

        route = self.data.campaign_state.get("navigation_route", [])
        route_index = int(self.data.campaign_state.get("navigation_route_index", 0))
        if route and route_index < len(route):
            waypoint = route[route_index]
            target_name = waypoint.get("name", "Punkt nawigacyjny")
            distance, bearing = distance_and_bearing(
                self.data.world_latitude, self.data.world_longitude,
                float(waypoint["latitude"]), float(waypoint["longitude"])
            )
            remaining_nm = distance
            previous = waypoint
            for following in route[route_index + 1:]:
                leg, _ = distance_and_bearing(
                    float(previous["latitude"]), float(previous["longitude"]),
                    float(following["latitude"]), float(following["longitude"])
                )
                remaining_nm += leg
                previous = following
            speed_knots = self.max_speed * self.speed_level / 4.0
            eta = f"{remaining_nm / speed_knots:.1f} h" if speed_knots > 0.1 else "—"
            target_info = (
                f"NASTĘPNY PUNKT: {target_name} ({route_index + 1}/{len(route)})  |  "
                f"ODLEGŁOŚĆ DO PUNKTU: {distance:.1f} Mm  |  "
                f"TRASA: {remaining_nm:.1f} Mm  |  KURS: {bearing:03.0f}°  |  ETA: {eta}"
            )
        else:
            target_info = "Dodaj punkty na mapie LPM, aby wyznaczyć trasę."
        arcade.draw_text(
            f"OKRĘT: {self.data.boat}  |  POZYCJA: {self.data.current_port or 'MORZE'}  |  "
            f"{abs(self.data.world_latitude):.2f}°{'N' if self.data.world_latitude >= 0 else 'S'}  "
            f"{abs(self.data.world_longitude):.2f}°{'E' if self.data.world_longitude >= 0 else 'W'}",
            WIDTH // 2, 645, UI_COLORS["muted"], 11, anchor_x="center"
        )
        arcade.draw_text(target_info, WIDTH // 2, 61, (255, 220, 145, 255), 12, anchor_x="center")
        arcade.draw_text(
            f"AUTOPILOT: {'WŁĄCZONY' if self.data.autopilot else 'WYŁĄCZONY'}  |  "
            f"PRĘDKOŚĆ: {self.max_speed * self.speed_level / 4:.1f} w.  |  "
            f"ZANURZENIE: {self.data.depth:.0f} m",
            WIDTH // 2, 42, UI_COLORS["text"], 11, anchor_x="center"
        )
        arcade.draw_text("LPM: PUNKT TRASY / BAZA  |  P: AUTOPILOT  |  F2: CHEATY  |  ESC/M: POWRÓT",
                         WIDTH // 2, 22, UI_COLORS["muted"], 10, anchor_x="center")

    def draw_stylized_3d_scene(self):
        # Stylizowana scena 2.5D: perspektywa, horyzont, fale i model okrętu.
        x1, x2 = 45, 795
        y1, y2 = 145, 585
        draw_panel(x1, y1, x2 - x1, y2 - y1)

        # Niebo i odległy horyzont.
        arcade.draw_lrbt_rectangle_filled(x1 + 8, x2 - 8, 355, y2 - 8, (91, 145, 169, 255))
        arcade.draw_lrbt_rectangle_filled(x1 + 8, x2 - 8, 335, 355, (177, 190, 177, 255))
        arcade.draw_circle_filled(675, 500, 27, (238, 210, 145, 255))

        # Dalekie pasma chmur.
        for cx, cy, width in ((170, 500, 90), (350, 535, 125), (535, 475, 75)):
            arcade.draw_ellipse_filled(cx, cy, width, 15, (185, 202, 198, 120))

        # Woda: kolejne pasma mają różną wysokość, co daje wrażenie perspektywy.
        arcade.draw_lrbt_rectangle_filled(x1 + 8, x2 - 8, y1 + 8, 355, (19, 83, 105, 255))
        for row in range(9):
            y = 345 - row * 22
            spread = 1.0 + row * 0.16
            for col in range(7):
                wx = x1 + 45 + col * 103 + math.sin(self.scene_time * 1.4 + row + col) * 9
                half = (13 + (row * 2)) * spread
                arcade.draw_line(wx - half, y, wx + half, y + math.sin(self.scene_time + col) * 2,
                                 (93, 164, 174, 150), 1 + row * 0.12)

        # Kilwater i kadłub. Po zanurzeniu sylwetka schodzi niżej i stopniowo znika.
        depth_ratio = min(1.0, max(0.0, self.data.depth / 40.0))
        boat_y = 292 - depth_ratio * 115
        visibility = max(45, int(255 - depth_ratio * 205))
        hull = (30, 48, 57, visibility)
        detail = (155, 174, 171, visibility)
        wake_y = boat_y - 4
        if depth_ratio < 0.82:
            for i in range(4):
                spread = 38 + i * 22
                arcade.draw_line(390 - spread, wake_y - i * 5, 390 - spread - 18, wake_y - 12 - i * 5,
                                 (180, 218, 218, max(35, visibility - i * 35)), 2)
                arcade.draw_line(390 + spread, wake_y - i * 5, 390 + spread + 18, wake_y - 12 - i * 5,
                                 (180, 218, 218, max(35, visibility - i * 35)), 2)

        # Kadłub w widoku bocznym z dziobem skierowanym w prawo.
        arcade.draw_polygon_filled(
            [(255, boat_y), (278, boat_y + 17), (475, boat_y + 17),
             (525, boat_y + 7), (545, boat_y), (525, boat_y - 10),
             (470, boat_y - 17), (300, boat_y - 17), (265, boat_y - 9)],
            hull
        )
        arcade.draw_line(278, boat_y + 2, 520, boat_y + 2, detail, 2)
        arcade.draw_polygon_filled(
            [(355, boat_y + 15), (375, boat_y + 15), (385, boat_y + 38),
             (420, boat_y + 38), (432, boat_y + 15)],
            hull
        )
        arcade.draw_line(402, boat_y + 38, 402, boat_y + 58, detail, 3)
        arcade.draw_line(395, boat_y + 48, 409, boat_y + 48, detail, 2)
        arcade.draw_circle_filled(385, boat_y + 5, 3, (205, 190, 125, visibility))

        # Gdy okręt schodzi głębiej, rysujemy delikatne bąble.
        if self.data.depth > 0:
            for i in range(5):
                bx = 555 + i * 13 + math.sin(self.scene_time * 2 + i) * 5
                by = boat_y - 8 + ((self.scene_time * 18 + i * 17) % 70)
                arcade.draw_circle_outline(bx, by, 2 + i % 2, (160, 205, 210, 130), 1)

        draw_panel(62, 160, 250, 62)
        arcade.draw_text("WIDOK Z ZEWNĄTRZ", 78, 195, UI_COLORS["text"], 13, bold=True)
        mode = "NA POWIERZCHNI" if self.data.depth <= 1 else f"ZANURZENIE: {self.data.depth:.0f} m"
        arcade.draw_text(mode, 78, 174, UI_COLORS["muted"], 12)
        arcade.draw_text("KAMERA  |  WIDOK BOCZNY", 775, 565, UI_COLORS["text"], 10, anchor_x="right")

    def draw_cheats_overlay(self):
        draw_rounded_box(300, 170, 680, 390, (5, 17, 29, 245), 18)
        arcade.draw_text("MENU CHEATÓW  |  TRYB TESTOWY", WIDTH // 2, 515,
                         (255, 215, 125, 255), 22, anchor_x="center", bold=True)
        options = (
            "1  +10 000 kredytów",
            "2  Uzupełnij paliwo, baterie, tlen i uzbrojenie",
            "3  Napraw kadłub i usuń zalanie",
            "4  Przywróć zdrowie, morale i zmęczenie załogi",
            "5  Uzupełnij amunicję torpedową i działa",
            "6  Teleportuj okręt do Scapa Flow",
            "7  Awaryjnie wynurz i zatrzymaj okręt",
            "8  Teleportuj 75 m od najbliższej wrogiej eskorty (limit 100 m)",
        )
        for index, label in enumerate(options):
            arcade.draw_text(label, 365, 465 - index * 39, UI_COLORS["text"], 14)
        arcade.draw_text("F2 lub ESC — zamknij menu", WIDTH // 2, 205,
                         UI_COLORS["muted"], 12, anchor_x="center")

    def draw_periscope_overlay(self):
        """Optyczna ramka peryskopu, podziałka namiaru i celownik."""
        cx, cy = WIDTH // 2, HEIGHT // 2
        radius = 302
        arcade.draw_circle_outline(cx, cy, radius, (8, 13, 16, 255), 20)
        arcade.draw_circle_outline(cx, cy, radius - 13, (190, 205, 190, 210), 2)
        for degrees in range(0, 360, 10):
            angle = math.radians(degrees - 90)
            inner = radius - (35 if degrees % 30 == 0 else 23)
            outer = radius - 8
            x1, y1 = cx + math.cos(angle) * inner, cy + math.sin(angle) * inner
            x2, y2 = cx + math.cos(angle) * outer, cy + math.sin(angle) * outer
            arcade.draw_line(x1, y1, x2, y2, (210, 220, 205, 220), 2 if degrees % 30 == 0 else 1)
        arcade.draw_line(cx - 72, cy, cx - 18, cy, (225, 225, 205, 230), 2)
        arcade.draw_line(cx + 18, cy, cx + 72, cy, (225, 225, 205, 230), 2)
        arcade.draw_line(cx, cy - 72, cx, cy - 18, (225, 225, 205, 230), 2)
        arcade.draw_line(cx, cy + 18, cx, cy + 72, (225, 225, 205, 230), 2)
        arcade.draw_circle_outline(cx, cy, 9, (225, 225, 205, 230), 2)
        bearing = (self.data.heading_degrees + self.periscope_view.yaw_degrees) % 360.0
        draw_panel(390, 654, 500, 42)
        arcade.draw_text(
            f"PERYSKOP OPTYCZNY  |  NAMIAR {bearing:03.0f}°  |  POWIĘKSZENIE {18.0 / self.periscope_view.fov_degrees:.1f}x",
            cx, 668, UI_COLORS["text"], 12, anchor_x="center", bold=True
        )
        draw_panel(360, 12, 560, 38)
        arcade.draw_text(
            "MYSZ: OBRÓT  |  KÓŁKO: ZOOM  |  P / ESC: POWRÓT DO WNĘTRZA",
            cx, 25, UI_COLORS["muted"], 10, anchor_x="center"
        )

    def on_draw(self):
        self.clear()
        if self.periscope_active:
            try:
                world_visuals = self.data.campaign_state.get("world", {})
                self.renderer.draw(
                    self.data.depth,
                    position=(self.data.position_x_nm, self.data.position_y_nm),
                    heading=self.data.heading_degrees,
                    contacts=self.data.sonar_contacts,
                    torpedoes=self.data.active_torpedoes,
                    moving=self.data.speed_level > 0,
                    periscope=True,
                    periscope_yaw=self.periscope_view.yaw_degrees,
                    periscope_pitch=self.periscope_view.pitch_degrees,
                    periscope_fov=self.periscope_view.fov_degrees,
                    weather=world_visuals.get("weather", "clear"),
                    day_phase=world_visuals.get("day_phase", "day"),
                    visibility_nm=world_visuals.get("visibility_nm", 18.0),
                    sea_state=world_visuals.get("sea_state", 1),
                )
                self.draw_periscope_overlay()
            except Exception as error:
                self.periscope_active = False
                self.renderer_error = f"Widok peryskopu: {error}"
                self._notify("Błąd widoku peryskopu — wrócono do wnętrza.")
            if self.cheats_open:
                self.draw_cheats_overlay()
            if self.help_open:
                self.draw_help_overlay()
            return
        if self.cheats_open:
            if self.map_active and not self.interior_active:
                self.draw_tactical_map()
            elif self.interior_active and self.interior_renderer:
                self.interior_renderer.draw()
            elif self.renderer:
                self.renderer.draw(self.data.depth, position=(self.data.position_x_nm, self.data.position_y_nm),
                                   heading=self.data.heading_degrees, contacts=self.data.sonar_contacts,
                                   torpedoes=self.data.active_torpedoes, moving=self.data.speed_level > 0)
            else:
                self.draw_stylized_3d_scene()
            self.draw_cheats_overlay()
            return
        if self.map_active and not self.interior_active:
            self.draw_tactical_map()
            if self.help_open:
                self.draw_help_overlay()
            return
        if self.interior_active and self.interior_renderer:
            try:
                self.interior_renderer.draw()
            except Exception as error:
                print(f"Błąd renderowania wnętrza 3D: {error}")
                self.interior_active = False
                self.interior_renderer = None
                self.interior_error = str(error)
                self.renderer_error = f"Wnętrze 3D: {error}"
                self.draw_stylized_3d_scene()
                arcade.draw_text(
                    "WIDOK WNĘTRZA 3D NIEDOSTĘPNY — przywrócono widok awaryjny",
                    WIDTH // 2, 600, (255, 205, 120, 255), 13,
                    anchor_x="center"
                )
                return
            draw_panel(25, 25, 1230, 100)
            mode_title = "WNĘTRZE OKRĘTU — WIDOK PIERWSZOOSOBOWY" if self.interior_mode == "first" else "WNĘTRZE OKRĘTU — PRZEKRÓJ KADŁUBA"
            arcade.draw_text(mode_title, 50, 97, UI_COLORS["text"], 14, bold=True)
            if self.interior_mode == "first":
                room = self.interior_renderer._room_name()
                arcade.draw_text(f"{room}   |   Kliknij stanowisko lub korytarz, aby się przemieścić   |   TAB: ekwipunek   |   Mysz: rozglądanie",
                                 50, 63, UI_COLORS["muted"], 11)
                systems = self.data.interior_systems
                status_text = (
                    f"NAWIGACJA: {systems['navigation']}   |   PERYSKOP: {systems['periscope']}   |   "
                    f"SILNIKI: {systems['engines']}   |   RADIO: {systems['radio']}   |   TORPEDY: {systems['torpedoes']}"
                )
                arcade.draw_text(status_text, 50, 42, UI_COLORS["text"], 10)
                for station_index, (station_name, sx, sz, station_key) in enumerate(self.interior_renderer.stations):
                    x0 = 20 + station_index * 155
                    label = station_name[:17]
                    if station_key == "mines":
                        label = f"MINY: {self.data.campaign_state.get('mine_inventory', 0)}"
                    elif station_key == "weapons":
                        label = "MAGAZYN BRONI"
                    elif station_key == "hatch":
                        label = "DRABINKA / WŁAZ"
                    arcade.draw_lrbt_rectangle_filled(x0, x0 + 148, 18, 78, (16, 57, 72, 235))
                    arcade.draw_lrbt_rectangle_outline(x0, x0 + 148, 18, 78, (95, 155, 165, 255), 1)
                    arcade.draw_text(label, x0 + 74, 43, UI_COLORS["text"], 9,
                                     anchor_x="center", bold=True)
                if self.interior_renderer.move_target is not None:
                    arcade.draw_text("PRZEMIESZCZANIE DO STANOWISKA…", WIDTH // 2, 150,
                                     (255, 220, 145, 255), 12, anchor_x="center")
                nearby_name, _ = self.interior_renderer._nearby_station()
                if nearby_name:
                    arcade.draw_text(f"Kliknij ponownie, aby obsłużyć: {nearby_name}", WIDTH // 2, 150,
                                     (255, 220, 145, 255), 13, anchor_x="center", bold=True)
                if self.interior_renderer.message_timer > 0:
                    arcade.draw_text(self.interior_renderer.message, WIDTH // 2, 175,
                                     (255, 220, 145, 255), 14, anchor_x="center", bold=True)
                if self.interior_renderer.inventory_open:
                    from ship_inventory import inventory_items
                    arcade.draw_lrbt_rectangle_filled(365, 915, 185, 555, (5, 20, 31, 245))
                    arcade.draw_lrbt_rectangle_outline(365, 915, 185, 555, (125, 180, 185, 255), 2)
                    arcade.draw_text("MAGAZYN OKRĘTOWY", 395, 515, UI_COLORS["text"], 18, bold=True)
                    arcade.draw_text("WYPOSAŻENIE I BROŃ", 395, 484, UI_COLORS["muted"], 11)
                    for item_index, (item_name, quantity) in enumerate(inventory_items(self.data)):
                        y = 445 - item_index * 32
                        arcade.draw_text(item_name.upper(), 400, y, UI_COLORS["text"], 12)
                        arcade.draw_text(str(quantity), 865, y, (255, 220, 145, 255), 13,
                                         anchor_x="right", bold=True)
                    arcade.draw_text(f"TORPEDY W MAGAZYNIE: {self.data.torpedos_in_magazine}   |   AMUNICJA DZIAŁA: {self.data.gun_ammo}",
                                     395, 210, UI_COLORS["text"], 11)
                    arcade.draw_text("TAB — zamknij ekwipunek", 640, 165, UI_COLORS["muted"], 11,
                                     anchor_x="center")
            else:
                arcade.draw_text("Przekrój: dziób — torpedy | maszynownia | centrala | koje i zapasy | rufa",
                                 50, 63, UI_COLORS["muted"], 13)
                systems = self.data.interior_systems
                arcade.draw_text(
                    f"NAWIGACJA: {systems['navigation']}   |   PERYSKOP: {systems['periscope']}   |   "
                    f"SILNIKI: {systems['engines']}   |   RADIO: {systems['radio']}   |   TORPEDY: {systems['torpedoes']}",
                    50, 42, UI_COLORS["text"], 10
                )
                arcade.draw_text(
                    "1: centrala   2: peryskop   3: silniki   4: radio   5: torpedy   |   F: obsługa",
                    WIDTH // 2, 150, UI_COLORS["text"], 13, anchor_x="center"
                )
                if self.interior_renderer.message_timer > 0:
                    arcade.draw_text(self.interior_renderer.message, WIDTH // 2, 175,
                                     (255, 220, 145, 255), 14, anchor_x="center", bold=True)
            if self.interior_renderer.helm_control and self.interior_mode == "first":
                arcade.draw_text(
                    f"STANOWISKO STEROWE  |  {self.speed_level}/4  |  KURS {self.data.heading_degrees:05.1f}°",
                    WIDTH // 2, 285, (255, 220, 145, 255), 14,
                    anchor_x="center", bold=True
                )
                for x0, x1, y0, y1, label in (
                    (790, 900, 205, 245, "KURS −"),
                    (905, 1015, 205, 245, "KURS +"),
                    (1020, 1110, 205, 245, "WOLNIEJ"),
                    (1115, 1225, 205, 245, "SZYBCIEJ"),
                    (790, 900, 155, 195, "WYNURZ"),
                    (905, 1015, 155, 195, "ZANURZ"),
                    (1020, 1225, 155, 195, "OPUŚĆ STER"),
                ):
                    arcade.draw_lrbt_rectangle_filled(x0, x1, y0, y1, (20, 72, 85, 245))
                    arcade.draw_lrbt_rectangle_outline(x0, x1, y0, y1, (125, 180, 185, 255), 1)
                    arcade.draw_text(label, (x0 + x1) / 2, y0 + 14, UI_COLORS["text"],
                                     10, anchor_x="center", bold=True)
            arcade.draw_text("Klikaj stanowiska i elementy pulpitu   |   I: wnętrze   |   F1: instrukcja   |   ESC: powrót",
                             1225, 97, UI_COLORS["text"], 11, anchor_x="right")
            if self.help_open:
                self.draw_help_overlay()
            return
        if self.renderer:
            world_visuals = self.data.campaign_state.get("world", {})
            try:
                self.renderer.draw(
                    self.data.depth,
                    position=(self.data.position_x_nm, self.data.position_y_nm),
                    heading=self.data.heading_degrees,
                    contacts=self.data.sonar_contacts,
                    torpedoes=self.data.active_torpedoes,
                    moving=self.data.speed_level > 0,
                    weather=world_visuals.get("weather", "clear"),
                    day_phase=world_visuals.get("day_phase", "day"),
                    visibility_nm=world_visuals.get("visibility_nm", 18.0),
                    sea_state=world_visuals.get("sea_state", 1),
                )
            except Exception as error:
                print(f"Błąd renderowania zewnętrznego 3D: {error}")
                self.renderer_error = str(error)
                self.renderer = None
                self.draw_stylized_3d_scene()
                arcade.draw_text(
                    "RENDERER 3D ZATRZYMANY — uruchomiono widok awaryjny",
                    WIDTH // 2, 600, (255, 205, 120, 255), 13,
                    anchor_x="center"
                )
        else:
            self.draw_stylized_3d_scene()
            if self.renderer_error:
                arcade.draw_text(
                    "3D niedostępne — uruchomiono tryb zgodności",
                    WIDTH // 2, 600, (255, 205, 120, 255), 13,
                    anchor_x="center"
                )

        if self.interior_error:
            arcade.draw_text(
                f"Wnętrze 3D niedostępne: {self.interior_error[:110]}",
                WIDTH // 2, 600, (255, 190, 120, 255), 11,
                anchor_x="center"
            )

        world = self.data.campaign_state.get("world", {})
        if world.get("day_phase") == "night":
            arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (5, 14, 38, 48))
        weather = world.get("weather", "clear")
        if weather == "fog":
            arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (190, 205, 205, 28))
        elif weather in ("rain", "storm"):
            rain_alpha = 90 if weather == "rain" else 145
            for index in range(34 if weather == "rain" else 58):
                x = (index * 83 + int(self.scene_time * 115)) % WIDTH
                y = (index * 47 - int(self.scene_time * 260)) % HEIGHT
                arcade.draw_line(x, y, x - 8, y - 18, (175, 205, 220, rain_alpha), 1)
        if world.get("air_alert", 0) > 0:
            arcade.draw_lrbt_rectangle_outline(8, WIDTH - 8, 8, HEIGHT - 8,
                                               (220, 65, 50, 210), 4)
            arcade.draw_text("ALARM LOTNICZY — NATYCHMIASTOWE ZANURZENIE",
                             WIDTH // 2, HEIGHT - 48, (255, 115, 95, 255),
                             15, anchor_x="center", bold=True)
        self.draw_contact_markers()
        self.draw_hud()
        if self.help_open:
            self.draw_help_overlay()

    def draw_contact_markers(self):
        """Znaczniki wykrytych jednostek nad sceną 3D."""
        if not self.renderer:
            return
        for contact in self.data.sonar_contacts:
            if not contact.get("detected") or contact.get("sunk"):
                continue
            point = self.renderer.project(contact["x_nm"], contact["y_nm"], 3.5)
            if point is None:
                continue
            x, y = point
            color = (255, 120, 100, 255) if contact["kind"] == "ESCORT" else (130, 235, 180, 255)
            if contact["id"] == self.data.selected_target_id:
                color = (255, 220, 125, 255)
            distance = math.hypot(contact["x_nm"] - self.data.position_x_nm, contact["y_nm"] - self.data.position_y_nm)
            arcade.draw_triangle_filled(x, y + 4, x - 6, y + 14, x + 6, y + 14, color)
            self.labels.add(f"{contact['id']}  {distance:.1f} Mm", x, y + 18, color, 11, anchor_x="center", key=contact["id"])

    def draw_help_overlay(self):
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (0, 0, 0, 175))
        draw_panel(205, 115, 870, 500)
        arcade.draw_text("INSTRUKCJA I STEROWANIE", WIDTH // 2, 565,
                         UI_COLORS["text"], 23, anchor_x="center", bold=True)
        tabs = (
            ("STEROWANIE", 250, 230),
            ("WNĘTRZE I ZAŁOGA", 515, 230),
            ("SYSTEMY I MISJE", 780, 230),
        )
        for index, (label, x, width) in enumerate(tabs):
            color = (35, 105, 120, 255) if index == self.help_tab else (25, 45, 58, 255)
            arcade.draw_lrbt_rectangle_filled(x, x + width, 492, 535, color)
            arcade.draw_lrbt_rectangle_outline(x, x + width, 492, 535,
                                               (160, 190, 195, 220), 1)
            arcade.draw_text(label, x + width / 2, 507, UI_COLORS["text"],
                             11, anchor_x="center", bold=index == self.help_tab)
        pages = (
            (
                "W/S lub 1–4 — zwiększanie prędkości; 0 — zatrzymanie",
                "A/D — ster kierunku; Q/E — zmiana zanurzenia",
                "G — uruchomienie silników; V — diesel / napęd elektryczny",
                "M — mapa nawigacyjna; P — autopilot do wskazanego punktu",
                "Mysz — obrót kamery; R — reset kamery; ESC — pauza",
            ),
            (
                "I — wejście do wnętrza; K — szybkie wejście do kiosku",
                "O — wyjście z wnętrza na pokład / widok zewnętrzny; WASD — ruch",
                "Mysz — rozglądanie; F — obsługa urządzenia w zasięgu",
                "P — widok optyczny podniesionego peryskopu; kółko — zoom",
                "Podejdź do centrali nawigacyjnej i naciśnij F, aby przejąć stery",
                "Przy sterach: A/D — kurs, W/S — prędkość, Q/E — zanurzenie",
                "F — opuszczenie stanowiska; TAB — przekrój okrętu",
                "Ster, napęd i zanurzenie obsługujesz przyciskami ekranowymi",
            ),
            (
                "H — sonar pasywny; J — aktywny ping; T — wybór celu",
                "SPACJA — torpeda; C — działo pokładowe (tylko na powierzchni)",
                "K — wejście do kiosku; O — wyjście z wnętrza na zewnątrz",
                "B — baza morska w porcie; F5 — zapis kampanii",
                "X — zmiana tempa symulacji; F1 — otwarcie tej instrukcji",
                "W widoku pierwszoosobowym załoga porusza się po głównym korytarzu",
            ),
        )
        for index, line in enumerate(pages[self.help_tab]):
            arcade.draw_text(line, 265, 445 - index * 48, UI_COLORS["text"], 14)
        arcade.draw_text("F1 lub ESC — zamknij instrukcję   |   1–3 — zmiana zakładki",
                         WIDTH // 2, 145, UI_COLORS["muted"], 12, anchor_x="center")

    def draw_hud(self):
        data = self.data
        draw_panel(20, 632, 720, 72)
        self.labels.add(objective_text(data), 38, 674, (255, 220, 145, 255), 16, bold=True)
        minutes = int(data.game_minutes)
        captain, _ = fit_text(data.captain or "—", 12, 180)
        self.labels.add(
            f"{data.boat}   |   {captain}   |   {data.current_port or data.starting_port}: {port_distance(data):.1f} Mm   |   {data.money} zł",
            38, 646, UI_COLORS["muted"], 12
        )
        if is_hunted(data):
            draw_rounded_box(20, 590, 230, 32, (150, 35, 30, 230), 8)
            self.labels.add("ESKORTA NAS TROPI", 135, 600, (255, 255, 255, 255), 13, anchor_x="center", bold=True)
        elif port_distance(data) <= PORT_RADIUS_NM:
            draw_rounded_box(20, 590, 330, 32, (25, 95, 110, 230), 8)
            self.labels.add("PORT — B: OTWÓRZ BAZĘ MORSKĄ", 185, 600, (255, 255, 255, 255), 12, anchor_x="center")

        notice = "SILNIKI SĄ ZATRZYMANE — naciśnij G" if self.engine_warning_timer > 0 else (
            self.notice if self.notice_timer > 0 else "")
        if notice:
            self.labels.add(notice[:90], 640, 128, (255, 220, 145, 255), 14, anchor_x="center", bold=True)

        draw_panel(950, 262, 310, 442)
        self.labels.add("PARAMETRY OKRĘTU", 970, 672, UI_COLORS["text"], 15, bold=True)
        speed = self.max_speed * self.speed_level / 4
        sonar = "PASYWNY" if data.sonar_mode == "PASSIVE" else "WYŁ."
        if data.self_detectable_timer > 0:
            sonar += " + PING"
        rows = (
            ("Prędkość", f"{speed:.1f} / {self.max_speed:.1f} w.", None),
            ("Kurs", f"{compass_degrees(data.heading_degrees):05.1f}°", None),
            ("Zanurzenie / zadane", f"{data.depth:.0f} / {data.ballast_level * 2:.0f} m", None),
            ("Czas misji", f"{minutes // 60:02d}:{minutes % 60:02d}   x{self.time_scale}" + (f"   przewijanie {self.time_skip_remaining / 3600:.1f} h" if self.time_skip_remaining > 0 else ""), None),
            ("Torpedy", f"{data.torpedos_in_magazine}/{data.max_torpedo_in_magazine}", None),
            ("Amunicja działa", f"{data.gun_ammo} szt.  |  {data.gun_cooldown:.1f} s", None),
            ("Napęd", ("ELEKTR." if data.electric_motor or data.depth > 1 else "DIESEL") + " " + data.interior_systems["engines"], None),
            ("Sonar", sonar, None),
            ("Kadłub", f"{data.hull_integrity:.0f}%", data.hull_integrity),
            ("Zalanie", f"{data.flooding_percent:.0f}%", 100 - data.flooding_percent),
            ("Paliwo", f"{data.fuel_percent:.0f}%", data.fuel_percent),
            ("Bateria", f"{data.battery_percent:.0f}%", data.battery_percent),
            ("Tlen", f"{data.oxygen_percent:.0f}%", data.oxygen_percent),
            ("Pogoda / pora", f"{world_report(data)['weather']} / {'dzień' if data.campaign_state.get('world', {}).get('day_phase', 'day') == 'day' else 'noc'}", None),
            ("Temp. silników", f"{data.campaign_state.get('world', {}).get('engine_temperature', 25.0):.0f}°C", None),
        )
        for index, (label, value, health) in enumerate(rows):
            y = 640 - index * 27
            self.labels.add(label, 970, y, UI_COLORS["muted"], 12)
            self.labels.add(value, 1240, y, UI_COLORS["text"], 12, anchor_x="right")
            if health is not None:
                color = (95, 200, 150, 255) if health > 50 else (235, 185, 90, 255) if health > 25 else (225, 80, 65, 255)
                arcade.draw_lrbt_rectangle_filled(970, 1240, y - 9, y - 5, (30, 55, 70, 255))
                if health > 0:
                    arcade.draw_lrbt_rectangle_filled(970, 970 + 270 * health / 100, y - 9, y - 5, color)

        self.labels.draw()
        if self.journal_open:
            world = data.campaign_state.get("world", {})
            journal = world.get("journal", [])
            draw_panel(250, 145, 780, 430)
            arcade.draw_text("DZIENNIK POKŁADOWY  |  L: ZAMKNIJ", 280, 540,
                             UI_COLORS["text"], 18, bold=True)
            if not journal:
                arcade.draw_text("Brak wpisów w dzienniku.", 280, 490, UI_COLORS["muted"], 13)
            for index, entry in enumerate(reversed(journal[-12:])):
                y = 500 - index * 27
                minute = float(entry.get("minute", 0))
                stamp = f"{int(minute // 60):02d}:{int(minute % 60):02d}"
                category = str(entry.get("category", "INFO"))
                message = str(entry.get("message", ""))
                arcade.draw_text(f"{stamp}  [{category}]  {message[:86]}",
                                 280, y, UI_COLORS["muted"], 11)
            report = world_report(data)
            arcade.draw_text(
                f"Patrole lotnicze: wykryte {report['air_patrols_detected']} | "
                f"ominięte {report['air_patrols_evaded']} | Zdarzenia: {report['events']}",
                280, 175, UI_COLORS["text"], 11
            )


class MenuPanelView(arcade.View):
    """Prosty ekran z tytułem, tekstem i kolumną przycisków."""

    def __init__(self, title, lines, buttons, color=UI_COLORS["text"]):
        super().__init__()
        self.title, self.lines, self.title_color = title, list(lines), color
        self.background = arcade.load_texture(asset("assets/backgrounds/background_1.jpg"))
        self.manager = arcade.gui.UIManager()
        self.buttons = []
        layout = arcade.gui.UIBoxLayout(vertical=True, space_between=14, x=(WIDTH - 300) // 2, y=130)
        for text, action in buttons:
            button = make_button(text=text, width=300)
            button.on_click = lambda event, action=action: action()
            self.buttons.append(button)
            layout.add(button)
        layout.do_layout()
        self.manager.add(layout)

    def on_show_view(self):
        self.manager.enable()
        self.manager.execute_layout()

    def on_hide_view(self):
        self.manager.disable()

    def on_draw(self):
        self.clear()
        arcade.draw_texture_rect(self.background, arcade.rect.LBWH(0, 0, WIDTH, HEIGHT))
        draw_panel(290, 95, 700, 540)
        arcade.draw_text(self.title, WIDTH // 2, 570, self.title_color, 30, anchor_x="center", bold=True)
        for index, line in enumerate(self.lines):
            draw_fitted(line, WIDTH // 2, 515 - index * 30, UI_COLORS["text"], 15, 650, anchor_x="center")
        draw_button_group(*self.buttons)
        self.manager.draw()


class PauseView(MenuPanelView):
    def __init__(self, game_view):
        self.game_view = game_view
        super().__init__("PAUZA", [objective_text(game_view.data), ""], (
            ("WRÓĆ DO GRY", self.resume), ("ZAPISZ", self.save),
            ("MENU GŁÓWNE", lambda: self.window.show_view(MainMenu())),
        ))

    def resume(self):
        self.window.show_view(self.game_view)

    def save(self):
        try:
            save_game(self.game_view.data)
            self.lines[1] = "Zapisano kampanię."
        except (SaveError, OSError) as error:
            self.lines[1] = f"Nie udało się zapisać: {error}"

    def on_key_press(self, symbol, modifiers):
        if symbol == arcade.key.ESCAPE:
            self.resume()


class MissionEndView(MenuPanelView):
    def __init__(self, data, won):
        record_mission(data, "WON" if won else "LOST")
        world_summary = world_report(data)
        if data.campaign_state.get("mission_history"):
            data.campaign_state["mission_history"][-1]["world"] = world_summary
        escorts = sum(1 for item in data.sonar_contacts if item["kind"] == "ESCORT" and item.get("sunk"))
        merchants = sum(1 for item in data.sonar_contacts if item["kind"] == "MERCHANT" and item.get("sunk"))
        minutes = int(data.game_minutes)
        super().__init__(
            "MISJA WYKONANA" if won else "OKRĘT UTRACONY",
            [f"{data.boat} — {data.captain}",
             "Okręt wrócił do portu po wykonaniu zadania." if won else "Okręt nie wrócił z patrolu.",
             f"Zatopione statki handlowe: {merchants}   |   eskorty: {escorts}",
             f"Czas misji: {minutes // 60:02d}:{minutes % 60:02d}   |   Kadłub: {data.hull_integrity:.0f}%   |   Środki: {data.money} zł",
             f"Pogoda: {world_summary['weather']}   |   Patrole lotnicze: {world_summary['air_patrols_detected']} wykrycia / {world_summary['air_patrols_evaded']} ominięcia"],
            ((("BAZA MORSKA", lambda: self.window.show_view(
                  PortManagementView(data, GameView(data)))),
              ("NOWA GRA", lambda: self.window.show_view(GameCreation(GameData()))),
              ("MENU GŁÓWNE", lambda: self.window.show_view(MainMenu())))
             if won else
             (("NOWA GRA", lambda: self.window.show_view(GameCreation(GameData()))),
              ("MENU GŁÓWNE", lambda: self.window.show_view(MainMenu())))),
            (140, 230, 175, 255) if won else (240, 120, 100, 255),
        )


def main():  # Główna funkcja uruchamiająca aplikację
    window = arcade.Window(WIDTH, HEIGHT, TITLE)
    menu_view = MainMenu()
    window.show_view(menu_view)
    arcade.run()


if __name__ == "__main__":
    main()
