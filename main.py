# Importy
import sys
import random
import math
import copy
import arcade
import arcade.gui
from submarine_3d import Submarine3DRenderer
from submarine_interior import SubmarineInteriorRenderer
from arcade import Window
from arcade.color import NAVY_BLUE
from arcade.types import RGBOrA255

# Importy

# Zmienne
WIDTH = 1280  # Szerokość
HEIGHT = 720  # Wyskość
TITLE = "Orzeł - The Submarine Simulator"  # Tytuł okna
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

def draw_rounded_box(x, y, width, height, color, radius=12):
    radius = min(radius, width / 2, height / 2)
    points = []
    for cx, cy, start in (
        (x + width - radius, y + radius, -90),
        (x + width - radius, y + height - radius, 0),
        (x + radius, y + height - radius, 90),
        (x + radius, y + radius, 180),
    ):
        for step in range(5):
            angle = math.radians(start + step * 90 / 4)
            points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
    arcade.draw_polygon_filled(points, color)

def draw_button_group(*buttons):
    for button in buttons:
        rect = button.rect
        color = UI_COLORS["hover"] if button.hovered else UI_COLORS["button"]
        draw_rounded_box(rect.left, rect.bottom, rect.width, rect.height, color)

def draw_panel(x, y, width, height):
    draw_rounded_box(x, y, width, height, UI_COLORS["panel"], 16)


print(f"Arcade version: {arcade.__version__}")  # Sprawdzenie wersji Arcade (Silnika)


class GameData:  # Clasa do przechowywania danych gry
    def __init__(self):
        self.money = 4000  # kasa
        self.captain = None  # Imię kapitana
        self.starting_port = None  # Port rozpoczęcia kampanii
        self.difficulty = "Normal"  # Poziom trudności
        self.crew = {}  # załoga
        self.boat = None  # Nazwa łodzi
        self.depth = 0  # Zanurzenie łodzi
        self.location_x = None  # Pozycja X statku na układzie współrzędnych
        self.location_y = None  # Pozycja Y statku na układzie współrzędnych
        self.water_displacement = []  # Ile wody wyperea statek
        self.crew_capacity = None  # Ile załogi jest maks na statku
        self.prisoner_capacity = None  # Ile
        self.passenger_capacity = None  # Ile pasażerów może zmieścić statek
        self.officer_capacity = None  # Ile oficerów może być na statku
        self.torpedo_launchers = None  # Ile jest wyrzutni torped
        self.front_torpedo_launchers = None  # Ile jest dziobowych wyrzutni torped
        self.back_torpedo_launchers = None  # Ile jest tylnych wyrzutni torped
        self.type = None  # typ łodzi(rodzina)
        self.torpedos_in_magazine = None  # Ile torped w magazynie
        self.max_torpedo_in_magazine = None  # ile maksymalnie może być
        self.speed = []  # prędkość w wszystkich stanach łodzi
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        self.starting_date = None  # data rozpoczęcia rozgrywki
        self.date = None  # aktualna data w grze
        self.game_minutes = 0.0  # Czas kampanii w minutach
        self.position_x_nm = 0.0  # Pozycja względem portu startowego, mile morskie
        self.position_y_nm = 0.0
        self.heading_degrees = 0.0
        self.interior_systems = {
            "navigation": "GOTOWA",
            "periscope": "SCHOWANY",
            "engines": "ZATRZYMANE",
            "radio": "WYŁĄCZONE",
            "torpedoes": "ZABEZPIECZONE",
        }

    def set_boat(self, lodz):  # Ustawienie statku i jego statystyk
        if lodz == "orzel":
            self.boat = "ORP Orzeł"
            self.type = "Orzeł"
            self.water_displacement = [1100, 1473]
            self.crew_capacity = 60
            self.prisoner_capacity = 10
            self.passenger_capacity = 5
            self.officer_capacity = 6
            self.torpedo_launchers = 12
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 4
            self.torpedos_in_magazine = 20
            self.max_torpedo_in_magazine = 20
            self.speed = [20, 12, 10, 9]
        elif lodz == "wilk":
            self.boat = "ORP Wilk"
            self.type = "Wilk"
            self.water_displacement = [980, 1250]
            self.crew_capacity = 46
            self.prisoner_capacity = 5
            self.passenger_capacity = 3
            self.officer_capacity = 5
            self.torpedo_launchers = 6
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 2
            self.torpedos_in_magazine = 10
            self.max_torpedo_in_magazine = 10
            self.speed = [14.5, 10, 9, 9]
        elif lodz == "sep":
            self.boat = "ORP Sęp"
            self.type = "Orzeł"
            self.water_displacement = [1100, 1473]
            self.crew_capacity = 60
            self.prisoner_capacity = 10
            self.passenger_capacity = 5
            self.officer_capacity = 6
            self.torpedo_launchers = 12
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 4
            self.torpedos_in_magazine = 20
            self.max_torpedo_in_magazine = 20
            self.speed = [20, 12, 10, 9]
        elif lodz == "sokol":
            self.boat = "ORP Sokół"
            self.type = "U"
            self.water_displacement = [540, 735]
            self.crew_capacity = 33
            self.prisoner_capacity = 10
            self.passenger_capacity = 3
            self.officer_capacity = 5
            self.torpedo_launchers = 4
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 0
            self.torpedos_in_magazine = 8
            self.max_torpedo_in_magazine = 8
            self.speed = [11, 10, 9, 9]
        elif lodz == "dzik":
            self.boat = "ORP Dzik"
            self.type = "U"
            self.water_displacement = [540, 735]
            self.crew_capacity = 33
            self.prisoner_capacity = 10
            self.passenger_capacity = 3
            self.officer_capacity = 5
            self.torpedo_launchers = 4
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 0
            self.torpedos_in_magazine = 8
            self.max_torpedo_in_magazine = 8
            self.speed = [11, 10, 9, 9]
        elif lodz == "jastrzab":
            self.boat = "ORP Jastrząb"
            self.type = "S-1"
            self.water_displacement = [800, 1062]
            self.crew_capacity = 38
            self.prisoner_capacity = 10
            self.passenger_capacity = 3
            self.officer_capacity = 6
            self.torpedo_launchers = 4
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 0
            self.torpedos_in_magazine = 8
            self.max_torpedo_in_magazine = 8
            self.speed = [14.5, 12, 11, 11]
        elif lodz == "rys":
            self.boat = "ORP Ryś"
            self.type = "Wilk"
            self.water_displacement = [980, 1250]
            self.crew_capacity = 46
            self.prisoner_capacity = 5
            self.passenger_capacity = 3
            self.officer_capacity = 5
            self.torpedo_launchers = 6
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 2
            self.torpedos_in_magazine = 10
            self.max_torpedo_in_magazine = 10
            self.speed = [14.5, 10, 9, 9]

        # Nie pozostawiamy historycznego dowódcy przypisanego do innej jednostki.
        if self.captain:
            known_commanders = [
                name for names in HISTORICAL_COMMANDERS.values() for name in names
            ]
            if self.captain in known_commanders and self.captain not in HISTORICAL_COMMANDERS.get(self.boat, []):
                self.captain = None


class MainMenu(arcade.View):  # główne menu
    def __init__(self):  # inicjalizacja
        super().__init__()
        self.manager = arcade.gui.UIManager()
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")  # Załadowania tła
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=16,
            x=(WIDTH - 280) // 2,
            y=205
        )

        self.new_game_button = make_button(text="NEW GAME", width=280, height=58)  # Przycisk nowej gry
        self.load_game_button = make_button(text="LOAD GAME", width=280, height=58)  # Przycisk wczytywania gry
        self.exit_button = make_button(text="EXIT", width=280, height=58)  # Przycisk wyjścia

        @self.new_game_button.event("on_click")
        def on_new_game(event):  # Rozpoczęcie nowej gry
            game_data = GameData()
            self.window.show_view(GameCreation(game_data))

        @self.load_game_button.event("on_click")
        def on_load_game(event):  # Wczytywanie zapisu gry
            print("Load game button clicked")

        @self.exit_button.event("on_click")
        def on_exit_game(event):  # Zamknięcie aplikacji
            self.window.close()

        self.button_layout.add(self.new_game_button)
        self.button_layout.add(self.load_game_button)
        self.button_layout.add(self.exit_button)
        self.button_layout.do_layout()
        self.manager.add(self.button_layout)

    def on_show_view(self):  # Włączenie widoku menu
        arcade.set_background_color(arcade.color.NAVY_BLUE)
        self.manager.enable()

    def on_hide_view(self):  # Wyłączenie widoku menu
        self.manager.disable()

    def on_draw(self):  # Rysowanie elementów menu
        self.clear()

        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )

        draw_button_group(self.new_game_button, self.load_game_button, self.exit_button)
        self.manager.draw()
        arcade.draw_text(
            TITLE,
            WIDTH // 2,
            650,
            UI_COLORS["text"],
            30,
            anchor_x="center",
            bold=True
        )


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

        self.select_boat = make_button(text="Select boat", width=250)  # Wybór łodzi
        self.select_starting_port = make_button(text="Select starting port", width=250)  # Wybór portu
        self.select_difficulty = make_button(text="Select difficulty", width=250)  # Wybór trudności
        self.Captain_selection = make_button(text="Captain Selection", width=250)  # Wybór kapitana
        self.start_mission_button = make_button(text="START MISSION", width=250)
        self.back_button = make_button(text="Back", width=250)  # Powrót do menu
        self.message = ""
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")  # Tło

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
        arcade.draw_text(
            f"Konfiguracja misji | Okręt: {wybrany_okret}",
            WIDTH // 2, 660, UI_COLORS["text"], 25, anchor_x="center", bold=True
        )
        arcade.draw_text(
            f"Port: {port}   Kapitan: {captain}   Trudność: {self.game_data.difficulty}",
            WIDTH // 2, 620, UI_COLORS["muted"], 16, anchor_x="center"
        )
        draw_button_group(self.select_boat, self.select_starting_port, self.select_difficulty, self.Captain_selection, self.start_mission_button, self.back_button)
        self.manager.draw()
        if self.message:
            arcade.draw_text(
                self.message, WIDTH // 2, 90, arcade.color.RED,
                18, anchor_x="center"
            )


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
        self.default_background = arcade.load_texture(
            "assets/backgrounds/background_1.jpg"
        )

        self.background = self.default_background

        # Tła poszczególnych okrętów
        self.orzel_background = arcade.load_texture(
            "assets/backgrounds/pictures_of_boats/background_orzel.jpg"
        )
        self.sep_background = arcade.load_texture(
            "assets/backgrounds/pictures_of_boats/background_sep.jpg"
        )
        self.wilk_background = arcade.load_texture(
            "assets/backgrounds/pictures_of_boats/background_wilk.jpg"
        )
        self.sokol_background = arcade.load_texture(
            "assets/backgrounds/pictures_of_boats/background_sokol.jpg"
        )
        self.dzik_background = arcade.load_texture(
            "assets/backgrounds/pictures_of_boats/background_dzik.jpg"
        )
        self.jastrzab_background = arcade.load_texture(
            "assets/backgrounds/pictures_of_boats/background_jastrzab.jpg"
        )
        self.rys_background = arcade.load_texture(
            "assets/backgrounds/pictures_of_boats/background_rys.jpg"
        )

        # Układ przycisków
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=False,
            space_between=8,
            x=38,
            y=85
        )

        # Przyciski okrętów
        self.orzel = make_button(text="ORP Orzeł", width=130, height=50)
        self.sep = make_button(text="ORP Sęp", width=130)
        self.wilk = make_button(text="ORP Wilk", width=130)
        self.sokol = make_button(text="ORP Sokół", width=130)
        self.dzik = make_button(text="ORP Dzik", width=130)
        self.jastrzab = make_button(text="ORP Jastrząb", width=130)
        self.rys = make_button(text="ORP Ryś", width=130)
        self.back = make_button(text="Back", width=130)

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

            draw_panel(28, 300, 390, 285)
            arcade.draw_text(preview_data.boat, 52, 545, UI_COLORS["text"], 23, bold=True)
            arcade.draw_text(f"Typ: {preview_data.type}", 52, 505, UI_COLORS["muted"], 17)
            arcade.draw_text(
                f"Wyporność: {preview_data.water_displacement[0]} t naw./ "
                f"{preview_data.water_displacement[1]} t pod wodą",
                52, 465, UI_COLORS["text"], 15
            )
            arcade.draw_text(f"Załoga: {preview_data.crew_capacity}", 52, 430, UI_COLORS["text"], 16)
            arcade.draw_text(
                f"Prędkość maksymalna: {preview_data.speed[0]} w.",
                52, 395, UI_COLORS["text"], 16
            )
            arcade.draw_text(
                f"Wyrzutnie: {preview_data.front_torpedo_launchers} dziobowe / "
                f"{preview_data.back_torpedo_launchers} rufowe",
                52, 360, UI_COLORS["text"], 14
            )
            arcade.draw_text(
                f"Torpedy w magazynie: {preview_data.torpedos_in_magazine}",
                52, 325, UI_COLORS["text"], 15
            )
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
    def __init__(self, game_data: GameData):
        super().__init__()
        self.game_data = game_data
        self.manager = arcade.gui.UIManager()
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")

        # Układ przycisków
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=12,
            x=55,
            y=145
        )
        self.preview_port = game_data.starting_port or "Gdynia"

        # Przyciski portów
        self.gdynia = make_button(text="Gdynia", width=250)
        self.hel = make_button(text="Hel", width=250)
        self.rosyth = make_button(text="Rosyth", width=250)
        self.malta = make_button(text="Malta", width=250)
        self.back = make_button(text="Back", width=250)

        @self.gdynia.event("on_click")
        def on_gdynia(event):
            self.game_data.starting_port = "Gdynia"
            self.window.show_view(GameCreation(self.game_data))

        @self.hel.event("on_click")
        def on_hel(event):
            self.game_data.starting_port = "Hel"
            self.window.show_view(GameCreation(self.game_data))

        @self.rosyth.event("on_click")
        def on_rosyth(event):
            self.game_data.starting_port = "Rosyth"
            self.window.show_view(GameCreation(self.game_data))

        @self.malta.event("on_click")
        def on_malta(event):
            self.game_data.starting_port = "Malta"
            self.window.show_view(GameCreation(self.game_data))

        @self.back.event("on_click")
        def on_back(event):
            self.window.show_view(GameCreation(self.game_data))

        self.button_layout.add(self.gdynia)
        self.button_layout.add(self.hel)
        self.button_layout.add(self.rosyth)
        self.button_layout.add(self.malta)
        self.button_layout.add(self.back)
        self.button_layout.do_layout()
        self.manager.add(self.button_layout)

    def on_show_view(self):
        arcade.set_background_color(arcade.color.NAVY_BLUE)
        self.manager.enable()

    def on_hide_view(self):
        self.manager.disable()

    def on_update(self, delta_time):
        for port_name, button in (
            ("Gdynia", self.gdynia),
            ("Hel", self.hel),
            ("Rosyth", self.rosyth),
            ("Malta", self.malta),
        ):
            if button.hovered:
                self.preview_port = port_name
                break

    def on_draw(self):
        self.clear()
        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )
        arcade.draw_text(
            "WYBIERZ PORT STARTOWY",
            WIDTH // 2,
            660,
            UI_COLORS["text"],
            28,
            anchor_x="center",
            bold=True
        )

        # Ilustrowany podglad portu, zmieniany po najechaniu na przycisk.
        draw_panel(390, 125, 835, 465)
        port_scenes = {
            "Gdynia": ("POLSKA", "Port handlowy i wojenny nad Baltykiem", (75, 135, 165, 255)),
            "Hel": ("POLSKA", "Polwysep, latarnia morska i baza morska", (55, 125, 155, 255)),
            "Rosyth": ("SZKOCJA", "Baza morska nad zatoka Forth", (95, 125, 145, 255)),
            "Malta": ("MORZE SRODZIEMNE", "Skalisty port i fortyfikacje", (80, 155, 175, 255)),
        }
        region, description, sea_color = port_scenes[self.preview_port]
        arcade.draw_lrbt_rectangle_filled(415, 1200, 155, 515, sea_color)
        arcade.draw_lrbt_rectangle_filled(415, 1200, 155, 255, (25, 75, 100, 255))
        arcade.draw_polygon_filled(
            [(415, 255), (560, 300), (700, 270), (850, 315), (1010, 275), (1200, 320), (1200, 155), (415, 155)],
            (105, 105, 88, 255)
        )
        # Nabrzeze i sylwetki zabudowan.
        arcade.draw_lrbt_rectangle_filled(470, 1140, 255, 280, (65, 70, 72, 255))
        building_color = (190, 185, 165, 255) if self.preview_port != "Malta" else (205, 180, 135, 255)
        for bx, by, bw, bh in ((520, 280, 95, 95), (650, 280, 75, 135), (760, 280, 115, 80), (920, 280, 85, 115), (1040, 280, 65, 75)):
            arcade.draw_lrbt_rectangle_filled(bx, bx + bw, by, by + bh, building_color)
        if self.preview_port == "Hel":
            arcade.draw_lrbt_rectangle_filled(870, 890, 280, 455, (235, 230, 205, 255))
            arcade.draw_circle_filled(880, 455, 16, (190, 55, 45, 255))
        elif self.preview_port == "Gdynia":
            arcade.draw_lrbt_rectangle_filled(690, 710, 280, 455, (70, 75, 78, 255))
            arcade.draw_line(700, 455, 700, 485, (220, 220, 210, 255), 5)
        elif self.preview_port == "Rosyth":
            arcade.draw_lrbt_rectangle_filled(900, 930, 280, 465, (95, 100, 105, 255))
            arcade.draw_line(915, 465, 915, 495, (210, 210, 205, 255), 4)
        else:
            arcade.draw_polygon_filled([(500, 280), (610, 280), (555, 380)], (165, 145, 115, 255))
            arcade.draw_polygon_filled([(990, 280), (1120, 280), (1055, 405)], (165, 145, 115, 255))
        arcade.draw_text(self.preview_port, 450, 555, UI_COLORS["text"], 25, bold=True)
        arcade.draw_text(region, 450, 525, UI_COLORS["muted"], 12, bold=True)
        arcade.draw_text(description, 450, 190, UI_COLORS["text"], 14)

        draw_button_group(self.gdynia, self.hel, self.rosyth, self.malta, self.back)
        self.manager.draw()


HISTORICAL_COMMANDERS = {
    "ORP Orzeł": ["Henryk Kłoczkowski", "Jan Grudziński"],
    "ORP Sęp": ["Władysław Salamon"],
    "ORP Wilk": [
        "Aleksander Mohuczy", "Brunon Jabłoński", "Władysław Salamon",
        "Bogusław Krawczyk", "Borys Karnicki"
    ],
    "ORP Sokół": [
        "Borys Karnicki", "Jerzy Koziołkowski",
        "Bolesław Romanowski", "Tadeusz Bernas"
    ],
    "ORP Dzik": ["Bolesław Romanowski", "Andrzej Kłopotowski"],
    "ORP Jastrząb": ["Bolesław Romanowski"],
    "ORP Ryś": [],
}


class CaptainSelection(arcade.View):
    """Wybór historycznego dowódcy lub wpisanie własnego kapitana."""

    def __init__(self, game_data: GameData):
        super().__init__()
        self.game_data = game_data
        self.manager = arcade.gui.UIManager()
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        self.layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=14,
            x=(WIDTH - 360) // 2,
            y=215
        )
        self.name_input = arcade.gui.UIInputText(
            width=350, height=45, text=self.game_data.captain or "",
            font_size=20, text_color=arcade.color.BLACK
        )
        self.historical_commanders = HISTORICAL_COMMANDERS.get(self.game_data.boat, [])
        self.commander_index = -1
        self.historical_button = make_button(text="Next historical commander", width=350)
        self.save_button = make_button(text="Save captain", width=350)
        self.back_button = make_button(text="Back", width=350)
        self.message = ""

        @self.historical_button.event("on_click")
        def on_historical(event):
            if not self.historical_commanders:
                self.message = "Brak potwierdzonej listy dla tego okrętu. Wpisz nazwisko ręcznie."
                return
            self.commander_index = (self.commander_index + 1) % len(self.historical_commanders)
            self.name_input.text = self.historical_commanders[self.commander_index]
            self.message = "Wybrano historycznego dowódcę. Zapisz wybór."

        @self.save_button.event("on_click")
        def on_save(event):
            name = self.name_input.text.strip()
            if name:
                self.game_data.captain = name
                self.window.show_view(GameCreation(self.game_data))

        @self.back_button.event("on_click")
        def on_back(event):
            self.window.show_view(GameCreation(self.game_data))

        self.layout.add(self.name_input)
        self.layout.add(self.historical_button)
        self.layout.add(self.save_button)
        self.layout.add(self.back_button)
        self.layout.do_layout()
        self.manager.add(self.layout)

    def on_show_view(self):
        self.manager.enable()

    def on_hide_view(self):
        self.manager.disable()

    def on_draw(self):
        self.clear()
        arcade.draw_texture_rect(
            self.background, arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )
        arcade.draw_text(
            f"Dowódca jednostki: {self.game_data.boat or 'najpierw wybierz okręt'}",
            WIDTH // 2, 630, arcade.color.NAVY_BLUE, 20, anchor_x="center"
        )
        arcade.draw_text(
            "Wpisz nazwisko albo przejrzyj historycznych dowódców tej jednostki",
            WIDTH // 2, 595, arcade.color.NAVY_BLUE, 16, anchor_x="center"
        )
        arcade.draw_text(
            "Dowódcy mogli obejmować okręt w różnych okresach — lista nie zastępuje wyboru daty kampanii.",
            WIDTH // 2, 565, arcade.color.NAVY_BLUE, 12, anchor_x="center"
        )
        draw_button_group(self.historical_button, self.save_button, self.back_button)
        self.manager.draw()
        if self.message:
            arcade.draw_text(self.message, WIDTH // 2, 150, (150, 35, 35, 255),
                             14, anchor_x="center")


class GameView(arcade.View):
    """Główny ekran nawigacyjny i podstawowa symulacja ruchu okrętu."""

    def __init__(self, data: GameData):
        super().__init__()
        self.data = data
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        self.pressed_keys = set()
        self.speed_level = 0
        self.max_speed = float(data.speed[0]) if data.speed else 0.0
        self.depth_step = 5.0
        self.scene_time = 0.0
        self.renderer = None
        self.renderer_error = None
        self.interior_renderer = None
        self.interior_error = None
        self.interior_active = False
        self.interior_mode = "first"
        self.engine_warning_timer = 0.0

    def on_show_view(self):
        arcade.set_background_color((5, 22, 35))
        if self.renderer is None and self.renderer_error is None:
            try:
                self.renderer = Submarine3DRenderer(self.window)
            except Exception as error:
                self.renderer_error = str(error)
                print(f"Nie udało się uruchomić renderera 3D: {error}")
        if self.interior_renderer is None:
            try:
                self.interior_renderer = SubmarineInteriorRenderer(self.window, self.data)
            except Exception as error:
                self.interior_error = str(error)
                print(f"Nie udało się uruchomić renderera wnętrza: {error}")

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.interior_active and self.interior_renderer:
            self.interior_renderer.on_mouse_drag(x, y, dx, dy, buttons, modifiers)
        elif self.renderer:
            self.renderer.on_mouse_drag(x, y, dx, dy, buttons, modifiers)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.interior_active and self.interior_renderer:
            self.interior_renderer.on_mouse_scroll(x, y, scroll_x, scroll_y)
        elif self.renderer:
            self.renderer.on_mouse_scroll(x, y, scroll_x, scroll_y)

    def on_key_press(self, symbol, modifiers):
        movement_keys = (
            arcade.key.UP, arcade.key.DOWN, arcade.key.LEFT, arcade.key.RIGHT,
            arcade.key.W, arcade.key.A, arcade.key.S, arcade.key.D
        )
        if symbol in movement_keys:
            self.pressed_keys.add(symbol)
            return

        if symbol == arcade.key.ESCAPE:
            if self.interior_active:
                self.interior_active = False
            else:
                self.window.show_view(GameCreation(self.data))
        elif symbol == arcade.key.I:
            if self.interior_renderer:
                self.interior_active = not self.interior_active
            else:
                self.interior_error = self.interior_error or "Renderer wnętrza nie został uruchomiony."

        elif symbol == arcade.key.R:
            if self.interior_active and self.interior_renderer:
                self.interior_renderer.reset_camera()
            elif self.renderer:
                self.renderer.reset_camera()
        elif not self.interior_active and symbol == arcade.key.G:
            engines = self.data.interior_systems["engines"]
            if engines == "PRACUJĄ":
                self.data.interior_systems["engines"] = "ZATRZYMANE"
                self.speed_level = 0
            else:
                self.data.interior_systems["engines"] = "PRACUJĄ"
                self.speed_level = 1

        elif symbol == arcade.key.F and self.interior_active and self.interior_renderer:
            previous_engine_state = self.data.interior_systems["engines"]
            self.interior_renderer.interact()
            if self.data.interior_systems["engines"] == "ZATRZYMANE":
                self.speed_level = 0
            elif previous_engine_state != "PRACUJĄ":
                self.speed_level = 1
        elif (self.interior_active and self.interior_mode == "cutaway"
              and self.interior_renderer and symbol in (
                  arcade.key.KEY_1, arcade.key.KEY_2, arcade.key.KEY_3,
                  arcade.key.KEY_4, arcade.key.KEY_5
              )):
            self.interior_renderer.select_station(symbol - arcade.key.KEY_1)
        elif symbol == arcade.key.TAB and self.interior_renderer:
            self.interior_mode = "cutaway" if self.interior_mode == "first" else "first"
            self.interior_renderer.set_mode(self.interior_mode)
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
        elif not self.interior_active and symbol == arcade.key.Q:
            self.data.depth = max(0, self.data.depth - self.depth_step)
        elif not self.interior_active and symbol == arcade.key.E:
            self.data.depth += self.depth_step

    def on_key_release(self, symbol, modifiers):
        self.pressed_keys.discard(symbol)

    def on_update(self, delta_time):
        self.scene_time += delta_time
        self.data.game_minutes += delta_time
        self.engine_warning_timer = max(0.0, self.engine_warning_timer - delta_time)
        if self.interior_active and self.interior_renderer:
            self.interior_renderer.update(delta_time, self.pressed_keys)
            return
        current_speed = self.max_speed * self.speed_level / 4

        turn_input = 0
        throttle_input = 0
        if arcade.key.A in self.pressed_keys or arcade.key.LEFT in self.pressed_keys:
            turn_input += 1
        if arcade.key.D in self.pressed_keys or arcade.key.RIGHT in self.pressed_keys:
            turn_input -= 1
        if arcade.key.W in self.pressed_keys or arcade.key.UP in self.pressed_keys:
            throttle_input += 1
        if arcade.key.S in self.pressed_keys or arcade.key.DOWN in self.pressed_keys:
            throttle_input -= 1

        if turn_input or throttle_input:
            if self.data.interior_systems["engines"] != "PRACUJĄ":
                self.engine_warning_timer = max(self.engine_warning_timer, 1.0)
                return
            if self.speed_level <= 0:
                return

            # Ster kierunku działa mocniej przy większej prędkości.
            speed_ratio = current_speed / max(1.0, self.max_speed)
            turn_rate = 24.0 * max(0.25, speed_ratio)
            self.data.heading_degrees = (
                self.data.heading_degrees + turn_input * turn_rate * delta_time
            ) % 360

            if throttle_input:
                distance_nm = current_speed * delta_time / 60 * throttle_input
                heading = math.radians(self.data.heading_degrees)
                self.data.position_x_nm += math.cos(heading) * distance_nm
                self.data.position_y_nm -= math.sin(heading) * distance_nm

    def draw_navigation_map(self):
        map_x, map_y, map_width, map_height = 45, 145, 750, 440
        draw_panel(map_x, map_y, map_width, map_height)
        left, right = map_x + 18, map_x + map_width - 18
        bottom, top = map_y + 18, map_y + map_height - 18
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (9, 43, 58, 255))

        for x in range(int(left + 50), int(right), 50):
            arcade.draw_line(x, bottom, x, top, (35, 83, 96, 180), 1)
        for y in range(int(bottom + 50), int(top), 50):
            arcade.draw_line(left, y, right, y, (35, 83, 96, 180), 1)

        center_x = (left + right) / 2
        center_y = (bottom + top) / 2
        boat_x = center_x + self.data.position_x_nm * 5
        boat_y = center_y + self.data.position_y_nm * 5
        boat_x = max(left + 12, min(right - 12, boat_x))
        boat_y = max(bottom + 12, min(top - 12, boat_y))

        arcade.draw_circle_outline(center_x, center_y, 7, (235, 205, 105, 255), 2)
        arcade.draw_line(center_x - 12, center_y, center_x + 12, center_y, (235, 205, 105, 180), 1)
        arcade.draw_line(center_x, center_y - 12, center_x, center_y + 12, (235, 205, 105, 180), 1)

        arcade.draw_triangle_filled(
            boat_x, boat_y + 13,
            boat_x - 9, boat_y - 9,
            boat_x + 9, boat_y - 9,
            (230, 235, 220, 255)
        )
        arcade.draw_text("N", right - 18, top - 22, UI_COLORS["text"], 13, anchor_x="center")
        arcade.draw_text("MAPA NAWIGACYJNA  |  1 kratka = 10 Mm", left + 12, top - 22, UI_COLORS["text"], 13)
        arcade.draw_text(
            f"X: {self.data.position_x_nm:+.2f} Mm    Y: {self.data.position_y_nm:+.2f} Mm",
            left + 12, bottom + 7, UI_COLORS["muted"], 12
        )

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

    def on_draw(self):
        self.clear()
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
            arcade.draw_text(mode_title, 50, 95, UI_COLORS["text"], 19, bold=True)
            if self.interior_mode == "first":
                room = self.interior_renderer._room_name()
                arcade.draw_text(f"{room}   |   WASD: ruch   |   Mysz: rozglądanie   |   F: interakcja",
                                 50, 63, UI_COLORS["muted"], 12)
                systems = self.data.interior_systems
                status_text = (
                    f"NAWIGACJA: {systems['navigation']}   |   PERYSKOP: {systems['periscope']}   |   "
                    f"SILNIKI: {systems['engines']}   |   RADIO: {systems['radio']}   |   TORPEDY: {systems['torpedoes']}"
                )
                arcade.draw_text(status_text, 50, 42, UI_COLORS["text"], 10)
                nearby_name, _ = self.interior_renderer._nearby_station()
                if nearby_name:
                    arcade.draw_text(f"F — obsługa: {nearby_name}", WIDTH // 2, 150,
                                     (255, 220, 145, 255), 14, anchor_x="center", bold=True)
                if self.interior_renderer.message_timer > 0:
                    arcade.draw_text(self.interior_renderer.message, WIDTH // 2, 175,
                                     (255, 220, 145, 255), 14, anchor_x="center", bold=True)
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
            arcade.draw_text("TAB: zmień widok   |   R: reset kamery   |   I: przełącz wnętrze   |   ESC: powrót",
                             1225, 63, UI_COLORS["text"], 12, anchor_x="right")
            return
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (4, 17, 29, 255))
        arcade.draw_text(
            "ORZEŁ — CENTRUM NAWIGACYJNE",
            WIDTH // 2, 665, UI_COLORS["text"], 27,
            anchor_x="center", bold=True
        )
        arcade.draw_text(
            f"{self.data.boat}  |  Kapitan: {self.data.captain}  |  Port: {self.data.starting_port}",
            WIDTH // 2, 628, UI_COLORS["muted"], 15, anchor_x="center"
        )

        if self.renderer:
            try:
                self.renderer.draw(
                    self.data.depth,
                    position=(
                        self.data.position_x_nm * 10.0,
                        self.data.position_y_nm * 10.0
                    ),
                    heading=math.radians(self.data.heading_degrees)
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

        draw_panel(825, 145, 410, 440)
        arcade.draw_text("PARAMETRY OKRĘTU", 850, 545, UI_COLORS["text"], 19, bold=True)
        if self.engine_warning_timer > 0:
            arcade.draw_text("SILNIKI SĄ ZATRZYMANE — naciśnij G albo uruchom je w maszynowni (I, potem F)",
                             1030, 190, (255, 190, 110, 255), 12, anchor_x="center")
        current_speed = self.max_speed * self.speed_level / 4
        elapsed_hours = int(self.data.game_minutes // 60)
        elapsed_minutes = int(self.data.game_minutes % 60)

        status_rows = (
            (495, "Prędkość", f"{current_speed:.1f} / {self.max_speed:.1f} w."),
            (450, "Zanurzenie", f"{self.data.depth:.0f} m"),
            (405, "Czas misji", f"{elapsed_hours:02d}:{elapsed_minutes:02d}"),
            (360, "Wyporność", f"{self.data.water_displacement[0]} / {self.data.water_displacement[1]} t"),
            (315, "Torpedy", f"{self.data.torpedos_in_magazine}/{self.data.max_torpedo_in_magazine}"),
            (270, "Załoga", f"{len(self.data.crew)}/{self.data.crew_capacity}"),
            (225, "Silniki", self.data.interior_systems["engines"]),
        )
        for y, label, value in status_rows:
            arcade.draw_text(label, 850, y, UI_COLORS["muted"], 14)
            arcade.draw_text(value, 1205, y, UI_COLORS["text"], 15, anchor_x="right")

        draw_panel(45, 35, 1190, 85)
        arcade.draw_text(
            "W/S: NAPRZÓD / WSTECZ     A/D: STER     G: SILNIKI     1–4: PRĘDKOŚĆ     KAMERA: MYSZ     R: RESET     Q/E: ZANURZENIE     I: WNĘTRZE",
            WIDTH // 2, 83, UI_COLORS["text"], 15, anchor_x="center", bold=True
        )
        arcade.draw_text(
            f"Silniki: {self.data.interior_systems['engines']}   |   Prędkość: {current_speed:.1f} w.   |   Kurs: {self.data.heading_degrees:05.1f}°   |   Pozycja: {self.data.position_x_nm:+.2f}, {self.data.position_y_nm:+.2f} Mm   |   0 = stop",
            WIDTH // 2, 55, UI_COLORS["muted"], 12, anchor_x="center"
        )


class Settings(arcade.View):
    def __init__(self):
        self.volume = 100
        keybinds = {}
def main():  # Główna funkcja uruchamiająca aplikację
    window = arcade.Window(WIDTH, HEIGHT, TITLE)
    menu_view = MainMenu()
    window.show_view(menu_view)
    arcade.run()


if __name__ == "__main__":
    main()