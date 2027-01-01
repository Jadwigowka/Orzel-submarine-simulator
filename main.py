# Importy
import math
import copy
import time
from pathlib import Path
import arcade
import arcade.gui
from arcade import shape_list
from pyglet.graphics import Batch
from submarine_3d import Submarine3DRenderer
from submarine_interior import SubmarineInteriorRenderer
from game_core import (GameData, MAX_TURN_RATE_DEGREES, autopilot_goal, compass_degrees, current_max_speed, intercept_solution,
                       advance_navigation, advance_systems, advance_sonar, advance_torpedoes,
                       initialize_sonar_contacts, teleport_near_nearest_enemy)
from ship_commands import execute
from ship_inventory import (advance_personal_weapon, advance_personal_weapon_visual,
                            inventory_items, weapon_state)
from damage_model import COMPARTMENTS, damage_summary
from combat_ai import (log_combat_event, PORT_RADIUS_NM, advance_enemies, is_hunted,
                       mission_status, objective_text, port_distance)
from historical_data import HISTORICAL_COMMANDERS, commander_matches_boat
from save_system import save_game, load_game, SaveError, MAX_CAPTAIN_LENGTH
from campaign_management import (PortManagementView, ensure_campaign_data, record_mission, advance_crew,
                                 advance_side_mission, side_objective_text)
from world_simulation import advance_radio, advance_world, clock_minutes, world_report, log_event
from periscope import (PeriscopeView, can_use_periscope, compass_bearing, contact_bearing, contact_type_known,
                       measure_range, MAX_FOV_DEGREES)
from mine_warfare import ensure_mine_inventory, advance_minefields
from chart_view import FACTION_COLORS, ChartView, format_position
from station_panel_layout import visible_status_rows, status_row_y
from world_map import (PORTS, distance_and_bearing, dock_at, ensure_world_position, keep_contacts_at_sea, nearby_port,
                       port_position, rhumb_bearing, world_to_local,
                       ensure_campaign_calendar, advance_campaign_calendar)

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
    # Paleta przyrządów okrętowych: granat, stal, morski turkus i biel.
    "panel": (5, 20, 33, 242), "button": (18, 52, 70, 255),
    "hover": (28, 112, 126, 255), "text": (239, 244, 238, 255),
    "muted": (158, 183, 190, 255)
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
        if item is not None and item.font_size != size:
            item.font_size = size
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


KIND_NAMES = {"MERCHANT": "statek handlowy", "ESCORT": "okręt eskortowy"}


def contact_kind(contact):
    return KIND_NAMES[contact["kind"]] if contact_type_known(contact) else "typ nieznany"


def contact_color(contact, selected=False):
    if selected:
        return (255, 220, 125, 255)
    if not contact_type_known(contact):
        return (220, 225, 230, 255)
    return (255, 120, 100, 255) if contact["kind"] == "ESCORT" else (130, 235, 180, 255)


def draw_button_group(*buttons):
    """Jednolity efekt hover: pulsująca ramka i przesuwający się refleks."""
    moment = time.monotonic()
    for button in buttons:
        rect = button.rect
        hovered = bool(button.hovered)
        color = UI_COLORS["hover"] if hovered else UI_COLORS["button"]
        draw_rounded_box(rect.left, rect.bottom, rect.width, rect.height, color)
        if hovered:
            pulse = (math.sin(moment * 6.0) + 1.0) * 0.5
            pad = 1.0 + pulse * 2.0
            alpha = int(95 + pulse * 125)
            arcade.draw_lrbt_rectangle_outline(
                rect.left - pad, rect.right + pad, rect.bottom - pad, rect.top + pad,
                (85, 210, 218, alpha), 1.5
            )
            travel = (moment * 105.0) % max(1.0, rect.width)
            arcade.draw_line(rect.left + travel, rect.top - 2,
                             min(rect.right, rect.left + travel + 24), rect.top - 2,
                             (190, 245, 235, 220), 2)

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

    def on_hide_view(self):
        # MainMenu nie obsługuje sterowania klawiaturą ani przechwytywania myszy.
        # Przy przejściu do innego widoku wyłączamy wyłącznie jego UIManager.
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
            current = levels.index(self.game_data.difficulty) if self.game_data.difficulty in levels else 1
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
            if not commander_matches_boat(self.game_data.captain, self.game_data.boat):
                self.message = "Wybrany historyczny dowódca nie pasuje do tego okrętu. Wybierz innego kapitana."
                return
            if self.game_data.difficulty not in DIFFICULTY_NAMES:
                self.game_data.difficulty = "Normal"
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
            f"Trudność: {DIFFICULTY_NAMES.get(self.game_data.difficulty, 'Normalny')}   Port: {port}   Kapitan: {captain}",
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
        # Niepoprawna nazwa portu w starszym lub ręcznie zmienionym stanie
        # nie może przerwać rysowania ekranu wyboru.
        self.selected = game_data.starting_port if game_data.starting_port in PORTS else "Gdynia"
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
        initialize_sonar_contacts(data)
        keep_contacts_at_sea(data)
        if legacy_campaign:
            self.data.campaign_state["mission_selected"] = True
        self.background = arcade.load_texture(asset("assets/backgrounds/background_1.jpg"))
        self.pressed_keys = set()
        self.ui_pointer = (WIDTH / 2, HEIGHT / 2)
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
        self.cursor_free = False  # we wnętrzu: prawy przycisk zwalnia kursor
        self._held_button = None
        self.map_message = ''
        self.time_scale = 1
        self.time_skip_remaining = 0.0
        self.time_skip_steps_per_frame = 40
        self.journal_open = False
        self.help_open = False
        self.help_tab = 0
        self.cheats_open = False
        self.labels = TextLayer()
        self.overlay = TextLayer()
        self.chart = None
        self._drag_distance = None  # ruch kursora od naciśnięcia na mapie
        self._port_check = 0.0
        if data.autopilot and not data.campaign_state.get("navigation_route") and data.world_waypoint_port in PORTS:
            # Starsze zapisy znały tylko port docelowy.
            latitude, longitude, _country = PORTS[data.world_waypoint_port]
            data.campaign_state["navigation_route"] = [
                {"latitude": latitude, "longitude": longitude, "name": data.world_waypoint_port}]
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
        if captured == self.mouse_captured:
            return
        try:
            self.window.set_exclusive_mouse(captured)
            self.window.set_mouse_visible(not captured)
            self.mouse_captured = captured
        except Exception as error:
            self.mouse_captured = False
            print(f"Nie udało się zmienić trybu myszy: {error}")

    def _sync_mouse(self):
        """Jedyne miejsce decydujące o kursorze, wywoływane po każdej zmianie stanu."""
        if self.window.current_view is not self:
            return  # klawisz właśnie otworzył pauzę lub port
        needs_cursor = self._overlay_open or (self.periscope_active and self.cursor_free)
        interior = self.interior_renderer if self.interior_active else None
        if interior and not self.periscope_active:
            deck_gun_uses_physical_controls = interior.mode == "deck" and interior.active_station == "deck_gun"
            needs_cursor = (needs_cursor or self.cursor_free or interior.inventory_open
                            or (interior.active_station is not None and not deck_gun_uses_physical_controls))
        self._set_mouse_capture(not needs_cursor)

    @property
    def _overlay_open(self):
        return self.map_active or self.cheats_open or self.help_open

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
        self._sync_mouse()

    def on_hide_view(self):
        self.pressed_keys.clear()
        self._set_mouse_capture(False)

    def on_deactivate(self):
        # Po utracie fokusu okno nie dostanie zdarzeń puszczenia klawiszy.
        self.pressed_keys.clear()
        self._held_button = None

    def on_activate(self):
        # Menedżer okien mógł odebrać kursor; ustaw go zgodnie ze stanem gry.
        self.mouse_captured = None
        self._sync_mouse()

    def on_mouse_motion(self, x, y, dx, dy):
        self.ui_pointer = (x, y)
        if self._overlay_open or not self.mouse_captured:
            return
        self._look(x, y, dx, dy)

    def _look(self, x, y, dx, dy):
        if self.periscope_active:
            self.periscope_view.rotate(dx, dy)
        elif self.interior_active and self.interior_renderer:
            self.interior_renderer.on_mouse_motion(x, y, dx, dy)
        elif self.renderer:
            self.renderer.on_mouse_motion(x, y, dx, dy)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        self.ui_pointer = (x, y)
        if self.map_active and self._drag_distance is not None:
            self._drag_distance += math.hypot(dx, dy)
            self._open_chart().pan(dx, dy)
        if self._overlay_open:
            return
        # Przy pulpicie kursor służy do klikania; rozglądanie z prawym przyciskiem.
        if self.mouse_captured or buttons & arcade.MOUSE_BUTTON_RIGHT:
            self._look(x, y, dx, dy)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.map_active and not self.cheats_open and not self.help_open:
            self._open_chart().zoom(scroll_y, x, y)
        if self._overlay_open:
            return
        if self.periscope_active:
            self.periscope_view.zoom(scroll_y)
        elif self.interior_active and self.interior_renderer:
            self.interior_renderer.on_mouse_scroll(x, y, scroll_x, scroll_y)
        elif self.renderer:
            self.renderer.on_mouse_scroll(x, y, scroll_x, scroll_y)

    def _command(self, name, value=None):
        """Rozkaz dla okrętu; wynik trafia na ekran niezależnie od widoku."""
        if name in ("torpedo_reload_forward", "torpedo_reload_aft") and self.interior_active and self.interior_renderer:
            side = "bow" if name.endswith("forward") else "stern"
            if self.interior_renderer.mode == "first" and self.interior_renderer.level == 0:
                success, message = self.interior_renderer.start_torpedo_reload(side)
                self._say(message)
                return success
        success, message = execute(self.data, name, value)
        self._say(message)
        return success

    def _say(self, text):
        self.map_message = text
        self._notify(text)
        # Komunikat rozkazu już pokazano; nie powtarzaj go z advance_*.
        self._last_messages = (self.data.last_system_warning, self.data.last_torpedo_message)

    def on_key_press(self, symbol, modifiers):
        self._handle_key(symbol)
        self._handle_interior_request()
        self._sync_mouse()

    def _handle_key(self, symbol):
        if self.cheats_open:
            self._cheat_key(symbol)
        elif symbol == arcade.key.F2:
            self.cheats_open = True
            self.help_open = False
            self.pressed_keys.clear()
        elif self.help_open:
            if symbol in (arcade.key.F1, arcade.key.ESCAPE):
                self.help_open = False
            elif arcade.key.KEY_1 <= symbol <= arcade.key.KEY_3:
                self.help_tab = symbol - arcade.key.KEY_1
        elif symbol == arcade.key.F1:
            self.help_open = True
            self.pressed_keys.clear()
        elif self.journal_open and symbol in (arcade.key.L, arcade.key.ESCAPE):
            self.journal_open = False
        elif self._common_key(symbol):
            pass
        elif self.map_active:
            self._map_key(symbol)
        elif self.periscope_active:
            self._periscope_key(symbol)
        elif self.interior_active and self.interior_renderer:
            self._interior_key(symbol)
        else:
            self._exterior_key(symbol)

    def _common_key(self, symbol):
        """Klawisze działające tak samo w każdym widoku."""
        if symbol == arcade.key.F5:
            try:
                path = save_game(self.data)
                self._notify(f"Zapisano kampanię: {path.name}")
            except (SaveError, OSError) as error:
                self._notify(f"Nie udało się zapisać: {error}")
        elif symbol == arcade.key.X:
            # Sześć poziomów przyspieszenia; symulacja nadal liczy krótkimi krokami,
            # więc torpedy, alarmy i wykrycia nie są pomijane.
            self.time_scale = {1: 5, 5: 20, 20: 60, 60: 120, 120: 240, 240: 360}.get(self.time_scale, 1)
            self._notify(f"Tempo symulacji: x{self.time_scale}. X zmienia prędkość.")
        elif symbol == arcade.key.F6:
            self._queue_time_skip(1)
        elif symbol == arcade.key.F7:
            self._queue_time_skip(6)
        elif symbol == arcade.key.L:
            self.journal_open = True
        elif symbol == arcade.key.M and not self.periscope_active:
            self.map_active = not self.map_active
            self.pressed_keys.clear()
        elif symbol == arcade.key.B and not self.periscope_active and not self.interior_active:
            self._open_port()
        else:
            return False
        return True

    def _open_port(self):
        docked = (port_distance(self.data) <= PORT_RADIUS_NM
                  and self.data.depth <= 1.0 and self.data.speed_level == 0)
        if docked and self.data.interior_systems["engines"] == "ZATRZYMANE":
            self.window.show_view(PortManagementView(self.data, self))
        elif docked:
            self._notify("ZATRZYMAJ SILNIKI (G), ABY OTWORZYĆ BAZĘ.")
        else:
            self._notify("PORT: podejdź na 0,5 Mm, wynurz się i zatrzymaj (0).")

    def _map_key(self, symbol):
        if symbol == arcade.key.ESCAPE:
            self.map_active = False
        elif symbol == arcade.key.P:
            self._command("autopilot_toggle")
        elif symbol == arcade.key.G:
            self._command("engine_toggle")
        elif symbol == arcade.key.BACKSPACE:
            self.map_message = self._open_chart().remove_last_target()
        elif symbol == arcade.key.DELETE:
            self._clear_route()
        elif symbol == arcade.key.C:
            self._open_chart().center_on_ship()
        elif symbol in (arcade.key.PLUS, arcade.key.EQUAL, arcade.key.NUM_ADD):
            self._open_chart().zoom(1)
        elif symbol in (arcade.key.MINUS, arcade.key.NUM_SUBTRACT):
            self._open_chart().zoom(-1)

    def _open_chart(self):
        if self.chart is None:
            self.chart = ChartView(self.window, self.data, self.labels)
        return self.chart

    def _clear_route(self):
        self.data.campaign_state["navigation_route"] = []
        self.data.campaign_state["navigation_route_index"] = 0
        self.data.world_waypoint_port = None
        self.data.autopilot = False
        self.map_message = "Wyczyszczono trasę nawigacyjną."

    def _periscope_key(self, symbol):
        if symbol in (arcade.key.P, arcade.key.ESCAPE):
            self.periscope_active = False
            self.cursor_free = False
            self._notify("Powrót do wnętrza okrętu.")
        elif symbol == arcade.key.R:
            self.periscope_view.reset()
        elif symbol == arcade.key.T:
            contact = self._use_rangefinder()
            if contact:
                self.data.selected_target_id = contact["id"]
                self._say(f"CEL WYBRANY: {contact['id']}")
        elif symbol == arcade.key.U:
            self._command("tubes_arm")
        elif symbol == arcade.key.SPACE:
            self._command("torpedo_fire")

    def _use_rangefinder(self):
        """Pomiar w celowniku: namiar, odległość i typ trafiają do śledzenia kontaktów."""
        result = measure_range(self.data, self.periscope_view)
        if result is None:
            self._notify("DALMIERZ: naprowadź celownik na jednostkę.")
            return None
        contact, distance, identified = result
        self._notify(f"DALMIERZ: {contact['id']}, namiar {contact['bearing']:03.0f}°, odległość {distance:.1f} Mm, "
                     + (KIND_NAMES[contact['kind']] if identified else "typ nierozpoznany — zwiększ powiększenie"))
        return contact

    def _enter_periscope(self):
        station = self.interior_renderer.nearby_station()
        if station is None or station.key not in ("periscope", "combat_periscope"):
            self._notify("Podejdź do peryskopu bojowego w kiosku albo do kolumny w centrali.")
        elif self.data.interior_systems.get("periscope") != "PODNIESIONY":
            self._notify("Najpierw podnieś peryskop klawiszem F.")
        elif not can_use_periscope(self.data):
            self._notify("Peryskop wymaga zanurzenia nie większego niż 12 metrów.")
        elif self.renderer is None:
            self._notify("Widok optyczny niedostępny: renderer 3D nie działa.")
        else:
            self.periscope_view.reset()
            self.periscope_active = True
            self.cursor_free = False
            self.pressed_keys.clear()

    # Klawisze stanowisk: (rozkaz, wartość). A/D na sterze działają jako przytrzymanie.
    STATION_KEYS = {
        "navigation": {
            arcade.key.W: ("telegraph_step", 1), arcade.key.UP: ("telegraph_step", 1),
            arcade.key.S: ("telegraph_step", -1), arcade.key.DOWN: ("telegraph_step", -1),
            arcade.key.Q: ("depth_step", -1), arcade.key.E: ("depth_step", 1), arcade.key.Z: ("reverse_toggle", None),
            arcade.key.P: ("autopilot_toggle", None),
            arcade.key.KEY_0: ("telegraph", 0),
        },
        "ballast": {
            arcade.key.W: ("ballast_forward_step", 2),
            arcade.key.S: ("ballast_forward_step", -2),
            arcade.key.D: ("ballast_aft_step", 2),
            arcade.key.A: ("ballast_aft_step", -2),
            arcade.key.E: ("ballast_both_step", 2),
            arcade.key.Q: ("ballast_both_step", -2),
            arcade.key.R: ("ballast_quick_dive", None),
            arcade.key.B: ("ballast_emergency_blow", None),
            arcade.key.H: ("ballast_hold", None),
        },
        "engines": {
            arcade.key.G: ("engine_toggle", None), arcade.key.V: ("propulsion_toggle", None),
            arcade.key.W: ("telegraph_step", 1), arcade.key.S: ("telegraph_step", -1),
            arcade.key.KEY_0: ("telegraph", 0), arcade.key.Z: ("reverse_toggle", None),
        },
        "sonar": {
            arcade.key.H: ("sonar_toggle", None), arcade.key.J: ("sonar_ping", None),
            arcade.key.T: ("target_next", None),
        },
        "torpedoes": {
            arcade.key.R: ("torpedo_reload_forward", None), arcade.key.B: ("tubes_flood_forward", None),
            arcade.key.U: ("tubes_arm", None), arcade.key.T: ("target_next", None),
            arcade.key.SPACE: ("torpedo_fire_forward", None),
        },
        "torpedoes_aft": {
            arcade.key.R: ("torpedo_reload_aft", None), arcade.key.B: ("tubes_flood_aft", None),
            arcade.key.U: ("tubes_arm", None), arcade.key.T: ("target_next", None),
            arcade.key.SPACE: ("torpedo_fire_aft", None),
        },
        "radio": {arcade.key.G: ("radio_toggle", None)},
        "deck_gun": {
            arcade.key.A: ("gun_aim", -5.0), arcade.key.D: ("gun_aim", 5.0),
            arcade.key.W: ("gun_elevation", 2.0), arcade.key.S: ("gun_elevation", -2.0),
            arcade.key.SPACE: ("gun_fire", None), arcade.key.T: ("target_next", None),
        },
        "tower_helm": {
            arcade.key.W: ("telegraph_step", 1), arcade.key.S: ("telegraph_step", -1),
            arcade.key.Q: ("depth_step", -1), arcade.key.E: ("depth_step", 1),
            arcade.key.Z: ("reverse_toggle", None), arcade.key.P: ("autopilot_toggle", None),
            arcade.key.KEY_0: ("telegraph", 0),
        },
    }
    TURN_KEYS = (arcade.key.A, arcade.key.D, arcade.key.LEFT, arcade.key.RIGHT)
    WALK_KEYS = TURN_KEYS + (
        arcade.key.W, arcade.key.S, arcade.key.UP, arcade.key.DOWN,
        arcade.key.LSHIFT, arcade.key.RSHIFT,
    )

    def _interior_key(self, symbol):
        interior = self.interior_renderer
        if (interior.ladder_transition is not None or interior.hatch_exit_pending
                or interior.hatch_exit_remaining > 0.0 or interior.hatch_entry_pending
                or interior.hatch_entry_remaining > 0.0):
            return
        if interior.inventory_open:
            if symbol in (arcade.key.TAB, arcade.key.ESCAPE, arcade.key.F):
                interior.inventory_open = False
            elif symbol == arcade.key.KEY_1:
                self._command("use_medkit")
            elif symbol == arcade.key.KEY_2:
                self._command("use_repair_kit")
            elif symbol == arcade.key.KEY_3:
                self._command("equip_vis")
            elif symbol == arcade.key.KEY_4:
                self._command("reload_vis")
            return
        # Aktywne stanowisko ma pierwszeństwo: F zamyka pulpit, a nie
        # ponownie uruchamia interakcję z obiektem pod kursorem.
        if interior.active_station:
            if symbol in (arcade.key.ESCAPE, arcade.key.F):
                interior.leave_station()
                self.pressed_keys.clear()
            elif interior.active_station == "combat_periscope" and symbol == arcade.key.P:
                # Peryskop bojowy uruchamia widok optyczny z poziomu jego stanowiska.
                self._enter_periscope()
            elif interior.active_station in ("navigation", "tower_helm") and symbol in self.TURN_KEYS:
                self._steer_by_hand(symbol)
            elif symbol in self.STATION_KEYS[interior.active_station]:
                success = self._command(*self.STATION_KEYS[interior.active_station][symbol])
                if interior.active_station == "deck_gun" and symbol == arcade.key.SPACE and success:
                    interior.deck_gun_recoil = 0.24
            elif interior.active_station in ("navigation", "engines") and arcade.key.KEY_1 <= symbol <= arcade.key.KEY_4:
                self._command("telegraph", symbol - arcade.key.KEY_0)
            return
        if symbol == arcade.key.F:
            interior.interact()
            self.pressed_keys.clear()
            return
        if symbol in self.WALK_KEYS:
            self.pressed_keys.add(symbol)
        elif symbol in (arcade.key.ESCAPE, arcade.key.I):
            self._leave_interior("Widok zewnętrzny. I — powrót do wnętrza.")
        elif symbol == arcade.key.TAB:
            interior.inventory_open = True
            self.pressed_keys.clear()
        elif symbol == arcade.key.P:
            self._enter_periscope()
        elif symbol == arcade.key.O:
            interior.go_to("deck_hatch" if interior.mode == "deck" else "hatch")
        elif symbol == arcade.key.K and interior.mode == "deck":
            interior._say("Wejście do kiosku: podejdź do okrągłego włazu (O), otwórz go klawiszem F i zejdź po drabince.", 4.0)
        elif symbol == arcade.key.K and interior.level == 0:
            interior._say("Kiosk jest nad centralą. Podejdź do drabinki i naciśnij F, aby wejść.", 4.0)
        elif symbol == arcade.key.SPACE and interior.mode == "deck":
            if weapon_state(self.data).get("weapon"):
                self._command("fire_vis")
            else:
                interior._say("VIS nie jest dobyty. Otwórz TAB i wybierz 3 — DOBĄDŹ VIS.", 3.5)
        elif symbol == arcade.key.R:
            if interior.mode == "deck" and weapon_state(self.data).get("weapon"):
                self._command("reload_vis")
            else:
                interior.reset_camera()
        elif symbol in (arcade.key.G, arcade.key.V, arcade.key.H, arcade.key.J, arcade.key.T,
                        arcade.key.U, arcade.key.SPACE, arcade.key.Q, arcade.key.E) and interior.mode != "deck":
            interior._say("Tę czynność wykonasz przy odpowiednim stanowisku: podejdź i naciśnij F.", 3.0)

    def _leave_interior(self, text):
        interior = self.interior_renderer
        self.interior_active = False
        self.periscope_active = False
        self.cursor_free = False
        self.pressed_keys.clear()
        if interior:
            interior.active_station = None
            interior.inventory_open = False
            interior.path = []
        self._notify(text)

    def _enter_interior(self):
        if not self.interior_renderer:
            self.interior_error = self.interior_error or "Renderer wnętrza nie został uruchomiony."
            return False
        self.interior_active = True
        self.map_active = False
        self.cursor_free = False
        self.pressed_keys.clear()
        # Powrót z pokładu odbywa się przez kiosk, nie w miejscu starej kamery.
        self.interior_renderer.hatch_exit_remaining = 0.0
        self.interior_renderer.deck_entry_remaining = 0.0
        self.interior_renderer.set_mode("first")
        self.interior_renderer.level = 1
        self.interior_renderer.place_at("ladder_down", face=False)
        return True

    def _enter_tower(self):
        if self._enter_interior():
            self.interior_renderer._say("KIOSK — drabinka w dół prowadzi do centrali nawigacyjnej.", 5.0)

    def _handle_interior_request(self):
        interior = self.interior_renderer
        if not interior or not interior.request:
            return
        request, interior.request = interior.request, None
        if request == "map":
            self.map_active = True
            self.pressed_keys.clear()
        elif request == "deck":
            self.interior_active = True
            self.map_active = False
            self.periscope_active = False
            self.cursor_free = False
            self.pressed_keys.clear()
            self.interior_renderer._say(
                "POKŁAD — WASD: ruch, O: dojście do włazu, F: wejście/zejście, VIS: LPM lub SPACE, R: przeładuj.",
                7.0,
            )
        elif request.startswith("torpedo_reload_complete:"):
            side = request.split(":", 1)[1]
            command = "torpedo_reload_forward" if side == "bow" else "torpedo_reload_aft"
            success, message = execute(self.data, command)
            self._say(message)
        elif request == "enter_submarine":
            # Przejście po drabince ustawiło już pozycję wewnątrz kiosku.
            # Nie teleportuj gracza ponownie na drugi koniec drabinki.
            self.interior_active = True
            self.map_active = False
            self.periscope_active = False
            self.cursor_free = False
            self.pressed_keys.clear()
            self.interior_renderer.set_mode("first")
            self.interior_renderer.level = 1
            self.interior_renderer._say("Wróciłeś do kiosku. Drabinka prowadzi do centrali.", 4.0)

    EXTERIOR_KEYS = {
        arcade.key.G: ("engine_toggle", None), arcade.key.V: ("propulsion_toggle", None),
        arcade.key.H: ("sonar_toggle", None), arcade.key.J: ("sonar_ping", None),
        arcade.key.T: ("target_next", None), arcade.key.U: ("tubes_arm", None),
        arcade.key.SPACE: ("torpedo_fire", None), arcade.key.C: ("gun_fire", None),
        arcade.key.P: ("autopilot_toggle", None), arcade.key.Z: ("reverse_toggle", None),
        arcade.key.KEY_0: ("telegraph", 0),
        arcade.key.Q: ("depth_step", -1), arcade.key.E: ("depth_step", 1),
    }

    def _steer_by_hand(self, symbol):
        self.pressed_keys.add(symbol)
        if self.data.autopilot:
            self.data.autopilot = False
            self._say("AUTOPILOT WYŁĄCZONY — ster ręczny.")

    def _exterior_key(self, symbol):
        if symbol in self.TURN_KEYS:
            self._steer_by_hand(symbol)
        elif symbol == arcade.key.W:
            self._command("telegraph_step", 1)
        elif symbol == arcade.key.S:
            self._command("telegraph_step", -1)
        elif symbol in self.WALK_KEYS:
            self.pressed_keys.add(symbol)
        elif symbol in self.EXTERIOR_KEYS:
            self._command(*self.EXTERIOR_KEYS[symbol])
        elif arcade.key.KEY_1 <= symbol <= arcade.key.KEY_4:
            if not self._command("telegraph", symbol - arcade.key.KEY_0):
                self.engine_warning_timer = 3.0
        elif symbol == arcade.key.ESCAPE:
            self.window.show_view(PauseView(self))
        elif symbol == arcade.key.I:
            self._enter_interior()
        elif symbol == arcade.key.K:
            self._enter_tower()
        elif symbol == arcade.key.R and self.renderer:
            self.renderer.reset_camera()

    def _cheat_key(self, symbol):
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
            self._moor("Scapa Flow")
            self.data.depth = 0.0
            from ballast_model import reset_tanks
            reset_tanks(self.data)
            self.data.speed_level = 0
            self.data.autopilot = False
            self.data.interior_systems["engines"] = "ZATRZYMANE"
            self.data.campaign_state["navigation_route"] = []
            self.data.campaign_state["navigation_route_index"] = 0
            self._notify("CHEAT: przeniesiono okręt do Scapa Flow.")
        elif symbol == arcade.key.KEY_7:
            self.data.depth = 0.0
            from ballast_model import reset_tanks
            reset_tanks(self.data)
            self.data.speed_level = 0
            self.data.autopilot = False
            self._notify("CHEAT: awaryjne wynurzenie i zatrzymanie okrętu.")
        elif symbol == arcade.key.KEY_8:
            success, message = teleport_near_nearest_enemy(self.data, 75.0)
            self._notify("CHEAT: " + message)

    def on_key_release(self, symbol, modifiers):
        self.pressed_keys.discard(symbol)

    def on_mouse_release(self, x, y, button, modifiers):
        if self._drag_distance is not None:
            if self.map_active and self._drag_distance < 6 and button == arcade.MOUSE_BUTTON_LEFT:
                self.map_message = self._open_chart().add_waypoint(x, y)
            self._drag_distance = None
        if self._held_button is not None:
            self.pressed_keys.discard(self._held_button)
            self._held_button = None

    def on_mouse_press(self, x, y, button, modifiers):
        self.ui_pointer = (x, y)
        self._handle_click(x, y, button)
        self._handle_interior_request()
        self._sync_mouse()

    def _handle_click(self, x, y, button):
        if self.cheats_open:
            return
        interior = self.interior_renderer if self.interior_active and not self.periscope_active else None
        if interior and (interior.ladder_transition is not None or interior.hatch_exit_pending
                         or interior.hatch_entry_pending):
            return
        if button == arcade.MOUSE_BUTTON_RIGHT:
            if self.periscope_active and not self._overlay_open:
                self.cursor_free = not self.cursor_free
            elif interior and not self._overlay_open and not interior.active_station and not interior.inventory_open:
                self.cursor_free = not self.cursor_free
            return
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        if self.help_open:
            if 492 <= y <= 535:
                for index, left in enumerate((250, 515, 780)):
                    if left <= x <= left + 230:
                        self.help_tab = index
        elif self.map_active:
            # Punkt trasy powstaje przy puszczeniu przycisku, jeśli mapy nie przeciągnięto.
            self._drag_distance = 0.0 if ChartView.contains(x, y) else None
        elif self.periscope_active:
            if self.cursor_free:
                for command, (left, bottom, width, height) in self._periscope_control_buttons().items():
                    if left <= x <= left + width and bottom <= y <= bottom + height:
                        self._command(command)
                        return
            self._use_rangefinder()
        elif interior and interior.inventory_open:
            for command, left, bottom, width, height in self._inventory_buttons():
                if left <= x <= left + width and bottom <= y <= bottom + height:
                    self._command(command)
        elif interior and interior.active_station == "deck_gun":
            # Działo pokładowe ma pierwszeństwo przed bronią osobistą.
            return
        elif interior and interior.mode == "deck" and not self.cursor_free and weapon_state(self.data).get("weapon"):
            self._command("fire_vis")
        elif interior and interior.active_station:
            self._panel_click(x, y)
        elif interior and self.cursor_free:
            index = int((x - self.STATION_BAR[0]) // self.STATION_BAR[1])
            visible_stations = [item for item in interior.stations if item.level == interior.level]
            if 18 <= y <= 62 and 0 <= index < len(visible_stations):
                interior.go_to(visible_stations[index].key)
                self.cursor_free = False
        elif interior:
            interior.interact()

    # Pasek stanowisk: lewa krawędź i szerokość jednego przycisku.
    STATION_BAR = (20, 103)
    BAR_LABELS = {"navigation": "STER", "periscope": "PERYSKOP", "engines": "SILNIKI", "radio": "RADIO",
                  "torpedoes": "DZIOBOWE", "torpedoes_aft": "RUFOWE",
                  "mines": "MINY", "weapons": "MAGAZYN", "chart": "MAPA",
                  "sonar": "HYDROFONY", "ballast": "BALAST", "ladder_up": "KIOSK", "ladder_down": "CENTRALA", "hatch": "WŁAZ",
                  "deck_hatch": "ZEJŚCIE", "deck_gun": "DZIAŁO", "tower_helm": "STER KIOSKU", "combat_periscope": "PERYSKOP BOJOWY"}
    PANEL_BUTTONS = {
        "navigation": ((arcade.key.A, "A  LEWO"), (arcade.key.D, "D  PRAWO"), (arcade.key.W, "W  SZYBCIEJ"),
                       (arcade.key.S, "S  WOLNIEJ"), (arcade.key.Q, "Q  WYNURZ"), (arcade.key.E, "E  ZANURZ"),
                       (arcade.key.Z, "Z  WSTECZNY"), (arcade.key.P, "P  AUTO"), (arcade.key.M, "M  MAPA"),
                       (arcade.key.F, "F  ODEJDŹ")),
        "tower_helm": ((arcade.key.A, "A  LEWO"), (arcade.key.D, "D  PRAWO"), (arcade.key.W, "W  SZYBCIEJ"),
                       (arcade.key.S, "S  WOLNIEJ"), (arcade.key.Q, "Q  WYNURZ"), (arcade.key.E, "E  ZANURZ"),
                       (arcade.key.Z, "Z  WSTECZNY"), (arcade.key.P, "P  AUTO"), (arcade.key.F, "F  ODEJDŹ")),
        "ballast": ((arcade.key.W, "W  + DZIOB"), (arcade.key.S, "S  - DZIOB"),
                     (arcade.key.D, "D  + RUFA"), (arcade.key.A, "A  - RUFA"),
                     (arcade.key.E, "E  + OBA"), (arcade.key.Q, "Q  - OBA"),
                     (arcade.key.R, "R  SZYBKO"), (arcade.key.B, "B  PRZEDMUCH"),
                     (arcade.key.H, "H  STOP"), (arcade.key.F, "F  ODEJDŹ")),
        "engines": ((arcade.key.G, "G  START/STOP"), (arcade.key.V, "V  DIESEL/ELEKTR."), (arcade.key.W, "W  SZYBCIEJ"),
                    (arcade.key.S, "S  WOLNIEJ"), (arcade.key.Z, "Z  WSTECZNY"), (arcade.key.F, "F  ODEJDŹ")),
        "sonar": ((arcade.key.H, "H  NASŁUCH"), (arcade.key.J, "J  IMPULS"), (arcade.key.T, "T  NASTĘPNY CEL"),
                  (arcade.key.F, "F  ODEJDŹ")),
        "torpedoes": ((arcade.key.R, "R  ZAŁADUJ"), (arcade.key.B, "B  ZALEJ"),
                      (arcade.key.U, "U  UZBRÓJ"), (arcade.key.T, "T  CEL"),
                      (arcade.key.SPACE, "SPACJA  STRZAŁ"), (arcade.key.F, "F  ODEJDŹ")),
        "torpedoes_aft": ((arcade.key.R, "R  ZAŁADUJ"), (arcade.key.B, "B  ZALEJ"),
                          (arcade.key.U, "U  UZBRÓJ"), (arcade.key.T, "T  CEL"),
                          (arcade.key.SPACE, "SPACJA  RUFOWA"), (arcade.key.F, "F  ODEJDŹ")),
        "radio": ((arcade.key.G, "G  WŁĄCZ/WYŁĄCZ"), (arcade.key.F, "F  ODEJDŹ")),
        "deck_gun": ((arcade.key.A, "A  LEWO"), (arcade.key.D, "D  PRAWO"),
                     (arcade.key.W, "W  PODNIEŚ"), (arcade.key.S, "S  OPUŚĆ"),
                     (arcade.key.T, "T  CEL"), (arcade.key.SPACE, "STRZAŁ"),
                     (arcade.key.F, "F  ODEJDŹ")),
    }

    def _station_panel_geometry(self):
        """Karta stanowiska zakotwiczona przy jego położeniu w widoku 3D."""
        interior = self.interior_renderer
        anchor = interior.project_station(interior.active_station)
        if anchor is None:
            anchor = (WIDTH / 2, HEIGHT / 2)
        panel_width, panel_height = 540, 390
        # Panel trafia po przeciwnej stronie ekranu, żeby nie zasłaniać urządzenia.
        left = WIDTH - panel_width - 22 if anchor[0] < WIDTH / 2 else 22
        bottom = max(88, min(HEIGHT - panel_height - 82, anchor[1] - panel_height / 2))
        return left, bottom, panel_width, panel_height, anchor

    def _panel_buttons(self):
        """Klikane przyciski pulpitu umieszczone wewnątrz karty przy stanowisku."""
        buttons = self.PANEL_BUTTONS[self.interior_renderer.active_station]
        left, bottom, panel_width, _height, _anchor = self._station_panel_geometry()
        inner_left, gap = left + 16, 7
        available = panel_width - 32
        result = []
        for index, (symbol, label) in enumerate(buttons):
            row, column = divmod(index, 5)
            row_count = min(5, len(buttons) - row * 5)
            width = (available - gap * (row_count - 1)) / row_count
            x = inner_left + column * (width + gap)
            y = bottom + (62 if len(buttons) > 5 and row == 0 else 20)
            result.append((symbol, label, x, y, width, 34))
        return result

    def _panel_click(self, x, y):
        station = self.interior_renderer.active_station
        left, bottom, panel_width, _height, _anchor = self._station_panel_geometry()
        if station in ("torpedoes", "torpedoes_aft", "deck_gun", "sonar"):
            contacts = [item for item in self.data.sonar_contacts
                        if item.get("detected") and not item.get("sunk")]
            for index, contact in enumerate(contacts[:3]):
                row_y = bottom + 183 - index * 24
                if left + 14 <= x <= left + panel_width - 14 and row_y - 10 <= y <= row_y + 10:
                    self.data.selected_target_id = contact["id"]
                    self._notify(f"Wybrano cel: {contact['id']}.")
                    return
        for symbol, _label, button_left, button_bottom, width, height in self._panel_buttons():
            if button_left <= x <= button_left + width and button_bottom <= y <= button_bottom + height:
                self._handle_key(symbol)
                if symbol in self.pressed_keys:
                    self._held_button = symbol
                return

    def _draw_station_instrument(self, station, cx, cy):
        """Mały, animowany przyrząd właściwy dla stanowiska, wkomponowany w jego kartę."""
        data = self.data
        radius = 42
        muted = (105, 155, 160, 210)
        bright = (115, 225, 210, 245)
        arcade.draw_circle_outline(cx, cy, radius, muted, 2)
        arcade.draw_circle_outline(cx, cy, radius - 5, (65, 105, 115, 150), 1)
        if station in ("navigation", "tower_helm", "deck_gun"):
            for degree in range(0, 360, 30):
                angle = math.radians(degree)
                inner, outer = radius - (12 if degree % 90 == 0 else 7), radius - 2
                arcade.draw_line(cx + math.sin(angle) * inner, cy + math.cos(angle) * inner,
                                 cx + math.sin(angle) * outer, cy + math.cos(angle) * outer,
                                 muted, 1.5)
            if station in ("navigation", "tower_helm"):
                angle = math.radians(data.heading_degrees)
                value = f"{compass_degrees(data.heading_degrees):03.0f}°"
            else:
                angle = math.radians(data.gun_bearing_degrees)
                value = f"{data.gun_bearing_degrees:+.0f}°"
            tip_x, tip_y = cx + math.sin(angle) * (radius - 13), cy + math.cos(angle) * (radius - 13)
            arcade.draw_line(cx, cy, tip_x, tip_y, bright, 3)
            arcade.draw_circle_filled(cx, cy, 4, (230, 205, 145, 255))
            arcade.draw_text(value, cx, cy - radius - 15, bright, 9, anchor_x="center")
        elif station == "ballast":
            for offset, label, actual, target in (
                (-18, "D", data.ballast_forward, data.ballast_forward_target),
                (18, "R", data.ballast_aft, data.ballast_aft_target),
            ):
                x = cx + offset
                arcade.draw_lrbt_rectangle_filled(x - 7, x + 7, cy - 22, cy + 22, (35, 65, 72, 230))
                fill_top = cy - 22 + 44 * actual / 100.0
                arcade.draw_lrbt_rectangle_filled(x - 6, x + 6, cy - 22, fill_top, bright)
                target_y = cy - 22 + 44 * target / 100.0
                arcade.draw_line(x - 10, target_y, x + 10, target_y, (255, 190, 105, 255), 2)
                arcade.draw_text(label, x, cy - 39, muted, 9, anchor_x="center")
            arcade.draw_text(f"{data.trim_degrees:+.1f}°", cx, cy + 27, bright, 10, anchor_x="center")
        elif station == "engines":
            for degree in range(-130, 131, 26):
                angle = math.radians(degree)
                arcade.draw_line(cx + math.sin(angle) * (radius - 8), cy + math.cos(angle) * (radius - 8),
                                 cx + math.sin(angle) * (radius - 2), cy + math.cos(angle) * (radius - 2),
                                 muted, 1.5)
            angle = math.radians(-130 + 260 * self.speed_level / 4.0)
            arcade.draw_line(cx, cy, cx + math.sin(angle) * 30, cy + math.cos(angle) * 30,
                             (245, 145, 95, 255) if self.speed_level >= 4 else bright, 3)
            arcade.draw_circle_filled(cx, cy, 4, (230, 205, 145, 255))
            temperature = data.campaign_state.get("world", {}).get("engine_temperature", 25.0)
            arcade.draw_text(f"{temperature:.0f}°C", cx, cy - radius - 15,
                             (245, 135, 105, 255) if temperature > 90 else bright, 9, anchor_x="center")
        elif station == "sonar":
            sweep = self.scene_time * 0.9
            for scale in (0.32, 0.64, 0.96):
                arcade.draw_circle_outline(cx, cy, radius * scale, (55, 125, 135, 170), 1)
            arcade.draw_line(cx, cy, cx + math.sin(sweep) * (radius - 4),
                             cy + math.cos(sweep) * (radius - 4), bright, 2)
            for contact in data.sonar_contacts:
                if not contact.get("detected") or contact.get("sunk"):
                    continue
                bearing, distance = contact_bearing(data, contact)
                angle = math.radians(bearing)
                distance_scale = min(0.9, max(0.15, distance / 15.0))
                x = cx + math.sin(angle) * radius * distance_scale
                y = cy + math.cos(angle) * radius * distance_scale
                color = (245, 145, 105, 255) if contact["kind"] == "ESCORT" else bright
                arcade.draw_circle_filled(x, y, 3.5, color)
        elif station in ("torpedoes", "torpedoes_aft"):
            count = data.front_torpedo_launchers if station == "torpedoes" else data.back_torpedo_launchers
            armed = data.interior_systems.get("torpedoes") == "UZBROJONE"
            for index in range(max(1, count)):
                x = cx - (min(4, count) - 1) * 10 + index * 20
                color = (115, 225, 145, 255) if armed else (205, 165, 105, 255)
                draw_rounded_box(x - 5.5, cy - 24, 11, 48, color, 3)
                arcade.draw_line(x, cy + 10, x, cy + 17, (245, 238, 210, 220), 1)
            arcade.draw_text("UZBROJONE" if armed else "ZABEZPIECZONE",
                             cx, cy - radius - 15, bright if armed else muted, 9, anchor_x="center")
        elif station == "radio":
            pulse = 0.5 + 0.5 * math.sin(self.scene_time * 3.2)
            for scale in (0.30, 0.55, 0.80):
                arcade.draw_circle_outline(cx, cy, radius * scale * (0.94 + pulse * 0.06),
                                           (70, 155, 165, 105 + int(pulse * 90)), 1.5)
            color = bright if data.interior_systems.get("radio") == "WŁĄCZONE" else muted
            arcade.draw_circle_filled(cx, cy, 6, color)
            arcade.draw_text("TX / RX" if data.interior_systems.get("radio") == "WŁĄCZONE" else "OFF",
                             cx, cy - radius - 15, color, 9, anchor_x="center")

    def _notify(self, text):
        self.notice, self.notice_timer = text, 6.0

    def on_update(self, delta_time):
        delta_time = min(delta_time, 0.25)
        if mission_status(self.data) == "LOST":
            self.data.speed_level = 0
            self.data.autopilot = False
            self.data.interior_systems["engines"] = "ZATRZYMANE"
            self.window.show_view(MissionEndView(self.data, False))
            return
        self.scene_time += delta_time
        advance_personal_weapon_visual(self.data, delta_time)
        self.data.gun_flash = max(0.0, float(getattr(self.data, "gun_flash", 0.0)) - delta_time)
        self.engine_warning_timer = max(0.0, self.engine_warning_timer - delta_time)
        self.notice_timer = max(0.0, self.notice_timer - delta_time)
        if self.interior_active and self.interior_renderer:
            self.interior_renderer.update(delta_time, () if self._overlay_open or self.periscope_active
                                          else self.pressed_keys)
            if self.interior_renderer.request:
                self._handle_interior_request()
                self._sync_mouse()

        # Normalna symulacja używa krótkich kroków, by torpedy nie przeskakiwały celów.
        remaining = delta_time * self.time_scale
        while remaining > 1e-9:
            step = min(0.25, remaining)
            remaining -= step
            if self._advance_simulation_step(step):
                remaining = 0.0
        # Przewijanie czasu jest dostępne tylko przy zatrzymanym, bezpiecznym okręcie.
        # Większe kroki są dopuszczalne, bo nie ma wtedy aktywnego ruchu ani torped.
        if self.time_skip_remaining > 0 and self._skip_blocker():
            self.time_skip_remaining = 0.0
            self._notify("Przewijanie czasu przerwane.")
        skip_budget = min(self.time_skip_remaining, self.time_skip_steps_per_frame * 5.0)
        while skip_budget > 1e-9:
            step = min(5.0, skip_budget)
            skip_budget -= step
            self.time_skip_remaining = max(0.0, self.time_skip_remaining - step)
            if self._advance_simulation_step(step):
                self.time_skip_remaining = 0.0
                break
        messages = (self.data.last_system_warning, self.data.last_torpedo_message)
        for new, old in zip(messages, self._last_messages):
            if new and new != old:
                self._notify(new)
        self._last_messages = messages
        if self.renderer:
            self.renderer.update(delta_time)
        if self.periscope_active and not can_use_periscope(self.data):
            self.periscope_active = False
            self.cursor_free = False
            self._notify("Peryskop pod wodą — powrót do centrali.")
            self._sync_mouse()
        status = mission_status(self.data)
        if status != "ACTIVE":
            self.window.show_view(MissionEndView(self.data, status == "WON"))

    def _skip_blocker(self):
        """Powód, dla którego nie wolno przewijać czasu, albo None."""
        if self.speed_level != 0 or self.data.interior_systems.get("engines") != "ZATRZYMANE":
            return "Zatrzymaj silniki (G) przed przewijaniem czasu."
        if self.data.active_torpedoes or is_hunted(self.data):
            return "Przewijanie niemożliwe: bezpośrednie zagrożenie lub torpedy w biegu."
        if self.data.campaign_state.get("world", {}).get("air_alert", 0) > 0:
            return "Przewijanie niemożliwe: alarm lotniczy."
        return None

    def _queue_time_skip(self, hours):
        blocker = self._skip_blocker()
        if blocker:
            self._notify(blocker)
            return
        self.time_skip_remaining = min(24.0 * 3600.0, self.time_skip_remaining + float(hours) * 3600.0)
        self._notify(f"Przewijanie czasu: {self.time_skip_remaining / 3600:.0f} h. Zagrożenie lub uruchomienie silników je przerwie.")

    def _advance_simulation_step(self, step):
        """Jeden krok symulacji; zwraca True, gdy zdarzenie wymaga reakcji gracza."""
        hunted = is_hunted(self.data)
        air_alert = self.data.campaign_state.get("world", {}).get("air_alert", 0) > 0
        self._simulate(step)
        if self.data.hull_integrity <= 0 or self.data.flooding_percent >= 100:
            self.data.speed_level = 0
            self.data.autopilot = False
            self.data.interior_systems["engines"] = "ZATRZYMANE"
            return True
        danger = bool(self.data.combat_events)
        if not hunted and is_hunted(self.data):
            danger = True
            self._notify("WYKRYTO NAS! Zanurz się głębiej (E) i zwolnij (1).")
        if not air_alert and self.data.campaign_state["world"].get("air_alert", 0) > 0:
            danger = True
            self._notify("ALARM LOTNICZY! Zanurz okręt poniżej 2 m w ciągu 18 sekund.")
        for event in self.data.combat_events:
            if self.renderer:
                self.renderer.add_effect(event["kind"], event["x_nm"], event["y_nm"])
        # Każde zdarzenie jest obsłużone dokładnie raz, w kroku, w którym powstało.
        self.data.combat_events.clear()
        if danger:
            self.time_scale = 1
        return danger

    def _simulate(self, delta_time):
        self.data.game_minutes += delta_time / 60.0
        calendar_event = advance_campaign_calendar(self.data, delta_time)
        if calendar_event:
            log_event(self.data, calendar_event, "WYWIAD")
            self.map_message = calendar_event
            self._notify(calendar_event)
        advance_world(self.data, delta_time)
        advance_personal_weapon(self.data, delta_time)
        self.data.gun_cooldown = max(0.0, self.data.gun_cooldown - delta_time)
        advance_crew(self.data, delta_time)
        advance_side_mission(self.data, delta_time)
        advance_systems(self.data, delta_time)
        advance_sonar(self.data, delta_time)
        advance_enemies(self.data, delta_time)
        advance_torpedoes(self.data, delta_time)
        advance_minefields(self.data, delta_time)
        report = advance_radio(self.data, delta_time)
        if report:
            self._notify(report)
        for event in self.data.combat_events:
            log_combat_event(self.data, event)
        self._navigate(delta_time)
        self._port_check -= delta_time
        if self._port_check <= 0.0 and port_distance(self.data) > 1.0:
            # Wejście ręczne do innego portu czyni go portem bieżącym.
            self._port_check = 5.0
            port = nearby_port(self.data)
            if port:
                dock_at(self.data, port)
                self._notify(f"Wpłynięto do portu: {port}.")
        if port_distance(self.data) > PORT_RADIUS_NM and not self.data.campaign_state.get("has_left_port"):
            log_event(self.data, f"Okręt wyszedł w morze: {self.data.current_port or 'port'}.", "MISJA")
            self.data.campaign_state["has_left_port"] = True

    def _navigate(self, delta_time):
        turn_input = 0
        throttle_input = 0

        def proportional_turn(error):
            # Autopilot nie powinien wykonywać pełnego skrętu przy błędzie 1–2°.
            # Ułamkowe sterowanie usuwa oscylacje kursu i odchylenia od wąskich torów.
            turn_window = MAX_TURN_RATE_DEGREES * max(0.25, self.speed_level / 4.0) * max(0.0, delta_time)
            if turn_window <= 1e-9:
                return 0.0
            return max(-1.0, min(1.0, error / turn_window))
        route = self.data.campaign_state.get("navigation_route", [])
        route_index = int(self.data.campaign_state.get("navigation_route_index", 0))
        if self.data.autopilot and route and route_index < len(route):
            waypoint = route[route_index]
            target = float(waypoint["latitude"]), float(waypoint["longitude"])
            position = self.data.world_latitude, self.data.world_longitude
            distance, _ = distance_and_bearing(*position, *target)
            # Nie przełączaj punktu pośredniego z dużym wyprzedzeniem: skrót narożnika
            # może przeciąć brzeg, mimo że oba zaplanowane odcinki są żeglowne.
            if distance <= (0.12 if waypoint.get("via") else 0.18):
                self._waypoint_reached(route, route_index)
                return
            desired_heading = (rhumb_bearing(*position, *target) - 90.0) % 360.0
            if port_distance(self.data) < 2.0:
                # Przy porcie omijamy ląd i pirs, zamiast płynąć prosto w nabrzeże.
                if distance < 4.0:
                    goal = world_to_local(self.data, *target)
                else:
                    angle = math.radians(desired_heading)
                    goal = (self.data.position_x_nm + math.cos(angle) * 4.0,
                            self.data.position_y_nm - math.sin(angle) * 4.0)
                goal_x, goal_y = autopilot_goal(self.data, goal)
                desired_heading = math.degrees(math.atan2(self.data.position_y_nm - goal_y,
                                                          goal_x - self.data.position_x_nm)) % 360.0
            error = (desired_heading - self.data.heading_degrees + 180.0) % 360.0 - 180.0
            turn_input = proportional_turn(error)
            throttle_input = 1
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
                turn_input = proportional_turn(error)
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

        if self.data.autopilot:
            turn_input = max(-1.0, min(1.0, float(turn_input)))
        else:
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

    def _moor(self, port):
        """Stawia okręt przy pirsie, dziobem do wyjścia z portu."""
        dock_at(self.data, port)
        self.data.position_x_nm = self.data.position_y_nm = self.data.heading_degrees = 0.0
        self.data.world_latitude, self.data.world_longitude = port_position(port)

    def _waypoint_reached(self, route, index):
        waypoint = route[index]
        name = waypoint.get("name", "Punkt nawigacyjny")
        self.data.campaign_state["navigation_route_index"] = index + 1
        if not waypoint.get("via"):
            self._say(f"OSIĄGNIĘTO PUNKT: {name}.")
            log_event(self.data, f"Osiągnięto punkt trasy: {name}.", "NAWIGACJA")
        if index + 1 < len(route):
            return
        self._clear_route()
        self.data.speed_level = 0
        self.data.interior_systems["engines"] = "ZATRZYMANE"
        if name in PORTS and self.data.depth <= 1.0:
            self._moor(name)
            self._say(f"ZACUMOWANO W PORCIE: {name}.")
            log_event(self.data, f"Zacumowano w porcie: {name}.", "NAWIGACJA")

    def draw_tactical_map(self):
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (5, 17, 26, 255))
        chart, data, add = self._open_chart(), self.data, self.labels.add
        chart.draw()
        date = ensure_campaign_calendar(data).strftime("%d.%m.%Y")
        clock = clock_minutes(data)
        add(f"MAPA NAWIGACYJNA   {date}  {int(clock // 60) % 24:02d}:{int(clock % 60):02d}", 24, 688,
            UI_COLORS["text"], 18, bold=True, key="map-title")
        add(f"{data.boat}   {format_position(data.world_latitude, data.world_longitude)}   |   "
            f"port: {data.current_port or 'morze'}   |   {self.max_speed * self.speed_level / 4:.1f} w.   |   "
            f"kurs {compass_degrees(data.heading_degrees):03.0f}°   |   zanurzenie {data.depth:.0f} m   |   czas x{self.time_scale}",
            24, 660, UI_COLORS["muted"], 12, key="map-ship")
        add(f"AUTOPILOT: {'WŁĄCZONY' if data.autopilot else 'WYŁĄCZONY'}", 1256, 690,
            (150, 230, 170, 255) if data.autopilot else UI_COLORS["muted"], 13, anchor_x="right", bold=True, key="map-auto")
        for index, (label, color) in enumerate((("alianci", "ALLIED"), ("Oś", "AXIS"), ("ZSRR", "SOVIET"), ("neutralne", "NEUTRAL"))):
            x = 940 + index * 82
            arcade.draw_circle_filled(x, 665, 4, FACTION_COLORS[color])
            add(label, x + 8, 660, UI_COLORS["muted"], 11, key=("legend", index))
        route = data.campaign_state.get("navigation_route", [])
        index = int(data.campaign_state.get("navigation_route_index", 0))
        if route and index < len(route):
            point = route[index]
            here, there = (data.world_latitude, data.world_longitude), (point["latitude"], point["longitude"])
            total, speed = chart.remaining_nm(), self.max_speed * self.speed_level / 4.0
            hours = total / speed if speed > 0.1 else None
            eta = "— (okręt stoi)" if hours is None else f"{int(hours // 24)} d {int(hours % 24)} h" if hours >= 24 else f"{hours:.1f} h"
            goal = next(item["name"] for item in reversed(route) if not item.get("via"))
            info = (f"CEL: {goal}   |   POZOSTAŁO: {total:.1f} Mm   |   ETA: {eta}   |   NASTĘPNY PUNKT: "
                    f"{distance_and_bearing(*here, *there)[0]:.1f} Mm, namiar {rhumb_bearing(*here, *there):03.0f}°")
        else:
            info = "Kliknij morze lub port, aby wyznaczyć trasę. Odcinki automatycznie omijają ląd."
        add(info, WIDTH // 2, 78, (255, 220, 145, 255), 13, anchor_x="center", key="map-route")
        message, size = fit_text(self.map_message, 12, 1200)
        add(message, WIDTH // 2, 54, UI_COLORS["text"], size, anchor_x="center", key="map-message")
        add("LPM — punkt   |   przeciąganie — przesuw   |   kółko, +/− — skala   |   C — okręt   |   G — silniki   |   P — autopilot   |   "
            "BACKSPACE — cofnij   |   DELETE — wyczyść   |   M — powrót", WIDTH // 2, 28, UI_COLORS["muted"], 10,
            anchor_x="center", key="map-help")
        self.labels.draw()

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
        add = self.overlay.add
        add("MENU CHEATÓW  |  TRYB TESTOWY", WIDTH // 2, 515, (255, 215, 125, 255), 22, anchor_x="center", bold=True)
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
            add(label, 365, 465 - index * 33, UI_COLORS["text"], 14)
        add("F2 lub ESC — zamknij menu", WIDTH // 2, 190, UI_COLORS["muted"], 12, anchor_x="center")

    def _periscope_mask(self):
        """Czarna przesłona wokół okrągłego pola widzenia; budowana raz."""
        key = (self.window, "periscope-mask")
        if key not in _box_cache:
            cx, cy, radius, black = WIDTH / 2, HEIGHT / 2, 318, (4, 6, 8, 255)
            points = []
            for step in range(96):
                corners = []
                for angle in (math.tau * step / 96, math.tau * (step + 1) / 96):
                    direction = math.cos(angle), math.sin(angle)
                    corners.append(((cx + direction[0] * radius, cy + direction[1] * radius),
                                    (cx + direction[0] * 900, cy + direction[1] * 900)))
                (a, b), (c, d) = corners
                points += [a, b, d, a, d, c]
            shape = shape_list.ShapeElementList()
            shape.append(shape_list.create_triangles_filled_with_colors(points, [black] * len(points)))
            _box_cache[key] = shape
        return _box_cache[key]

    def _periscope_control_buttons(self):
        """Pozycje klikalnych przycisków; dostępne po zwolnieniu kursora PPM."""
        width, height, gap, bottom = 164, 38, 9, 24
        right = WIDTH - 24
        fire = (right - width, bottom, width, height)
        arm = (fire[0] - gap - width, bottom, width, height)
        return {"tubes_arm": arm, "torpedo_fire": fire}

    def draw_periscope_overlay(self):
        """Okular: przesłona, ruchoma skala namiaru, celownik i ostatni pomiar."""
        cx, cy = WIDTH // 2, HEIGHT // 2
        view, data, add = self.periscope_view, self.data, self.labels.add
        line = (225, 225, 205, 230)
        bearing = compass_bearing(data.heading_degrees, view.yaw_degrees)
        focal = cy / math.tan(math.radians(view.fov_degrees) / 2)
        # Skala przesuwa się razem z obrazem: kreska wskazuje prawdziwy namiar.
        step = 1 if view.fov_degrees < 10 else 2
        ticks = []
        for index, degrees in enumerate(range(math.ceil((bearing - 20) / step) * step, int(bearing + 20) + 1, step)):
            x = cx + focal * math.tan(math.radians(degrees - bearing))
            if abs(x - cx) > 235:
                continue
            major = degrees % (5 * step) == 0
            ticks += [(x, 150), (x, 168 if major else 159)]
            if major:
                add(f"{degrees % 360:03d}", x, 132, line, 10, anchor_x="center", key=("tick", degrees % 360))
        ticks += [(cx - 72, cy), (cx - 14, cy), (cx + 14, cy), (cx + 72, cy),
                  (cx, cy - 72), (cx, cy - 14), (cx, cy + 14), (cx, cy + 72), (cx, 150), (cx, 178)]
        arcade.draw_lines(ticks, line, 1.5)
        for contact in data.sonar_contacts:
            if "range_nm" not in contact or contact.get("sunk") or not contact.get("detected"):
                continue
            point = self.renderer.project(contact["x_nm"], contact["y_nm"], 3.0)
            if point and math.hypot(point[0] - cx, point[1] - cy) < 290:
                color = contact_color(contact, contact["id"] == data.selected_target_id)
                add(f"{contact['id']}  {contact['range_nm']:.1f} Mm", point[0], point[1] + 8, color, 11,
                    anchor_x="center", key=("seen", contact["id"]))
        self._periscope_mask().draw()
        arcade.draw_circle_outline(cx, cy, 318, (110, 120, 112, 255), 3, num_segments=96)
        add(f"NAMIAR {bearing:05.1f}°   (względny {view.yaw_degrees:+.0f}°)", 24, 680, UI_COLORS["text"], 13, bold=True, key="p-bearing")
        add(f"POWIĘKSZENIE {MAX_FOV_DEGREES / view.fov_degrees:.1f}x", 24, 656, UI_COLORS["muted"], 12, key="p-zoom")
        add(f"KURS OKRĘTU {compass_degrees(data.heading_degrees):03.0f}°", 24, 634, UI_COLORS["muted"], 12, key="p-course")
        add(f"ZANURZENIE {data.depth:.0f} m / 12 m", 24, 612, UI_COLORS["muted"], 12, key="p-depth")
        armed = data.interior_systems.get("torpedoes") == "UZBROJONE"
        add(f"WYRZUTNIE: {'UZBROJONE' if armed else 'ZABEZPIECZONE'}", 1256, 680,
            UI_COLORS["text"], 12, anchor_x="right", key="p-tubes")
        add(f"TORPEDY: {data.torpedos_in_magazine}/{data.max_torpedo_in_magazine}",
            1256, 656, UI_COLORS["muted"], 12, anchor_x="right", key="p-ammo")
        add(f"CEL: {data.selected_target_id or 'brak'}", 1256, 632, UI_COLORS["muted"], 12, anchor_x="right", key="p-target")
        for index, hint in enumerate(("Mysz — obrót; PPM — pokaż kursor / obrót",
                                      "Kółko — zoom; LPM — dalmierz", "T — wybierz cel",
                                      "U — uzbrój; SPACJA — torpeda (bez celu: prosto)",
                                      "Przyciski ekranowe — po zwolnieniu kursora PPM",
                                      "P / ESC — powrót")):
            add(hint, 24, 160 - index * 21, UI_COLORS["muted"], 11, key=("p-hint", index))

        for command, (left, bottom, width, height) in self._periscope_control_buttons().items():
            if command == "tubes_arm":
                label = "ZABEZPIECZ WYRZUTNIE" if armed else "UZBRÓJ WYRZUTNIE"
                enabled = data.torpedos_in_magazine > 0 or armed
            else:
                label = "ODPAL TORPEDĘ"
                enabled = armed and data.torpedos_in_magazine > 0
            hovered = (self.cursor_free and left <= self.ui_pointer[0] <= left + width
                       and bottom <= self.ui_pointer[1] <= bottom + height)
            fill = UI_COLORS["hover"] if hovered else (UI_COLORS["button"] if enabled else (28, 39, 47, 235))
            draw_rounded_box(left, bottom, width, height, fill, 8)
            if hovered:
                pulse = (math.sin(self.scene_time * 7.0) + 1.0) * 0.5
                arcade.draw_lrbt_rectangle_outline(
                    left - 1, left + width + 1, bottom - 1, bottom + height + 1,
                    (100, 225, 220, int(110 + pulse * 140)), 2
                )
                sweep = (self.scene_time * 95.0) % width
                arcade.draw_line(left + sweep, bottom + height - 2,
                                 min(left + width, left + sweep + 18),
                                 bottom + height - 2, (220, 250, 238, 220), 2)
            fitted, font = fit_text(label, 10, width - 10, bold=True)
            text_color = UI_COLORS["text"] if enabled else UI_COLORS["muted"]
            add(fitted, left + width / 2, bottom + 12, text_color, font,
                anchor_x="center", bold=True, key=("periscope-button", command))
        self._draw_alerts(560)
        if self.notice_timer > 0:
            text, size = fit_text(self.notice, 13, 900)
            add(text, cx, 20, (255, 220, 145, 255), size, anchor_x="center", bold=True, key="p-notice")
        self.labels.draw()

    def _render_sea(self, periscope=False, deck_camera=None):
        """Scena 3D świata: kamera zewnętrzna, peryskop lub perspektywa z pokładu."""
        world = self.data.campaign_state.get("world", {})
        optics = {}
        if periscope:
            optics = {"periscope": True, "periscope_yaw": self.periscope_view.yaw_degrees,
                      "periscope_pitch": self.periscope_view.pitch_degrees,
                      "periscope_fov": self.periscope_view.fov_degrees}
        self.renderer.draw(
            self.data.depth,
            position=(self.data.position_x_nm, self.data.position_y_nm),
            heading=self.data.heading_degrees,
            contacts=self.data.sonar_contacts,
            torpedoes=self.data.active_torpedoes,
            aircraft=world.get("aircraft_patrols", ()),
            moving=self.data.speed_level > 0,
            weather=world.get("weather", "clear"),
            daylight=world.get("daylight", 1.0),
            visibility_nm=world.get("visibility_nm", 18.0),
            sea_state=world.get("sea_state", 1),
            deck_camera=deck_camera,
            gun_bearing_degrees=self.data.gun_bearing_degrees,
            gun_elevation_degrees=self.data.gun_elevation_degrees,
            gun_flash=getattr(self.data, "gun_flash", 0.0),
            **optics,
        )

    def on_draw(self):
        self.clear()
        if self.map_active:
            self.draw_tactical_map()
        elif self.periscope_active and self.renderer:
            self._draw_periscope()
        elif self.interior_active and self.interior_renderer:
            self._draw_interior()
        else:
            self._draw_exterior()
        if self.journal_open:
            self.draw_journal()
        if self.cheats_open:
            self.draw_cheats_overlay()
        if self.help_open:
            self.draw_help_overlay()
        self.overlay.draw()

    def _draw_periscope(self):
        try:
            self._render_sea(periscope=True)
        except Exception as error:
            print(f"Błąd widoku peryskopu: {error}")
            self.periscope_active = False
            self.cursor_free = False
            self._sync_mouse()
            self._notify("Błąd widoku peryskopu — wrócono do wnętrza.")
            return
        self.draw_periscope_overlay()

    def _draw_interior(self):
        try:
            if self.interior_renderer.mode == "deck":
                # Na pokładzie renderujemy ten sam świat i model okrętu co z zewnątrz,
                # ale z kamery umieszczonej na pokładzie w perspektywie pierwszej osoby.
                interior = self.interior_renderer
                self._render_sea(deck_camera={
                    "position": tuple(interior.position),
                    "yaw": interior.yaw,
                    "pitch": interior.pitch,
                    "running": interior.is_running,
                    "gun_recoil": self.data.gun_flash,
                })
            else:
                self.interior_renderer.draw()
        except Exception as error:
            print(f"Błąd renderowania wnętrza 3D: {error}")
            self.interior_active = False
            self.interior_renderer = None
            self.interior_error = str(error)
            self._sync_mouse()
            self._draw_exterior()
            return
        self.draw_interior_hud()

    def _draw_exterior(self):
        if self.renderer:
            try:
                self._render_sea()
            except Exception as error:
                print(f"Błąd renderowania zewnętrznego 3D: {error}")
                self.renderer_error = str(error)
                self.renderer = None
        if not self.renderer:
            self.draw_stylized_3d_scene()
            self.labels.add("3D niedostępne — uruchomiono tryb zgodności", WIDTH // 2, 600,
                            (255, 205, 120, 255), 13, anchor_x="center")
        if self.interior_error:
            self.labels.add(f"Wnętrze 3D niedostępne: {self.interior_error[:110]}", WIDTH // 2, 580,
                            (255, 190, 120, 255), 11, anchor_x="center")

        world = self.data.campaign_state.get("world", {})
        weather = world.get("weather", "clear")
        if weather in ("rain", "storm") and self.data.depth <= 1.0:
            count, alpha = (34, 90) if weather == "rain" else (58, 145)
            drops = []
            for index in range(count):
                # Różne długości dróg rozbijają krople na całym ekranie.
                x = (index * 197 + int(self.scene_time * 115)) % WIDTH
                y = (index * 311 - int(self.scene_time * (240 + index % 5 * 30))) % HEIGHT
                drops += [(x, y), (x - 8, y - 18)]
            arcade.draw_lines(drops, (175, 205, 220, alpha), 1)
        self.draw_contact_markers()
        self.draw_hud()

    def draw_journal(self):
        world = self.data.campaign_state.get("world", {})
        journal = world.get("journal", [])
        draw_panel(250, 145, 780, 430)
        add = self.overlay.add
        add("DZIENNIK POKŁADOWY  |  L: ZAMKNIJ", 280, 540, UI_COLORS["text"], 18, bold=True)
        if not journal:
            add("Brak wpisów w dzienniku.", 280, 500, UI_COLORS["muted"], 13)
        for index, entry in enumerate(reversed(journal[-12:])):
            minute = float(entry.get("minute", 0))
            stamp = entry.get("stamp") or f"{int(minute // 60):02d}:{int(minute % 60):02d}"
            text, size = fit_text(f"{stamp}  [{entry.get('category', 'INFO')}]  {entry.get('message', '')}", 11, 720)
            add(text, 280, 505 - index * 26, UI_COLORS["muted"], size, key=("journal", index))
        report = world_report(self.data)
        add(f"Patrole lotnicze: wykryły okręt {report['air_patrols_detected']} | "
            f"ominęły {report['air_patrols_evaded']} | Zdarzenia: {report['events']}",
            280, 165, UI_COLORS["text"], 11)

    def _panel_rows(self, station):
        """Bieżące wskazania pulpitu: wyłącznie stan symulacji, bez atrap."""
        data = self.data
        systems = data.interior_systems
        reverse = bool(data.reverse_gear)
        direction = "WSTECZNY" if reverse else "NAPRZÓD"
        speed_factor = 0.35 if reverse else 1.0
        speed = f"{self.max_speed * self.speed_level / 4 * speed_factor:.1f} w."
        if station == "navigation":
            return (f"KURS {compass_degrees(data.heading_degrees):05.1f}°   |   PRĘDKOŚĆ {speed} (telegraf {self.speed_level}/4)   |   "
                    f"ZANURZENIE {data.depth:.0f} m, zadane {data.ballast_level * 2:.0f} m",
                    f"TRYM {data.trim_degrees:+.1f}° (dziób {data.ballast_forward:.0f}/{data.ballast_forward_target:.0f}% / "
                    f"rufa {data.ballast_aft:.0f}/{data.ballast_aft_target:.0f}%)   |   "
                    f"BIEG: {direction}   |   SILNIKI: {systems['engines']}   |   "
                    f"AUTOPILOT: {'WŁĄCZONY' if data.autopilot else 'WYŁĄCZONY'}")
        if station == "ballast":
            return (
                f"DZIOB — {data.ballast_forward:.1f}% / CEL {data.ballast_forward_target:.1f}%",
                f"RUFA — {data.ballast_aft:.1f}% / CEL {data.ballast_aft_target:.1f}%",
                f"TRYM {data.trim_degrees:+.1f}° / CEL {data.target_trim_degrees:+.1f}°   |   "
                f"GŁĘBOKOŚĆ DZIOBU/RUFY {data.bow_depth_m:.1f}/{data.stern_depth_m:.1f} m",
                f"POWIETRZE SPRĘŻONE {data.compressed_air_percent:.1f}%   |   "
                f"AKUMULATORY {data.battery_percent:.1f}%   |   "
                f"HYDRAULIKA {data.campaign_state.get('maintenance', {}).get('Hydraulika', 100.0):.0f}%   |   "
                f"TRYB: {'PRZEDMUCH AWARYJNY' if data.ballast_emergency_blow else 'SZYBKIE ZANURZENIE' if data.ballast_fast_dive else 'NORMALNY'}",
            )
        if station == "engines":
            maintenance = data.campaign_state.get("maintenance", {})
            temperature = data.campaign_state.get("world", {}).get("engine_temperature", 25.0)
            return (f"SILNIKI: {systems['engines']}   |   NAPĘD: {'ELEKTRYCZNY' if data.electric_motor or data.depth > 1 else 'DIESEL'}"
                    f"   |   BIEG {direction}   |   TELEGRAF {self.speed_level}/4 ({speed})"
                    f"   |   TEMPERATURA {temperature:.0f}°C",
                    f"PALIWO {data.fuel_percent:.0f}%   |   AKUMULATORY {data.battery_percent:.0f}%   |   STAN: diesle "
                    f"{maintenance.get('Silniki diesla', 100):.0f}%, elektryczne {maintenance.get('Silniki elektryczne', 100):.0f}%")
        if station == "sonar":
            contacts = [item for item in data.sonar_contacts if item.get("detected") and not item.get("sunk")]
            heard = "   |   ".join(self._contact_line(item) for item in contacts[:4]) or "brak kontaktów"
            return (f"NASŁUCH: {'WŁĄCZONY' if data.sonar_mode == 'PASSIVE' else 'WYŁĄCZONY'}   |   "
                    f"IMPULS: {'W TOKU' if data.active_ping_timer > 0 else 'GOTOWY'}   |   CEL: {data.selected_target_id or 'brak'}",
                    heard)
        if station in ("torpedoes", "torpedoes_aft"):
            aft = station == "torpedoes_aft"
            launcher_name = "RUFOWE" if aft else "DZIOBOWE"
            launcher_count = data.back_torpedo_launchers if aft else data.front_torpedo_launchers
            target = next((item for item in data.sonar_contacts
                            if item.get("id") == data.selected_target_id
                            and item.get("detected") and not item.get("sunk", False)), None)
            aim = (f"BRAK BLOKADY — STRZAŁ NA WPROST: "
                   f"{compass_degrees((data.heading_degrees + (180 if aft else 0)) % 360):03.0f}°")
            if target:
                aim = self._contact_line(target)
                solution = intercept_solution(data, target)
                if solution:
                    relative = (solution[0] - data.heading_degrees + 180.0) % 360.0 - 180.0
                    aim += f"   |   KURS TORPEDY {compass_degrees(solution[0]):03.0f}°   |   WZGLĘDEM OKRĘTU {relative:+.0f}°"
                    aim += "   |   SEKTOR OK" if (abs(relative) >= 110 if aft else abs(relative) <= 70) else "   |   CEL POZA SEKTOREM"
            armed = systems.get("torpedoes", "ZABEZPIECZONE")
            from torpedo_system import tube_status
            tubes = tube_status(data)
            side = "stern" if aft else "bow"
            loaded = tubes[f"{side}_loaded"]
            flooded = tubes[f"{side}_flooded"]
            return (
                f"WYRZUTNIE {launcher_name}: {launcher_count}   |   STAN: {armed}   |   "
                f"ZAŁADOWANE: {loaded}/{launcher_count}   |   ZALANE: {flooded}   |   ZAPAS: {tubes['reserve']}",
                aim,
                f"R — ręcznie załaduj torpedę   |   B — zalej wyrzutnie   |   U — uzbrój   |   SPACJA — odpal",
            )
        if station == "deck_gun":
            target = next((item for item in data.sonar_contacts if item.get("id") == data.selected_target_id), None)
            bearing_text = "brak celu"
            if target:
                dx = float(target["x_nm"]) - data.position_x_nm
                dy = float(target["y_nm"]) - data.position_y_nm
                target_bearing = math.degrees(math.atan2(-dy, dx)) % 360.0
                relative = (target_bearing - data.heading_degrees + 180.0) % 360.0 - 180.0
                error = (relative - data.gun_bearing_degrees + 180.0) % 360.0 - 180.0
                bearing_text = f"{self._contact_line(target)}   |   POPRAWKA CELOWANIA {error:+.1f}°"
            return (
                f"AMUNICJA {data.gun_ammo}   |   PRZEŁADOWANIE {data.gun_cooldown:.1f} s   |   "
                f"OBRÓT {data.gun_bearing_degrees:+.0f}°   |   PODNIESIENIE {data.gun_elevation_degrees:.0f}°",
                bearing_text,
                "A/D — obrót co 5°   |   W/S — podniesienie lufy   |   T — cel   |   SPACJA — strzał",
            )
        reports = data.campaign_state.get("intel_reports", [])
        return (f"RADIOSTACJA: {systems['radio']}   |   antena działa do 12 m zanurzenia",
                reports[-1]["text"] if reports else "Brak meldunków wywiadu.")

    def _contact_line(self, contact):
        bearing, distance = contact_bearing(self.data, contact)
        return f"{contact['id']} {contact_kind(contact)} {bearing:03.0f}° {distance:.1f} Mm"

    def draw_interior_hud(self):
        interior, data = self.interior_renderer, self.data
        add, text, muted, gold = self.labels.add, UI_COLORS["text"], UI_COLORS["muted"], (255, 220, 145, 255)
        if interior.mode == "deck":
            weather = data.campaign_state.get("world", {}).get("weather", "clear")
            if weather in ("rain", "storm"):
                count = 34 if weather == "rain" else 58
                streaks = []
                for index in range(count):
                    x = (index * 197 + int(self.scene_time * 115)) % WIDTH
                    y = (index * 311 - int(self.scene_time * (240 + index % 5 * 30))) % HEIGHT
                    streaks.extend(((x, y), (x - 7, y - 16)))
                arcade.draw_lines(streaks, (175, 205, 215, 105 if weather == "rain" else 165), 1.2)
        draw_panel(20, 652, 640, 54)
        add(interior._room_name(), 38, 682, text, 14, bold=True)
        direction_label = " — BIEG WSTECZNY" if data.reverse_gear else ""
        speed_factor = 0.35 if data.reverse_gear else 1.0
        add(f"{self.max_speed * self.speed_level / 4 * speed_factor:.1f} w.{direction_label}   "
            f"KURS {compass_degrees(data.heading_degrees):03.0f}°   "
            f"{data.depth:.0f} m   KADŁUB {data.hull_integrity:.0f}%   ZALANIE {data.flooding_percent:.0f}%   "
            f"TLEN {data.oxygen_percent:.0f}%   CZAS x{self.time_scale}", 38, 662, muted, 11)
        if interior.mode == "first":
            x_position = interior.position[0]
            current_section = next((item for item in COMPARTMENTS if item[2] <= x_position < item[3]),
                                   COMPARTMENTS[-1])
            section = next(item for item in damage_summary(data) if item["key"] == current_section[0])
            draw_panel(674, 652, 590, 54)
            add("USZKODZENIA PRZEDZIAŁU", 692, 682, gold, 10, bold=True)
            add(f"{section['label']}  |  POSZYCIE {section['integrity']:.0f}%  |  WODA {section['flooding']:.0f}%",
                692, 662, muted, 10)
        self._draw_alerts(590)
        station = interior.nearby_station() if interior.mode in ("first", "deck") else None
        if interior.active_station == "deck_gun":
            draw_panel(20, 82, 650, 66)
            add("DZIAŁO POKŁADOWE — OBSŁUGA BEZ MENU", 38, 122, gold, 12, bold=True)
            add("A/D — obrót   W/S — elewacja   T — cel   SPACJA — strzał   F — odejdź",
                38, 98, muted, 11)
        elif interior.active_station:
            left, bottom, panel_width, panel_height, anchor = self._station_panel_geometry()
            right, top = left + panel_width, bottom + panel_height
            # Łącznik prowadzi wzrok z urządzenia do jego aktywnego pulpitu.
            anchor_edge_x = left if anchor[0] < left else right
            anchor_edge_y = max(bottom + 18, min(top - 18, anchor[1]))
            arcade.draw_line(anchor[0], anchor[1], anchor_edge_x, anchor_edge_y,
                             (90, 195, 190, 185), 2)
            arcade.draw_circle_outline(anchor[0], anchor[1], 10 + math.sin(self.scene_time * 4.0) * 2,
                                       (110, 225, 210, 210), 2)
            draw_rounded_box(left, bottom, panel_width, panel_height, (5, 20, 33, 238), 14)
            pulse = (math.sin(self.scene_time * 3.5) + 1.0) * 0.5
            arcade.draw_lrbt_rectangle_outline(left, right, bottom, top,
                                               (65, 155, 160, int(125 + pulse * 90)), 2)
            title = next(item.name for item in interior.stations if item.key == interior.active_station)
            add("PULPIT W ŚWIECIE GRY", left + 18, top - 27, (115, 205, 198, 255), 10,
                bold=True, key="panel-kicker")
            add(title, left + 18, top - 58, gold, 20, bold=True, key="panel-title")
            arcade.draw_line(left + 16, top - 77, right - 16, top - 77, (75, 125, 135, 180), 1)
            self._draw_station_instrument(interior.active_station, right - 68, top - 137)
            rows = visible_status_rows(
                interior.active_station, self._panel_rows(interior.active_station)
            )
            for index, row in enumerate(rows):
                fitted, size = fit_text(row, 13 if index == 0 else 11, panel_width - 142)
                add(fitted, left + 18, status_row_y(top, index),
                    text if index == 0 else muted, size, key=("panel-row", index))

            if interior.active_station in ("torpedoes", "torpedoes_aft", "deck_gun", "sonar"):
                contacts = [item for item in data.sonar_contacts
                            if item.get("detected") and not item.get("sunk")]
                add("KONTAKTY — KLIKNIJ, ABY WYBRAĆ CEL", left + 18, bottom + 208,
                    gold, 10, bold=True, key="panel-contacts-title")
                if not contacts:
                    add("Brak wykrytych kontaktów", left + 18, bottom + 181, muted, 10,
                        key="panel-no-contacts")
                for index, contact in enumerate(contacts[:3]):
                    selected = contact.get("id") == data.selected_target_id
                    line = ("▶ " if selected else "  ") + self._contact_line(contact)
                    row_y = bottom + 183 - index * 24
                    row_hover = (left + 14 <= self.ui_pointer[0] <= right - 14
                                 and row_y - 10 <= self.ui_pointer[1] <= row_y + 10)
                    row_color = gold if selected else (190, 220, 218, 255) if row_hover else text
                    if row_hover:
                        draw_rounded_box(left + 12, row_y - 10, panel_width - 24, 21,
                                         (20, 76, 83, 220), 5)
                    add(line, left + 20, row_y - 4, row_color, 10,
                        key=("panel-contact", index))

            for symbol, label, button_left, button_bottom, width, height in self._panel_buttons():
                hovered = (button_left <= self.ui_pointer[0] <= button_left + width
                           and button_bottom <= self.ui_pointer[1] <= button_bottom + height)
                active = symbol in self.pressed_keys
                color = UI_COLORS["hover"] if hovered or active else UI_COLORS["button"]
                draw_rounded_box(button_left, button_bottom, width, height, color, 7)
                if hovered:
                    glow = (math.sin(self.scene_time * 7.0) + 1.0) * 0.5
                    arcade.draw_lrbt_rectangle_outline(
                        button_left - 1, button_left + width + 1,
                        button_bottom - 1, button_bottom + height + 1,
                        (100, 225, 220, int(105 + glow * 140)), 2
                    )
                    sweep = (self.scene_time * 95.0) % max(1.0, width)
                    arcade.draw_line(button_left + sweep, button_bottom + height - 2,
                                     min(button_left + width, button_left + sweep + 18),
                                     button_bottom + height - 2, (220, 250, 238, 220), 2)
                fitted, font = fit_text(label, 9, width - 8, bold=True)
                add(fitted, button_left + width / 2, button_bottom + 12,
                    text, font, anchor_x="center", bold=True,
                    key=("station-button", symbol))
            add("ESC / F — odejdź od stanowiska", right - 16, top - 27, muted, 9,
                anchor_x="right", key="panel-exit-hint")
        elif not interior.inventory_open:
            # Etykieta jest przypięta do rzeczywistego położenia urządzenia w scenie 3D.
            arcade.draw_circle_filled(WIDTH // 2, HEIGHT // 2, 2.5,
                                      (240, 240, 225, 200) if station else (240, 240, 225, 90))
            if station:
                anchor = interior.project_station(station.key) or (WIDTH / 2, HEIGHT / 2)
                prompt_width, prompt_height = 390, 46
                prompt_left = max(18, min(WIDTH - prompt_width - 18, anchor[0] - prompt_width / 2))
                prompt_bottom = max(105, min(HEIGHT - prompt_height - 90, anchor[1] - 78))
                pulse = (math.sin(self.scene_time * 4.5) + 1.0) * 0.5
                arcade.draw_line(anchor[0], anchor[1], anchor[0], prompt_bottom + prompt_height,
                                 (80, 175, 170, 170), 1.5)
                draw_rounded_box(prompt_left, prompt_bottom, prompt_width, prompt_height,
                                 (5, 20, 33, 225), 9)
                arcade.draw_lrbt_rectangle_outline(
                    prompt_left, prompt_left + prompt_width,
                    prompt_bottom, prompt_bottom + prompt_height,
                    (70, 165, 165, int(100 + pulse * 130)), 2
                )
                name = f"F  /  OBSŁUGA: {station.name}"
                if station.key in ("periscope", "combat_periscope"):
                    state = data.interior_systems["periscope"]
                    name = ("F  /  PODNIEŚ PERYSKOP" if state != "PODNIESIONY"
                            else "P  /  WIDOK OPTYCZNY     F  /  SCHOWAJ")
                elif station.key == "mines":
                    name += f"  |  ZAPAS: {data.campaign_state.get('mine_inventory', 0)}"
                fitted, size = fit_text(name, 12, prompt_width - 24, bold=True)
                add(fitted, prompt_left + prompt_width / 2, prompt_bottom + 16,
                    gold, size, anchor_x="center", bold=True, key="prompt")
            if self.cursor_free:
                left, step = self.STATION_BAR
                visible_stations = [item for item in interior.stations if item.level == interior.level]
                for index, item in enumerate(visible_stations):
                    x0, y0, button_width, button_height = left + index * step, 18, step - 5, 44
                    hovered = (x0 <= self.ui_pointer[0] <= x0 + button_width
                               and y0 <= self.ui_pointer[1] <= y0 + button_height)
                    draw_rounded_box(x0, y0, button_width, button_height,
                                     UI_COLORS["hover"] if hovered else UI_COLORS["button"], 8)
                    if hovered:
                        pulse = (math.sin(self.scene_time * 7.0) + 1.0) * 0.5
                        arcade.draw_lrbt_rectangle_outline(x0 - 1, x0 + button_width + 1,
                                                          y0 - 1, y0 + button_height + 1,
                                                          (90, 215, 210, int(100 + pulse * 130)), 2)
                    add(self.BAR_LABELS[item.key], x0 + button_width / 2, y0 + 16, text, 9,
                        anchor_x="center", bold=True, key=("bar", index))
                add("KLIKNIJ STANOWISKO, ABY DO NIEGO PODEJŚĆ  |  PPM — ROZGLĄDANIE",
                    WIDTH // 2, 74, muted, 10, anchor_x="center", key="bar-hint")
            else:
                hint = ("WASD — ruch   |   SHIFT — bieg   |   O — dojście do włazu   |   F — właz / działo   |   "
                        "VIS: LPM / SPACE — strzał, R — przeładuj   |   I — widok zewnętrzny") if interior.mode == "deck" else (
                        "WASD — ruch   |   F — interakcja ze stanowiskiem   |   PPM — wybór stanowiska   |   "
                        "TAB — ekwipunek   |   M — mapa   |   L — dziennik   |   F1 — pomoc   |   I — widok zewnętrzny")
                add(hint, WIDTH // 2, 16, muted, 10, anchor_x="center", key="interior-hint")
        if interior.ladder_transition is not None:
            # Perspektywiczny widok drabinki: poruszające się szczeble i naprzemienne chwytanie.
            progress = float(interior.ladder_transition.get("progress", 0.0))
            phase = progress * math.tau * 4.0
            climb_direction = -1.0 if interior.ladder_transition.get("kind") == "climb_down" else 1.0
            rung_offset = (progress * 150.0 * climb_direction) % 120.0
            center_x = WIDTH * 0.50
            rail_color = (28, 38, 40, 255)
            rail_edge = (126, 132, 119, 235)
            rung_dark = (41, 47, 43, 255)
            rung_light = (172, 157, 119, 245)
            arcade.draw_line(WIDTH * 0.345, -12, WIDTH * 0.445, HEIGHT * 0.88, rail_color, 18)
            arcade.draw_line(WIDTH * 0.655, -12, WIDTH * 0.555, HEIGHT * 0.88, rail_color, 18)
            arcade.draw_line(WIDTH * 0.345, -12, WIDTH * 0.445, HEIGHT * 0.88, rail_edge, 3)
            arcade.draw_line(WIDTH * 0.655, -12, WIDTH * 0.555, HEIGHT * 0.88, rail_edge, 3)
            for index in range(6):
                rung_y = 40 + index * 112 + rung_offset
                if 28 <= rung_y <= HEIGHT * 0.86:
                    perspective = 0.48 + rung_y / HEIGHT * 0.40
                    half_width = WIDTH * 0.115 * perspective
                    arcade.draw_line(center_x - half_width, rung_y,
                                     center_x + half_width, rung_y, rung_dark, 11)
                    arcade.draw_line(center_x - half_width, rung_y + 2,
                                     center_x + half_width, rung_y + 2, rung_light, 4)
            left_lift = max(0.0, math.sin(phase)) * 72.0
            right_lift = max(0.0, math.sin(phase + math.pi)) * 72.0
            left_x, right_x = WIDTH * 0.435, WIDTH * 0.565
            hand_y_left, hand_y_right = 132 + left_lift, 132 + right_lift
            sleeve = (35, 44, 49, 255)
            cuff = (83, 91, 87, 255)
            glove = (112, 111, 95, 255)
            # Rękawy, mankiety i dłonie są rysowane osobno, aby chwyt był czytelny.
            arcade.draw_line(WIDTH * 0.245, -18, left_x, hand_y_left - 15, sleeve, 34)
            arcade.draw_line(WIDTH * 0.755, -18, right_x, hand_y_right - 15, sleeve, 34)
            arcade.draw_line(left_x - 8, hand_y_left - 20, left_x + 8, hand_y_left - 20, cuff, 30)
            arcade.draw_line(right_x - 8, hand_y_right - 20, right_x + 8, hand_y_right - 20, cuff, 30)
            arcade.draw_circle_filled(left_x, hand_y_left, 17, glove)
            arcade.draw_circle_filled(right_x, hand_y_right, 17, glove)
            for offset in (-8, -2, 4, 10):
                arcade.draw_line(left_x + offset, hand_y_left + 4,
                                 left_x + offset + 2, hand_y_left + 12, (172, 169, 145, 230), 2)
                arcade.draw_line(right_x + offset, hand_y_right + 4,
                                 right_x + offset - 2, hand_y_right + 12, (172, 169, 145, 230), 2)
        equipment = weapon_state(data)
        if interior.mode == "deck" and not equipment.get("weapon") and interior.active_station != "deck_gun":
            # Swobodny marsz po pokładzie: ręce poruszają się przeciwnie do siebie,
            # a amplituda rośnie podczas biegu.
            phase = interior.walk_phase * 2.0
            amplitude = 34.0 if interior.is_running else 20.0
            if interior.is_moving:
                left_swing = math.sin(phase) * amplitude
                right_swing = math.sin(phase + math.pi) * amplitude
            else:
                idle = math.sin(self.scene_time * 1.5) * 3.0
                left_swing = idle
                right_swing = -idle
            sleeve = (39, 48, 53, 255)
            cuff = (91, 98, 91, 255)
            skin = (137, 120, 98, 255)
            left_x, right_x = WIDTH * 0.34, WIDTH * 0.66
            left_y, right_y = 82 + left_swing, 82 + right_swing
            arcade.draw_line(WIDTH * 0.08, -22, left_x, left_y - 20, sleeve, 38)
            arcade.draw_line(WIDTH * 0.92, -22, right_x, right_y - 20, sleeve, 38)
            arcade.draw_line(left_x - 8, left_y - 20, left_x + 8, left_y - 20, cuff, 34)
            arcade.draw_line(right_x - 8, right_y - 20, right_x + 8, right_y - 20, cuff, 34)
            arcade.draw_circle_filled(left_x, left_y, 17, skin)
            arcade.draw_circle_filled(right_x, right_y, 17, skin)
            for offset in (-8, -2, 4, 10):
                arcade.draw_line(left_x + offset, left_y + 3, left_x + offset + 2, left_y + 11,
                                 (184, 164, 139, 235), 2)
                arcade.draw_line(right_x + offset, right_y + 3, right_x + offset - 2, right_y + 11,
                                 (184, 164, 139, 235), 2)
        if interior.mode == "deck" and equipment.get("weapon") and interior.active_station != "deck_gun":
            cx, cy = WIDTH / 2, HEIGHT / 2
            movement_sway = math.sin(interior.walk_phase) * (5.0 if interior.is_moving else 1.2)
            deck_sway = math.sin(interior.deck_roll_phase) * 2.2
            recoil = equipment.get("shot_flash", 0.0)
            kick = recoil * 92.0
            px, py = WIDTH - 190 + movement_sway + deck_sway, 120 - kick
            # Rękaw i dłoń podtrzymująca broń; widok broni jest częścią perspektywy gracza.
            sleeve_points = [
                (WIDTH - 52, -18), (WIDTH + 12, 4), (WIDTH + 8, 118),
                (px + 83, py + 12), (px + 47, py - 28), (px + 8, py - 58),
            ]
            arcade.draw_polygon_filled(sleeve_points, (43, 51, 53, 255))
            arcade.draw_polygon_outline(sleeve_points, (88, 98, 94, 210), 2)
            hand_points = [
                (px + 10, py + 14), (px + 38, py + 33), (px + 78, py + 21),
                (px + 100, py - 9), (px + 86, py - 39), (px + 50, py - 49),
                (px + 17, py - 31), (px - 2, py - 5),
            ]
            arcade.draw_polygon_filled(hand_points, (126, 112, 91, 255))
            arcade.draw_polygon_outline(hand_points, (69, 65, 55, 230), 1.5)
            # Chwyt pistoletu VIS: szkielet zamka, lufa, przyrządy celownicze i rękojeść.
            slide_points = [
                (px - 94, py + 100), (px - 69, py + 118), (px + 66, py + 42),
                (px + 91, py + 22), (px + 83, py + 3), (px + 59, py + 8),
                (px - 83, py + 82),
            ]
            arcade.draw_polygon_filled(slide_points, (36, 43, 45, 255))
            arcade.draw_polygon_outline(slide_points, (181, 187, 176, 255), 2)
            arcade.draw_line(px - 80, py + 91, px + 63, py + 18, (117, 129, 124, 255), 3)
            arcade.draw_line(px - 92, py + 101, px - 105, py + 108, (28, 31, 32, 255), 5)
            arcade.draw_line(px - 73, py + 111, px - 69, py + 126, (190, 194, 179, 255), 3)
            # Szkielet spustu i kabłąk, wraz z fakturą okładzin rękojeści.
            arcade.draw_line(px + 45, py + 26, px + 25, py - 2, (22, 27, 28, 255), 4)
            arcade.draw_line(px + 25, py - 2, px + 49, py - 26, (145, 149, 139, 255), 2)
            grip_points = [
                (px + 54, py + 18), (px + 91, py + 1), (px + 125, py - 78),
                (px + 106, py - 106), (px + 76, py - 96), (px + 39, py - 28),
            ]
            arcade.draw_polygon_filled(grip_points, (48, 54, 52, 255))
            arcade.draw_polygon_outline(grip_points, (172, 178, 164, 255), 2)
            for index in range(4):
                gx = px + 79 + index * 7
                gy = py - 42 - index * 12
                arcade.draw_line(gx, gy, gx + 12, gy - 5, (104, 111, 101, 255), 1.5)
            # Celownik pozostaje na środku widoku; po strzale odskakuje na moment w górę.
            reticle_y = cy + min(12.0, kick * 0.22)
            arcade.draw_line(cx - 9, reticle_y, cx - 3, reticle_y, (235, 230, 205, 205), 1.5)
            arcade.draw_line(cx + 3, reticle_y, cx + 9, reticle_y, (235, 230, 205, 205), 1.5)
            arcade.draw_line(cx, reticle_y - 9, cx, reticle_y - 3, (235, 230, 205, 205), 1.5)
            arcade.draw_line(cx, reticle_y + 3, cx, reticle_y + 9, (235, 230, 205, 205), 1.5)
            if recoil > 0:
                intensity = min(1.0, recoil / 0.12)
                muzzle_x, muzzle_y = px - 99, py + 104
                arcade.draw_circle_filled(muzzle_x, muzzle_y, 17 * intensity, (255, 200, 105, int(175 * intensity)))
                arcade.draw_circle_filled(muzzle_x, muzzle_y, 8 * intensity, (255, 247, 205, int(245 * intensity)))
                # Pocisk przemieszcza się od wylotu lufy do punktu celowania.
                travel = 1.0 - intensity
                bullet_x = muzzle_x + (cx - muzzle_x) * travel
                bullet_y = muzzle_y + (reticle_y - muzzle_y) * travel
                trail_start = muzzle_x + (bullet_x - muzzle_x) * max(0.0, travel - 0.20)
                trail_y = muzzle_y + (bullet_y - muzzle_y) * max(0.0, travel - 0.20)
                arcade.draw_line(trail_start, trail_y, bullet_x, bullet_y,
                                 (255, 232, 175, int(220 * intensity)), 2.5)
                arcade.draw_circle_filled(bullet_x, bullet_y, 3.5,
                                          (255, 250, 220, int(240 * intensity)))
            draw_panel(WIDTH - 290, 18, 270, 56)
            add(f"VIS wz. 35   {equipment['magazine']}/8", WIDTH - 270, 45, gold, 12, bold=True)
            add("LPM / SPACE — STRZAŁ   |   R — PRZEŁADUJ", WIDTH - 270, 26, muted, 9)
        message = interior.message if interior.message_timer > 0 else self.notice if self.notice_timer > 0 else ""
        if message:
            fitted, size = fit_text(message, 14, 1100)
            add(fitted, WIDTH // 2, 172, gold, size, anchor_x="center", bold=True, key="interior-message")
        self.labels.draw()
        if interior.inventory_open:
            self._draw_inventory()

    def _inventory_geometry(self):
        """Ekwipunek zakotwiczony przy szafie z wyposażeniem w scenie 3D."""
        anchor = self.interior_renderer.project_station("weapons")
        if anchor is None:
            anchor = (WIDTH / 2, HEIGHT / 2)
        panel_width = 560
        row_count = len(inventory_items(self.data)) + 5
        panel_height = max(360, min(500, 180 + row_count * 23))
        left = WIDTH - panel_width - 22 if anchor[0] < WIDTH / 2 else 22
        bottom = max(76, min(HEIGHT - panel_height - 82, anchor[1] - panel_height / 2))
        return left, bottom, panel_width, panel_height, anchor

    def _inventory_buttons(self):
        left, bottom, panel_width, _height, _anchor = self._inventory_geometry()
        width, height, gap = 240, 36, 16
        start = left + (panel_width - (2 * width + gap)) / 2
        return (
            ("use_medkit", start, bottom + 18, width, height),
            ("use_repair_kit", start + width + gap, bottom + 18, width, height),
            ("equip_vis", start, bottom + 60, width, height),
            ("reload_vis", start + width + gap, bottom + 60, width, height),
        )

    def _draw_inventory(self):
        add, text, muted, gold = self.overlay.add, UI_COLORS["text"], UI_COLORS["muted"], (255, 220, 145, 255)
        left, bottom, panel_width, panel_height, anchor = self._inventory_geometry()
        right, top = left + panel_width, bottom + panel_height
        edge_x = left if anchor[0] < left else right
        edge_y = max(bottom + 18, min(top - 18, anchor[1]))
        arcade.draw_line(anchor[0], anchor[1], edge_x, edge_y, (90, 195, 190, 185), 2)
        arcade.draw_circle_outline(anchor[0], anchor[1], 9 + math.sin(self.scene_time * 4.0) * 2,
                                   (110, 225, 210, 210), 2)
        draw_rounded_box(left, bottom, panel_width, panel_height, (5, 20, 31, 242), 14)
        pulse = (math.sin(self.scene_time * 3.5) + 1.0) * 0.5
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top,
                                           (65, 155, 160, int(125 + pulse * 90)), 2)
        add("WYPOSAŻENIE OKRĘTU", left + 18, top - 30, (115, 205, 198, 255), 10, bold=True)
        add("MAGAZYN OKRĘTOWY", left + 18, top - 60, text, 18, bold=True)
        equipment = weapon_state(self.data)
        weapon_label = equipment.get("weapon") or "SCHOWANA"
        rows = [*inventory_items(self.data),
                ("broń podręczna", weapon_label),
                ("magazynek VIS", f"{equipment['magazine']}/8"),
                ("torpedy", f"{self.data.torpedos_in_magazine} / {self.data.max_torpedo_in_magazine}"),
                ("naboje do działa", self.data.gun_ammo),
                ("żywność (racje)", self.data.campaign_state.get("supplies", {}).get("food", 0))]
        available_height = max(23, top - bottom - 132)
        spacing = min(23, available_height / max(1, len(rows)))
        for index, (name, quantity) in enumerate(rows):
            y = top - 98 - index * spacing
            add(str(name).upper(), left + 20, y, text, 11, key=("inventory-item", index))
            add(str(quantity), right - 20, y, gold, 12, anchor_x="right", bold=True,
                key=("inventory-quantity", index))
        for command, button_left, button_bottom, width, height in self._inventory_buttons():
            hovered = (button_left <= self.ui_pointer[0] <= button_left + width
                       and button_bottom <= self.ui_pointer[1] <= button_bottom + height)
            draw_rounded_box(button_left, button_bottom, width, height,
                             UI_COLORS["hover"] if hovered else UI_COLORS["button"], 8)
            if hovered:
                glow = (math.sin(self.scene_time * 7.0) + 1.0) * 0.5
                arcade.draw_lrbt_rectangle_outline(button_left - 1, button_left + width + 1,
                                                  button_bottom - 1, button_bottom + height + 1,
                                                  (100, 225, 220, int(105 + glow * 140)), 2)
            labels = {
                "use_medkit": "1  UŻYJ APTECZKI",
                "use_repair_kit": "2  ZESTAW NAPRAWCZY",
                "equip_vis": "3  DOBĄDŹ VIS",
                "reload_vis": "4  PRZEŁADUJ VIS",
            }
            label = labels[command]
            fitted, size = fit_text(label, 11, width - 18, bold=True)
            add(fitted, button_left + width / 2, button_bottom + 11, text, size,
                anchor_x="center", bold=True, key=("inventory-button", command))
        add("TAB / ESC — zamknij", right - 18, top - 30, muted, 9, anchor_x="right")

    def _draw_alerts(self, y):
        """Ostrzeżenia bojowe widoczne w każdym widoku, także we wnętrzu."""
        if self.data.campaign_state.get("world", {}).get("air_alert", 0) > 0:
            arcade.draw_lrbt_rectangle_outline(8, WIDTH - 8, 8, HEIGHT - 8, (220, 65, 50, 210), 4)
            self.labels.add("ALARM LOTNICZY — NATYCHMIAST SIĘ ZANURZ", WIDTH // 2, 560, (255, 115, 95, 255),
                            17, anchor_x="center", bold=True, key="air-alert")
        if is_hunted(self.data):
            draw_rounded_box(20, y, 230, 32, (150, 35, 30, 230), 8)
            self.labels.add("ESKORTA NAS TROPI", 135, y + 10, (255, 255, 255, 255), 13, anchor_x="center",
                            bold=True, key="hunted")
        elif port_distance(self.data) <= PORT_RADIUS_NM:
            draw_rounded_box(20, y, 330, 32, (25, 95, 110, 230), 8)
            self.labels.add("PORT — B: OTWÓRZ BAZĘ MORSKĄ", 185, y + 10, (255, 255, 255, 255), 12,
                            anchor_x="center", key="in-port")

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
            color = contact_color(contact, contact["id"] == self.data.selected_target_id)
            distance = math.hypot(contact["x_nm"] - self.data.position_x_nm, contact["y_nm"] - self.data.position_y_nm)
            arcade.draw_triangle_filled(x, y + 4, x - 6, y + 14, x + 6, y + 14, color)
            self.labels.add(f"{contact['id']}  {distance:.1f} Mm", x, y + 18, color, 11, anchor_x="center", key=contact["id"])

    HELP_PAGES = (
        (
            "G — silniki; W/S — telegraf +/−; 1–4 — nastawa; 0 — stop",
            "A/D lub ←/→ — ster; Z — bieg wsteczny; Q/E — balast",
            "V — diesel / elektryczny; H — sonar pasywny; J — impuls aktywny",
            "T — wybór celu; U — uzbrój wyrzutnie; SPACJA — torpeda",
            "Bez celu torpeda leci prosto; C — działo (na powierzchni)",
            "M — mapa; P — autopilot; B — baza; L — dziennik",
            "X — tempo x1/x5/x20/x60/x120/x240/x360; F6/F7 — przewiń 1/6 h",
            "I — wnętrze; K — kiosk; F1 — pomoc; F5 — zapis; R — kamera; ESC — pauza",
        ),
        (
            "WASD/strzałki — chodzenie; Shift — bieg; mysz — rozglądanie",
            "F — interakcja; O — automatyczne dojście do włazu lub stanowiska",
            "Prawy przycisk — lista stanowisk; kliknięcie prowadzi do wybranego",
            "Przy pulpicie: klawisze lub przyciski na ekranie; F / ESC — odejście",
            "Pulpit balastowy: W/S — dziób, D/A — rufa, E/Q — oba, R — szybkie zanurzenie",
            "Pulpit balastowy: B — awaryjny przedmuch (zużywa sprężone powietrze), H — STOP",
            "Peryskop: F — podnieś, P — okular (do 12 m zanurzenia)",
            "TAB — ekwipunek: 1 apteczka; 2 naprawa; 3 dobywa VIS; 4 przeładuj",
            "Pokład: LPM/SPACE — VIS; R — przeładuj; F — obsługa włazu i stanowisk",
        ),
        (
            "Rozkazy wybierasz w bazie (B), zadanie zaliczasz powrotem do portu",
            "Radiostacja: meldunki wywiadu o statkach, do 12 m zanurzenia",
            "Peryskop: kółko — zoom, LPM — dalmierz i identyfikacja, T — cel",
            "Na mapie: LPM — punkt trasy, kółko — skala, przeciąganie — przesuw",
            "F6/F7 przewija 1/6 h tylko po zatrzymaniu; zagrożenie przerywa skip",
            "Alarm lotniczy: masz 18 s na zanurzenie; tempo wraca do x1",
            "Zmęczona załoga i zużyte systemy pogarszają osiągi okrętu",
            "Przegrzane silniki niszczą się — zmniejsz obciążenie",
        ),
    )

    def draw_help_overlay(self):
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (0, 0, 0, 175))
        draw_panel(205, 115, 870, 500)
        add = self.overlay.add
        add("INSTRUKCJA I STEROWANIE", WIDTH // 2, 565, UI_COLORS["text"], 23, anchor_x="center", bold=True)
        for index, (label, x) in enumerate((("OKRĘT", 250), ("WNĘTRZE", 515), ("SYSTEMY I MISJE", 780))):
            color = (35, 105, 120, 255) if index == self.help_tab else (25, 45, 58, 255)
            draw_rounded_box(x, 492, 230, 43, color, 8)
            add(label, x + 115, 507, UI_COLORS["text"], 11, anchor_x="center", bold=True)
        for index, line in enumerate(self.HELP_PAGES[self.help_tab]):
            fitted, size = fit_text(line, 14, 790)
            add(fitted, 245, 450 - index * 43, UI_COLORS["text"], size, key=("help", index))
        add("F1 lub ESC — zamknij   |   1–3 lub kliknięcie — zmiana zakładki",
            WIDTH // 2, 135, UI_COLORS["muted"], 12, anchor_x="center")

    def _draw_depth_gauge(self):
        """Pionowa skala głębokości 0–200 m z podziałką co 1 m."""
        data = self.data
        left, right, bottom, top = 805, 905, 258, 638
        scale_top = top - 18
        scale_bottom = bottom + 18
        scale_height = scale_top - scale_bottom
        draw_rounded_box(left, bottom, right - left, top - bottom, (5, 23, 35, 238), 10)
        self.labels.add("GŁĘBOKOŚĆ", (left + right) / 2, top - 20, UI_COLORS["text"],
                        11, anchor_x="center", bold=True, key="depth-title")
        max_depth = 200.0
        # Każdy metr ma własną kreskę; etykiety co 10 m ograniczają bałagan.
        for meter in range(0, 201):
            y = scale_top - (meter / max_depth) * scale_height
            major = meter % 10 == 0
            medium = meter % 5 == 0
            tick = 18 if major else 11 if medium else 5
            arcade.draw_line(left + 15, y, left + 15 + tick, y,
                             (190, 215, 215, 220) if major else (95, 140, 150, 150), 1)
            if major:
                self.labels.add(str(meter), left + 40, y - 4, UI_COLORS["muted"], 9,
                                key=("depth-tick", meter))
        actual = max(0.0, min(max_depth, float(data.depth)))
        target = max(0.0, min(max_depth, float(data.ballast_level) * 2.0))
        actual_y = scale_top - (actual / max_depth) * scale_height
        target_y = scale_top - (target / max_depth) * scale_height
        arcade.draw_line(left + 12, target_y, right - 12, target_y, (255, 190, 95, 190), 2)
        arcade.draw_triangle_filled(right - 18, target_y + 5, right - 18, target_y - 5,
                                    right - 8, target_y, (255, 190, 95, 255))
        arcade.draw_line(left + 12, actual_y, right - 12, actual_y, (80, 225, 205, 255), 3)
        arcade.draw_circle_filled(left + 15, actual_y, 4, (100, 240, 220, 255))
        self.labels.add(f"{data.depth:.1f} m", (left + right) / 2, bottom + 4,
                        (100, 240, 220, 255), 13, anchor_x="center", bold=True,
                        key="depth-value")
        self.labels.add(f"CEL {target:.0f} m", (left + right) / 2, bottom - 13,
                        (255, 190, 95, 255), 9, anchor_x="center", key="depth-target")

    def draw_hud(self):
        data = self.data
        draw_panel(20, 610, 720, 94)
        self.labels.add(objective_text(data), 38, 680, (255, 220, 145, 255), 15, bold=True)
        side_text = side_objective_text(data)
        if side_text:
            self.labels.add(side_text, 38, 656, (105, 220, 195, 255), 12, bold=True, key="side-objective")
        minutes = int(data.game_minutes)
        captain, _ = fit_text(data.captain or "—", 12, 180)
        self.labels.add(
            f"{data.boat}   |   {captain}   |   {data.current_port or data.starting_port}: {port_distance(data):.1f} Mm   |   {data.money} zł",
            38, 646, UI_COLORS["muted"], 12
        )
        self._draw_depth_gauge()

        self._draw_alerts(590)

        notice = "SILNIKI SĄ ZATRZYMANE — naciśnij G" if self.engine_warning_timer > 0 else (
            self.notice if self.notice_timer > 0 else "")
        if notice:
            fitted, size = fit_text(notice, 14, 1200)
            self.labels.add(fitted, 640, 128, (255, 220, 145, 255), size, anchor_x="center", bold=True, key="notice")

        draw_panel(930, 218, 330, 486)
        self.labels.add("SYSTEMY OKRĘTU", 950, 674, UI_COLORS["text"], 16, bold=True)
        self.labels.add("STATUS / TELEMETRIA", 950, 652, (100, 210, 205, 255), 10, bold=True)
        speed = self.max_speed * self.speed_level / 4
        sonar = "PASYWNY" if data.sonar_mode == "PASSIVE" else "WYŁ."
        if data.self_detectable_timer > 0:
            sonar += " + PING"
        clock = clock_minutes(data)
        rows = (
            ("Prędkość", f"{speed:.1f} / {self.max_speed:.1f} w.", None),
            ("Kurs", f"{compass_degrees(data.heading_degrees):05.1f}°", None),
            ("Zanurzenie / zadane", f"{data.depth:.1f} / {data.ballast_level * 2:.0f} m", None),
            ("Balast D/R: stan / cel", f"{data.ballast_forward:.0f}/{data.ballast_forward_target:.0f}% / "
             f"{data.ballast_aft:.0f}/{data.ballast_aft_target:.0f}%", None),
            ("Trym / głębokość końców", f"{data.trim_degrees:+.1f}° / {data.bow_depth_m:.1f}–{data.stern_depth_m:.1f} m", None),
            ("Czas misji", f"{minutes // 60:02d}:{minutes % 60:02d}   "
             + (f"przewijanie {self.time_skip_remaining / 3600:.1f} h" if self.time_skip_remaining > 0 else f"x{self.time_scale}"), None),
            ("Zegar okrętowy", f"{int(clock // 60) % 24:02d}:{int(clock % 60):02d}", None),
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
            y = 644 - index * 25
            self.labels.add(label, 950, y, UI_COLORS["muted"], 13)
            self.labels.add(value, 1240, y, UI_COLORS["text"], 13, anchor_x="right")
            if health is not None:
                color = (95, 200, 150, 255) if health > 50 else (235, 185, 90, 255) if health > 25 else (225, 80, 65, 255)
                arcade.draw_lrbt_rectangle_filled(950, 1240, y - 9, y - 5, (30, 55, 70, 255))
                if health > 0:
                    arcade.draw_lrbt_rectangle_filled(950, 950 + 290 * health / 100, y - 9, y - 5, color)

        self.labels.draw()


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
