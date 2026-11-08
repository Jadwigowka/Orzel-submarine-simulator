# Importy
import sys
import random
import arcade
import arcade.gui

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
        self.captain = None  # Imię gracza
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
        self.torpedo_launchers = None  # Ile jest wyżutni torped
        self.front_torpedo_launchers = None  # Ile jest dziobowych wyrzutni torped
        self.back_torpedo_launchers = None  # Ile jest tylnych wyrzutni torped
        self.type = None  # typ łodzi(rodzina)
        self.torpedos_in_magazine = None  # Ile torped w magazynie
        self.max_torpedo_in_magazine = None  # ile maksymalnie może być
        self.speed = []  # prędkość w wszytkich stanach  łodzi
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
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 4
            self.torpedo_launchers = self.front_torpedo_launchers + self.back_torpedo_launchers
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
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 2
            self.torpedo_launchers = self.front_torpedo_launchers + self.back_torpedo_launchers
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
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 4
            self.torpedo_launchers = self.front_torpedo_launchers + self.back_torpedo_launchers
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
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 0
            self.torpedo_launchers = self.front_torpedo_launchers + self.back_torpedo_launchers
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
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 0
            self.torpedo_launchers = self.front_torpedo_launchers + self.back_torpedo_launchers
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
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 0
            self.torpedo_launchers = self.front_torpedo_launchers + self.back_torpedo_launchers
            self.torpedos_in_magazine = 8
            self.max_torpedo_in_magazine = 8
            self.speed = [14.5, 12, 11, 11]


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
            arcade.exit()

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
        self.back_button = arcade.gui.UIFlatButton(text="Back", width=250)  # Wybór kapitana
        self.Captain_selection = arcade.gui.UIFlatButton(text="Select captain", width=250)  # Powrót do menu
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")  # Tło

        @self.select_boat.event("on_click")
        def on_select_boat(event):  # Przejście do wyboru okrętu
            self.window.show_view(BoatSelection(self.game_data))

        @self.back_button.event("on_click")
        def on_back(event):  # Powrót do głównego menu
            self.window.show_view(MainMenu())

        self.button_layout.add(self.select_boat)
        self.button_layout.add(self.select_starting_port)
        self.button_layout.add(self.select_difficulty)
        self.button_layout.add(self.Captain_selection)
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
        arcade.draw_text(
            f"Konfiguracja gry | Wybrany okręt: {wybrany_okret}",
            WIDTH // 2,
            650,
            arcade.color.WHITE,
            24,
            anchor_x="center"
        )
        self.manager.draw()


class BoatSelection(arcade.View):  # Widok wyboru konkretnego okrętu podwodnego
    def __init__(self, game_data: GameData):
        super().__init__()
        self.game_data = game_data
        self.manager = arcade.gui.UIManager()
        self.selected_boat = None
        self.boat_to_hover = None

        # Tekstury tła przypisane do poszczególnych okrętów.
        self.backgrounds = {
            "orzel": arcade.load_texture("assets/backgrounds/background_orzel.jpg"),
            "sep": arcade.load_texture("assets/backgrounds/background_sep.jpg"),
            "wilk": arcade.load_texture("assets/backgrounds/background_wilk.jpg"),
            "sokol": arcade.load_texture("assets/backgrounds/background_sokol.jpg"),
            "dzik": arcade.load_texture("assets/backgrounds/background_dzik.jpg"),
            "jastrzab": arcade.load_texture("assets/backgrounds/background_jastrzab.jpg"),
        }
        self.default_background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        self.background = self.default_background

        # Przyciski są po lewej stronie, a statystyki po prawej.
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=10,
            x=70,
            y=105
        )

        self.boat_buttons = {
            "orzel": arcade.gui.UIFlatButton(text="ORP Orzeł", width=230),
            "sep": arcade.gui.UIFlatButton(text="ORP Sęp", width=230),
            "wilk": arcade.gui.UIFlatButton(text="ORP Wilk", width=230),
            "sokol": arcade.gui.UIFlatButton(text="ORP Sokół", width=230),
            "dzik": arcade.gui.UIFlatButton(text="ORP Dzik", width=230),
            "jastrzab": arcade.gui.UIFlatButton(text="ORP Jastrząb", width=230),
        }
        self.confirm_button = arcade.gui.UIFlatButton(text="Wybierz okręt", width=230)
        self.back_button = arcade.gui.UIFlatButton(text="Wróć", width=230)

        # Kliknięcie jednostki tylko wybiera ją i pokazuje jej parametry.
        # Przejście dalej następuje dopiero po kliknięciu „Wybierz okręt”.
        for boat_id, button in self.boat_buttons.items():
            button.event("on_click")(self._make_select_handler(boat_id))
            self.button_layout.add(button)

        @self.confirm_button.event("on_click")
        def on_confirm(event):
            if self.selected_boat is not None:
                self.window.show_view(GameCreation(self.game_data))

        @self.back_button.event("on_click")
        def on_back(event):
            self.window.show_view(GameCreation(self.game_data))

        self.button_layout.add(self.confirm_button)
        self.button_layout.add(self.back_button)
        self.manager.add(self.button_layout)

    def _make_select_handler(self, boat_id):
        def on_select(event):
            self.game_data.set_boat(boat_id)
            self.selected_boat = boat_id
            self.background = self.backgrounds[boat_id]

        return on_select

    def on_show_view(self):  # Włączenie menedżera UI
        self.manager.enable()

    def on_hide_view(self):  # Wyłączenie menedżera UI
        self.manager.disable()

    def on_mouse_motion(self, x, y, dx, dy):
        # Arcade nie udostępnia standardowego dekoratora „hover” dla UIFlatButton.
        # Pozycję kursora sprawdzamy względem prostokątów przycisków.
        hovered_boat = None
        for boat_id, button in self.boat_buttons.items():
            rect = button.rect
            if rect.left <= x <= rect.right and rect.bottom <= y <= rect.top:
                hovered_boat = boat_id
                break

        self.boat_to_hover = hovered_boat
        if hovered_boat is not None:
            self.background = self.backgrounds[hovered_boat]
        elif self.selected_boat is not None:
            self.background = self.backgrounds[self.selected_boat]
        else:
            self.background = self.default_background

    def on_draw(self):  # Rysowanie ekranu wyboru okrętu i tabeli statystyk
        self.clear()
        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )

        # Przyciemnienie tła poprawia czytelność tekstu.
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (0, 0, 0, 125))
        arcade.draw_text(
            "Wybierz okręt podwodny",
            WIDTH // 2,
            650,
            arcade.color.WHITE,
            28,
            anchor_x="center",
            bold=True
        )

        self.manager.draw()

        # Tabela aktualizuje się po kliknięciu wybranego okrętu.
        table_x = 390
        table_y = 515
        arcade.draw_text("PARAMETRY OKRĘTU", table_x, table_y, arcade.color.WHITE, 22, bold=True)
        arcade.draw_text("Parametr", table_x, table_y - 55, arcade.color.LIGHT_GRAY, 16)
        arcade.draw_text("Wartość", table_x + 270, table_y - 55, arcade.color.LIGHT_GRAY, 16)
        arcade.draw_line(table_x, table_y - 65, table_x + 480, table_y - 65, arcade.color.WHITE, 2)

        if self.selected_boat is None:
            arcade.draw_text(
                "Wybierz jednostkę z listy, aby zobaczyć jej statystyki.",
                table_x,
                table_y - 110,
                arcade.color.WHITE,
                16
            )
        else:
            data = self.game_data
            rows = [
                ("Okręt", data.boat),
                ("Typ", data.type),
                ("Wyporność naw./podw. (t)", f"{data.water_displacement[0]} / {data.water_displacement[1]}"),
                ("Załoga", str(data.crew_capacity)),
                ("Wyrzutnie przód/tył", f"{data.front_torpedo_launchers} / {data.back_torpedo_launchers}"),
                ("Łączna liczba wyrzutni", str(data.torpedo_launchers)),
                ("Torpedy w magazynie", str(data.torpedos_in_magazine)),
                ("Prędkość nawodna (w.)", str(data.speed[0])),
            ]
            for index, (label, value) in enumerate(rows):
                y = table_y - 105 - index * 38
                arcade.draw_text(label, table_x, y, arcade.color.LIGHT_GRAY, 16)
                arcade.draw_text(value, table_x + 270, y, arcade.color.WHITE, 16)


class Starting_port_selection():
    def __init__(self):
        super().__init__()


class GameView(arcade.View):  # Główny widok rozgrywki
    def __init__(self, data: GameData):
        super().__init__()
        self.data = data

    def on_draw(self):  # Rysowanie świata gry
        self.clear()


def main():  # Główna funkcja uruchamiająca aplikację
    window = arcade.Window(WIDTH, HEIGHT, TITLE)
    menu_view = MainMenu()
    window.show_view(menu_view)
    arcade.run()


if __name__ == "__main__":
    main()