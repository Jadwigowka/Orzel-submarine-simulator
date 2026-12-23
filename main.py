# Importy
import sys
import random
import arcade
import arcade.gui
from arcade import Window
from arcade.color import NAVY_BLUE
from arcade.types import RGBOrA255

# Importy

# Zmienne
WIDTH = 1280  # Szerokość
HEIGHT = 720  # Wyskość
TITLE = "Orzeł - The Submarine Simulator"  # Tytuł okna
# Zmienne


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

class MainMenu(arcade.View):  # główne menu
    def __init__(self):  # inicjalizacja
        super().__init__()
        self.manager = arcade.gui.UIManager()
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")  # Załadowania tła
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=20,
            x=(WIDTH - 250) // 2,
            y=(HEIGHT - 250) // 2
        )

        self.new_game_button = arcade.gui.UIFlatButton(text="NEW GAME", width=250)  # Przycisk nowej gry
        self.load_game_button = arcade.gui.UIFlatButton(text="LOAD GAME", width=250)  # Przycisk wczytywania gry
        self.exit_button = arcade.gui.UIFlatButton(text="EXIT", width=250)  # Przycisk wyjścia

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

        self.manager.draw()
        arcade.draw_text(
            TITLE,
            WIDTH // 2,
            650,
            arcade.color.NAVY_BLUE,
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
            space_between=20,
            x=(WIDTH - 250) // 2,
            y=(HEIGHT - 250) // 2
        )

        self.select_boat = arcade.gui.UIFlatButton(text="Select boat", width=250)  # Wybór łodzi
        self.select_starting_port = arcade.gui.UIFlatButton(text="Select starting port", width=250)  # Wybór portu
        self.select_difficulty = arcade.gui.UIFlatButton(text="Select difficulty", width=250)  # Wybór trudności
        self.Captain_selection = arcade.gui.UIFlatButton(text="Captain Selection", width=250)  # Wybór kapitana
        self.start_mission_button = arcade.gui.UIFlatButton(text="START MISSION", width=250)
        self.back_button = arcade.gui.UIFlatButton(text="Back", width=250)  # Powrót do menu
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
            WIDTH // 2, 650, arcade.color.NAVY_BLUE, 24, anchor_x="center"
        )
        arcade.draw_text(
            f"Port: {port}   Kapitan: {captain}   Trudność: {self.game_data.difficulty}",
            WIDTH // 2, 610, arcade.color.NAVY_BLUE, 18, anchor_x="center"
        )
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
        self.fade_speed = 500
        self.current_boat = None

        self.game_data = game_data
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
            x=100,
            y=(HEIGHT - 500) // 2
        )

        # Przyciski okrętów
        self.orzel = arcade.gui.UIFlatButton(text="ORP Orzeł", width=130)
        self.sep = arcade.gui.UIFlatButton(text="ORP Sęp", width=130)
        self.wilk = arcade.gui.UIFlatButton(text="ORP Wilk", width=130)
        self.sokol = arcade.gui.UIFlatButton(text="ORP Sokół", width=130)
        self.dzik = arcade.gui.UIFlatButton(text="ORP Dzik", width=130)
        self.jastrzab = arcade.gui.UIFlatButton(text="ORP Jastrząb", width=130)
        self.rys = arcade.gui.UIFlatButton(text="ORP Ryś", width=130)
        self.back = arcade.gui.UIFlatButton(text="Back", width=130)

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

        self.manager.add(self.button_layout)

    def on_show_view(self):
        self.manager.enable()

    def on_hide_view(self):
        self.manager.disable()

    def on_update(self, delta_time):
        # Płynne zanikanie czarnej nakładki po wejściu do widoku.
        if self.fade_alpha > 0:
            self.fade_alpha -= self.fade_speed * delta_time
            self.fade_alpha = max(0, self.fade_alpha)
        # Sprawdzanie, nad którym przyciskiem znajduje się kursor
        if self.orzel.hovered:
            self.boat_to_hover = 1
        elif self.sep.hovered:
            self.boat_to_hover = 2
        elif self.wilk.hovered:
            self.boat_to_hover = 3
        elif self.sokol.hovered:
            self.boat_to_hover = 4
        elif self.dzik.hovered:
            self.boat_to_hover = 5
        elif self.jastrzab.hovered:
            self.boat_to_hover = 6
        elif self.rys.hovered:
            self.boat_to_hover = 7
        else:
            self.boat_to_hover = None

        # Ustawianie odpowiedniego tła
        if self.boat_to_hover == 1:
            self.background = self.orzel_background
        elif self.boat_to_hover == 2:
            self.background = self.sep_background
        elif self.boat_to_hover == 3:
            self.background = self.wilk_background
        elif self.boat_to_hover == 4:
            self.background = self.sokol_background
        elif self.boat_to_hover == 5:
            self.background = self.dzik_background
        elif self.boat_to_hover == 6:
            self.background = self.jastrzab_background
        elif self.boat_to_hover == 7:
            self.background = self.rys_background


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
            arcade.color.NAVY_BLUE,
            28,
            anchor_x="center"
        )

        self.manager.draw()
        if self.fade_alpha > 0:
            arcade.draw_lrbt_rectangle_filled(
                0, WIDTH, 0, HEIGHT,
                (0, 0, 0, int(self.fade_alpha))
            )

class Starting_port_selection(arcade.View):
    def __init__(self, game_data: GameData):
        super().__init__()
        self.game_data = game_data
        self.manager = arcade.gui.UIManager()
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")

        # Układ przycisków
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=15,
            x=(WIDTH - 250) // 2,
            y=(HEIGHT - 300) // 2
        )

        # Przyciski portów
        self.gdynia = arcade.gui.UIFlatButton(text="Gdynia", width=250)
        self.hel = arcade.gui.UIFlatButton(text="Hel", width=250)
        self.rosyth = arcade.gui.UIFlatButton(text="Rosyth", width=250)
        self.malta = arcade.gui.UIFlatButton(text="Malta", width=250)
        self.back = arcade.gui.UIFlatButton(text="Back", width=250)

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
        self.manager.add(self.button_layout)

    def on_show_view(self):
        arcade.set_background_color(arcade.color.NAVY_BLUE)
        self.manager.enable()

    def on_hide_view(self):
        self.manager.disable()

    def on_draw(self):
        self.clear()
        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )
        arcade.draw_text(
            "Wybierz port startowy",
            WIDTH // 2,
            650,
            arcade.color.NAVY_BLUE,
            28,
            anchor_x="center",
            bold=True
        )
        self.manager.draw()
class CaptainSelection(arcade.View):
    """Ekran wprowadzania imienia kapitana."""

    def __init__(self, game_data: GameData):
        super().__init__()
        self.game_data = game_data
        self.manager = arcade.gui.UIManager()
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        self.layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=18,
            x=(WIDTH - 350) // 2,
            y=(HEIGHT - 180) // 2
        )
        self.name_input = arcade.gui.UIInputText(
            width=350, height=45, text=self.game_data.captain or "",
            font_size=20, text_color=arcade.color.BLACK
        )
        self.save_button = arcade.gui.UIFlatButton(text="Save captain", width=350)
        self.back_button = arcade.gui.UIFlatButton(text="Back", width=350)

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
        self.layout.add(self.save_button)
        self.layout.add(self.back_button)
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
            "Wpisz imię i nazwisko kapitana",
            WIDTH // 2, 600, arcade.color.NAVY_BLUE, 26, anchor_x="center"
        )
        self.manager.draw()


class GameView(arcade.View):  # Główny widok rozgrywki
    def __init__(self, data: GameData):
        super().__init__()
        self.data = data
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")

    def on_show_view(self):
        arcade.set_background_color(arcade.color.NAVY_BLUE)

    def on_draw(self):  # Podstawowy panel stanu okrętu
        self.clear()
        arcade.draw_texture_rect(
            self.background, arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )
        arcade.draw_text(
            "ORZEŁ - THE SUBMARINE SIMULATOR",
            WIDTH // 2, 665, arcade.color.WHITE, 26, anchor_x="center", bold=True
        )
        arcade.draw_text(
            self.data.boat or "Nieznany okręt",
            70, 590, arcade.color.WHITE, 24, bold=True
        )
        arcade.draw_text(f"Kapitan: {self.data.captain}", 70, 545, arcade.color.WHITE, 18)
        arcade.draw_text(f"Port początkowy: {self.data.starting_port}", 70, 510, arcade.color.WHITE, 18)
        arcade.draw_text(f"Poziom trudności: {self.data.difficulty}", 70, 475, arcade.color.WHITE, 18)
        arcade.draw_text("STAN OKRĘTU", 70, 400, arcade.color.WHITE, 20, bold=True)
        arcade.draw_text(f"Zanurzenie: {self.data.depth} m", 70, 360, arcade.color.WHITE, 18)
        arcade.draw_text(
            f"Wyporność: {self.data.water_displacement[0]} t (powierzchnia) / "
            f"{self.data.water_displacement[1]} t (zanurzenie)",
            70, 325, arcade.color.WHITE, 16
        )
        arcade.draw_text(f"Prędkość maksymalna: {self.data.speed[0]} w.", 70, 290, arcade.color.WHITE, 18)
        arcade.draw_text(
            f"Wyrzutnie torped: {self.data.front_torpedo_launchers} dziobowe / "
            f"{self.data.back_torpedo_launchers} rufowe",
            70, 255, arcade.color.WHITE, 18
        )
        arcade.draw_text(
            f"Torpedy w magazynie: {self.data.torpedos_in_magazine}/"
            f"{self.data.max_torpedo_in_magazine}",
            70, 220, arcade.color.WHITE, 18
        )
        arcade.draw_text(f"Załoga: 0/{self.data.crew_capacity}", 70, 185, arcade.color.WHITE, 18)
        arcade.draw_text(f"Budżet: {self.data.money}", 70, 150, arcade.color.WHITE, 18)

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