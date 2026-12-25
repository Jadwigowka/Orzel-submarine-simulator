# Importy
import math
import copy
import arcade
import arcade.gui
from submarine_3d import Submarine3DRenderer, UNITS_PER_NM
from submarine_interior import SubmarineInteriorRenderer
from game_core import GameData, compass_degrees, advance_navigation, advance_systems, advance_sonar, advance_torpedoes, set_engine_state, set_propulsion_mode, set_sonar_mode, trigger_active_sonar, select_sonar_target, fire_torpedo
from historical_data import HISTORICAL_COMMANDERS, commander_matches_boat
from save_system import save_game, load_game, SaveError, MAX_CAPTAIN_LENGTH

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
        def on_load_game(event):
            try:
                game_data = load_game()
            except SaveError as error:
                print(f"Nie udało się wczytać kampanii: {error}")
                return
            self.window.show_view(GameView(game_data))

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


class CaptainSelection(arcade.View):
    """Archiwalna kartoteka personalna dowódców okrętu."""

    def __init__(self, game_data: GameData):
        super().__init__()
        self.game_data = game_data
        self.manager = arcade.gui.UIManager()
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        self.historical_commanders = HISTORICAL_COMMANDERS.get(self.game_data.boat, [])
        self.commander_index = -1
        self.message = ""
        self.name_input = arcade.gui.UIInputText(
            width=330, height=42, text=self.game_data.captain or "",
            font_size=18, text_color=arcade.color.BLACK
        )
        self.historical_button = make_button(text="NASTĘPNY OFICER", width=330, height=46)
        self.test_button = make_button(text="TEST KARTY", width=330, height=46)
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

        @self.test_button.event("on_click")
        def on_test(event):
            # Test prezentacji nie zmienia danych kampanii ani wybranego dowódcy.
            if not self.historical_commanders:
                self.message = "TEST: kartoteka działa. Brak historycznych danych dla tej jednostki."
                return
            sample = self.historical_commanders[0]
            self.name_input.text = sample
            self.commander_index = 0
            self.message = "TEST: przykładowa karta oficera. Kampania nie została zmieniona."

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
        self.layout.add(self.test_button)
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
        arcade.draw_text(
            selected_name.upper(), 455, 438, UI_COLORS["text"], 25, bold=True
        )
        arcade.draw_text("STOPIEŃ / FUNKCJA", 455, 385, UI_COLORS["muted"], 11)
        arcade.draw_text(
            "OFICER MARYNARKI WOJENNEJ  •  DOWÓDCA",
            455, 357, UI_COLORS["text"], 15
        )
        arcade.draw_text("PRZYDZIAŁ", 455, 310, UI_COLORS["muted"], 11)
        arcade.draw_text(
            self.game_data.boat or "Nie przypisano", 455, 283,
            UI_COLORS["text"], 16
        )
        arcade.draw_text("STATUS AKT", 455, 235, UI_COLORS["muted"], 11)
        arcade.draw_text(
            "DANE HISTORYCZNE — WERYFIKACJA W TOKU",
            455, 208, (222, 194, 126, 255), 12
        )

        draw_button_group(
            self.historical_button, self.test_button,
            self.save_button, self.back_button
        )
        self.manager.draw()
        arcade.draw_text(
            "DANE BIOGRAFICZNE I FOTOGRAFIE BĘDĄ DODAWANE WYŁĄCZNIE ZE ŹRÓDEŁ ARCHIWALNYCH",
            WIDTH // 2, 75, UI_COLORS["muted"], 10, anchor_x="center"
        )
        if self.message:
            arcade.draw_text(
                self.message, WIDTH // 2, 40, (238, 210, 145, 255),
                12, anchor_x="center"
            )


class GameView(arcade.View):
    """Główny ekran nawigacyjny i podstawowa symulacja ruchu okrętu."""

    def __init__(self, data: GameData):
        super().__init__()
        self.data = data
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        self.pressed_keys = set()
        # Zachowaj nastawę prędkości z wczytanej kampanii.
        self.speed_level = data.speed_level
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
        self.map_active = False
        self.mouse_captured = False
        self.map_message = 'Kliknij mapę, aby wyznaczyć punkt trasy.'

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
        if self.interior_active and self.interior_renderer:
            self.interior_renderer.on_mouse_motion(x, y, dx, dy)
        elif self.renderer:
            self.renderer.on_mouse_motion(x, y, dx, dy)

    def on_mouse_drag(self, x, y, dx, dy, buttons, modifiers):
        if self.map_active:
            return
        if self.interior_active and self.interior_renderer:
            self.interior_renderer.on_mouse_drag(x, y, dx, dy, buttons, modifiers)
        elif self.renderer:
            self.renderer.on_mouse_drag(x, y, dx, dy, buttons, modifiers)

    def on_mouse_scroll(self, x, y, scroll_x, scroll_y):
        if self.map_active:
            return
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
            if not self.map_active:
                self.pressed_keys.add(symbol)
                if (symbol in (arcade.key.W, arcade.key.UP) and not self.interior_active
                        and self.speed_level == 0
                        and self.data.interior_systems["engines"] == "PRACUJĄ"):
                    self.speed_level = 1
            return

        if symbol == arcade.key.F5:
            try:
                path = save_game(self.data)
                print(f"Zapisano kampanię: {path}")
            except (SaveError, OSError) as error:
                print(f"Nie udało się zapisać kampanii: {error}")
            return

        if symbol == arcade.key.ESCAPE:
            if self.map_active:
                self.map_active = False
                self._set_mouse_capture(True)
            elif self.interior_active:
                self.interior_active = False
                self.pressed_keys.clear()
            else:
                self._set_mouse_capture(False)
                self.window.show_view(GameCreation(self.data))
        elif not self.interior_active and symbol == arcade.key.M:
            self.map_active = not self.map_active
            self.pressed_keys.clear()
            self._set_mouse_capture(not self.map_active)
        elif not self.interior_active and symbol == arcade.key.P:
            if self.data.waypoint_x_nm is None or self.data.waypoint_y_nm is None:
                self.map_message = 'Najpierw kliknij punkt docelowy na mapie (M).'
            elif self.data.interior_systems['engines'] != 'PRACUJĄ':
                self.map_message = 'Autopilot wymaga uruchomionych silników (G).'
            else:
                self.data.autopilot = not self.data.autopilot
                if self.data.autopilot and self.data.speed_level == 0:
                    self.data.speed_level = 2
                self.map_message = 'AUTOPILOT WŁĄCZONY' if self.data.autopilot else 'AUTOPILOT WYŁĄCZONY'
        elif symbol == arcade.key.I:
            if self.interior_renderer:
                self.interior_active = not self.interior_active
                self.pressed_keys.clear()
                if self.map_active:
                    self.map_active = False
                    self._set_mouse_capture(True)
            else:
                self.interior_error = self.interior_error or "Renderer wnętrza nie został uruchomiony."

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
            target = select_sonar_target(self.data)
            self.map_message = self.data.last_torpedo_message
        elif not self.interior_active and symbol == arcade.key.SPACE:
            fire_torpedo(self.data)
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
            self.data.ballast_level = max(0.0, self.data.ballast_level - 5.0)
        elif not self.interior_active and symbol == arcade.key.E:
            self.data.ballast_level = min(100.0, self.data.ballast_level + 5.0)

    def on_key_release(self, symbol, modifiers):
        self.pressed_keys.discard(symbol)

    def on_mouse_press(self, x, y, button, modifiers):
        if not self.map_active or button != arcade.MOUSE_BUTTON_LEFT:
            return
        left, right, bottom, top = 105, 1175, 105, 615
        if not (left <= x <= right and bottom <= y <= top):
            return
        self.data.waypoint_x_nm = ((x - left) / (right - left) - 0.5) * 100.0
        self.data.waypoint_y_nm = ((y - bottom) / (top - bottom) - 0.5) * 48.0
        self.data.autopilot = False
        self.map_message = f'Punkt trasy: X {self.data.waypoint_x_nm:+.1f} Mm, Y {self.data.waypoint_y_nm:+.1f} Mm. Naciśnij P, aby włączyć autopilota.'

    def on_update(self, delta_time):
        self.scene_time += delta_time
        self.data.game_minutes += delta_time / 60.0
        self.engine_warning_timer = max(0.0, self.engine_warning_timer - delta_time)
        advance_systems(self.data, delta_time)
        advance_sonar(self.data, delta_time)
        advance_torpedoes(self.data, delta_time)
        if self.interior_active and self.interior_renderer:
            self.interior_renderer.update(delta_time, self.pressed_keys)
        turn_input = 0
        throttle_input = 0
        if self.data.autopilot and self.data.waypoint_x_nm is not None:
            dx = self.data.waypoint_x_nm - self.data.position_x_nm
            dy = self.data.waypoint_y_nm - self.data.position_y_nm
            distance = math.hypot(dx, dy)
            if distance < 0.25:
                self.data.autopilot = False
                self.data.waypoint_x_nm = None
                self.data.waypoint_y_nm = None
                self.speed_level = 0
                self.map_message = 'PUNKT TRASY OSIĄGNIĘTY.'
            else:
                desired_heading = math.degrees(math.atan2(-dy, dx)) % 360.0
                error = (desired_heading - self.data.heading_degrees + 180.0) % 360.0 - 180.0
                turn_input = 1 if error > 2.0 else -1 if error < -2.0 else 0
                throttle_input = 1
        # We wnętrzu klawisze ruchu sterują postacią, a okręt płynie dalej.
        if not self.data.autopilot and not self.interior_active:
            # Kąt świata rośnie zgodnie z ruchem wskazówek zegara (na sterburtę).
            if arcade.key.A in self.pressed_keys or arcade.key.LEFT in self.pressed_keys:
                turn_input -= 1
            if arcade.key.D in self.pressed_keys or arcade.key.RIGHT in self.pressed_keys:
                turn_input += 1
            if arcade.key.W in self.pressed_keys or arcade.key.UP in self.pressed_keys:
                throttle_input += 1
            if arcade.key.S in self.pressed_keys or arcade.key.DOWN in self.pressed_keys:
                throttle_input -= 1

        # WASD i strzałki są alternatywnymi klawiszami tych samych osi.
        # Jednoczesne wciśnięcie obu wariantów nie może przekazać wartości 2.
        turn_input = (turn_input > 0) - (turn_input < 0)
        throttle_input = (throttle_input > 0) - (throttle_input < 0)

        # Telegraf napędza okręt naprzód bez trzymania W; S daje bieg wstecz.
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

    def draw_tactical_map(self):
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (7, 22, 30, 255))
        arcade.draw_text('MAPA NAWIGACYJNA', WIDTH // 2, 675, UI_COLORS['text'], 25, anchor_x='center', bold=True)
        left, right, bottom, top = 105, 1175, 105, 615
        arcade.draw_lrbt_rectangle_filled(left, right, bottom, top, (12, 48, 57, 255))
        for i in range(11):
            x = left + i * (right-left) / 10
            arcade.draw_line(x, bottom, x, top, (57, 91, 91, 180), 1)
        for value in range(-20, 21, 10):
            y = bottom + (value + 24.0) / 48.0 * (top-bottom)
            arcade.draw_line(left, y, right, y, (57, 91, 91, 180), 1)
        arcade.draw_lrbt_rectangle_outline(left, right, bottom, top, (170, 190, 177, 255), 2)
        def project(px, py):
            return left + (px + 50.0) / 100.0 * (right-left), bottom + (py + 24.0) / 48.0 * (top-bottom)
        sx, sy = project(self.data.position_x_nm, self.data.position_y_nm)
        heading = math.radians(self.data.heading_degrees)
        hx, hy = sx + math.cos(heading) * 28, sy - math.sin(heading) * 28
        arcade.draw_line(sx, sy, hx, hy, (245, 220, 145, 255), 3)
        arcade.draw_circle_filled(sx, sy, 8, (238, 235, 210, 255))
        arcade.draw_circle_outline(sx, sy, 13, (12, 18, 22, 255), 2)
        detected_contacts = [contact for contact in self.data.sonar_contacts if contact.get("detected")]
        for contact in detected_contacts:
            cx, cy = project(float(contact["x_nm"]), float(contact["y_nm"]))
            if left <= cx <= right and bottom <= cy <= top:
                is_escort = contact["kind"] == "ESCORT"
                contact_color = (230, 105, 92, 255) if is_escort else (110, 220, 165, 255)
                arcade.draw_circle_filled(cx, cy, 6, contact_color)
                arcade.draw_circle_outline(cx, cy, 10, contact_color, 2)
                if contact["id"] == self.data.selected_target_id:
                    arcade.draw_circle_outline(cx, cy, 16, (255, 220, 125, 255), 3)
                arcade.draw_text(contact["id"], cx + 12, cy + 7, contact_color, 10)
                contact_heading = math.radians(float(contact["course"]))
                arcade.draw_line(cx, cy, cx + math.cos(contact_heading) * 18,
                                 cy - math.sin(contact_heading) * 18, contact_color, 2)
        for torpedo in self.data.active_torpedoes:
            tx, ty = project(float(torpedo["x_nm"]), float(torpedo["y_nm"]))
            if left <= tx <= right and bottom <= ty <= top:
                arcade.draw_circle_filled(tx, ty, 4, (255, 220, 105, 255))
                course = math.radians(float(torpedo["course"]))
                arcade.draw_line(tx, ty, tx + math.cos(course) * 13,
                                 ty - math.sin(course) * 13, (255, 220, 105, 255), 2)
        distance = 0.0
        if self.data.waypoint_x_nm is not None and self.data.waypoint_y_nm is not None:
            wx, wy = project(self.data.waypoint_x_nm, self.data.waypoint_y_nm)
            arcade.draw_line(sx, sy, wx, wy, (220, 185, 105, 220), 2)
            arcade.draw_circle_outline(wx, wy, 10, (245, 205, 115, 255), 3)
            arcade.draw_line(wx-14, wy, wx+14, wy, (245, 205, 115, 255), 2)
            arcade.draw_line(wx, wy-14, wx, wy+14, (245, 205, 115, 255), 2)
            distance = math.hypot(self.data.waypoint_x_nm-self.data.position_x_nm, self.data.waypoint_y_nm-self.data.position_y_nm)
        for i in range(11):
            x = left + i * (right-left) / 10
            arcade.draw_text(str(i*10-50), x, 83, UI_COLORS['muted'], 9, anchor_x='center')
        for value in range(-20, 21, 10):
            y = bottom + (value + 24.0) / 48.0 * (top-bottom)
            arcade.draw_text(str(value), 75, y-4, UI_COLORS['muted'], 9, anchor_x='center')
        arcade.draw_text('X [Mm]', right, 83, UI_COLORS['muted'], 10, anchor_x='right')
        arcade.draw_text('Y [Mm]', 75, top+8, UI_COLORS['muted'], 10, anchor_x='center')
        current_speed = self.max_speed * self.speed_level / 4
        autopilot_label = 'WŁĄCZONY' if self.data.autopilot else 'WYŁĄCZONY'
        sonar_label = "PASYWNY" if self.data.sonar_mode == "PASSIVE" else "WYŁĄCZONY"
        detected_count = len(detected_contacts)
        if self.data.self_detectable_timer > 0:
            sonar_label += " | NASZ OKRĘT MOŻE BYĆ WYKRYTY"
        selected_target = next((contact for contact in detected_contacts
                                if contact["id"] == self.data.selected_target_id), None)
        target_solution = "CEL: BRAK"
        if selected_target is not None:
            dx = float(selected_target["x_nm"]) - self.data.position_x_nm
            dy = float(selected_target["y_nm"]) - self.data.position_y_nm
            target_range = math.hypot(dx, dy)
            target_bearing = math.degrees(math.atan2(-dy, dx)) % 360.0
            relative_bearing = (target_bearing - self.data.heading_degrees + 180.0) % 360.0 - 180.0
            target_solution = f"CEL {selected_target['id']} | DYSTANS {target_range:.1f} Mm | NAMIAR {compass_degrees(target_bearing):03.0f}° | KĄT WZGLĘDNY {relative_bearing:+.0f}°"
        arcade.draw_text(f'{self.data.boat} | KURS {compass_degrees(self.data.heading_degrees):05.1f}° | {current_speed:.1f} w. | ZANURZENIE {self.data.depth:.0f} m', WIDTH//2, 645, UI_COLORS['muted'], 13, anchor_x='center')
        arcade.draw_text(target_solution + f" | TORPEDY W BIEGU: {len(self.data.active_torpedoes)}", WIDTH//2, 625, UI_COLORS['text'], 11, anchor_x='center')
        arcade.draw_text(f'AUTOPILOT: {autopilot_label} | SONAR: {sonar_label} | KONTAKTY: {detected_count} | DO CELU: {distance:.1f} Mm | {self.map_message} | {self.data.last_torpedo_message}', WIDTH//2, 55, UI_COLORS['text'], 10, anchor_x='center')
        arcade.draw_text('LPM: TRASA   P: AUTOPILOT   H: SONAR   J: PING   T: WYBIERZ CEL   SPACJA: STRZAŁ   M: POWRÓT', WIDTH//2, 28, UI_COLORS['muted'], 11, anchor_x='center')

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
        if self.map_active and not self.interior_active:
            self.draw_tactical_map()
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
                # Mapa: +Y to północ; scena 3D: +Z to południe. Stąd zmiana znaków.
                self.renderer.draw(
                    self.data.depth,
                    position=(
                        self.data.position_x_nm * UNITS_PER_NM,
                        -self.data.position_y_nm * UNITS_PER_NM
                    ),
                    heading=-math.radians(self.data.heading_degrees)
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
                             1030, 153, (255, 190, 110, 255), 11, anchor_x="center")
        current_speed = self.max_speed * self.speed_level / 4
        elapsed_hours = int(self.data.game_minutes // 60)
        elapsed_minutes = int(self.data.game_minutes % 60)

        detected_count = sum(1 for contact in self.data.sonar_contacts if contact.get("detected"))
        sonar_status = "PASYWNY" if self.data.sonar_mode == "PASSIVE" else "WYŁĄCZONY"
        if self.data.self_detectable_timer > 0:
            sonar_status += " | EMITUJESZ"
        status_rows = (
            (495, "Prędkość", f"{current_speed:.1f} / {self.max_speed:.1f} w."),
            (460, "Zanurzenie", f"{self.data.depth:.0f} m"),
            (425, "Czas misji", f"{elapsed_hours:02d}:{elapsed_minutes:02d}"),
            (390, "Torpedy", f"{self.data.torpedos_in_magazine}/{self.data.max_torpedo_in_magazine}"),
            (355, "Paliwo / bateria", f"{self.data.fuel_percent:.0f}% / {self.data.battery_percent:.0f}%"),
            (320, "Tlen / morale", f"{self.data.oxygen_percent:.0f}% / {self.data.crew_morale:.0f}%"),
            (285, "Kadłub / balast / zalanie", f"{self.data.hull_integrity:.0f}% / {self.data.ballast_level:.0f}% / {self.data.flooding_percent:.0f}%"),
            (250, "Załoga", f"{len(self.data.crew)}/{self.data.crew_capacity}"),
            (215, "Napęd", ("ELEKTRYCZNY" if self.data.electric_motor else "DIESEL") + " | " + self.data.interior_systems["engines"]),
            (180, "Sonar / kontakty", f"{sonar_status} / {detected_count}"),
        )
        for y, label, value in status_rows:
            arcade.draw_text(label, 850, y, UI_COLORS["muted"], 14)
            arcade.draw_text(value, 1205, y, UI_COLORS["text"], 15, anchor_x="right")

        draw_panel(45, 35, 1190, 85)
        arcade.draw_text(
            "W/S: NAPRZÓD / WSTECZ     A/D: STER     G: SILNIKI     V: DIESEL/ELEKTRYCZNY     F5: ZAPIS     1–4: PRĘDKOŚĆ     M: MAPA     P: AUTOPILOT     Q/E: BALAST     H: SONAR     J: PING     T: CEL     SPACJA: TORPEDA     I: WNĘTRZE",
            WIDTH // 2, 83, UI_COLORS["text"], 12, anchor_x="center", bold=True
        )
        arcade.draw_text(
            f"Silniki: {self.data.interior_systems['engines']}   |   Prędkość: {current_speed:.1f} w.   |   Kurs: {compass_degrees(self.data.heading_degrees):05.1f}°   |   Pozycja: {self.data.position_x_nm:+.2f}, {self.data.position_y_nm:+.2f} Mm   |   0 = stop",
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