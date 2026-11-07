# ============================================================
# ORZEŁ – THE SUBMARINE SIMULATOR
# Główny plik gry: menu, konfiguracja kampanii i wybór okrętu.
#
# Ten plik zawiera na razie podstawową strukturę interfejsu.
# Kolejne systemy (porty, kapitan, mapa, walka itd.) będą
# dodawane stopniowo do osobnych klas i widoków.
# ============================================================


# -------------------------
# 1. IMPORTY
# -------------------------

import sys          # Moduł systemowy Pythona. Obecnie nie jest używany.
import random       # Moduł do losowania. Przyda się np. przy zdarzeniach w grze.
import arcade       # Główna biblioteka do tworzenia okna, grafiki i obsługi gry.
import arcade.gui   # Moduł interfejsu użytkownika: przyciski, układy i menedżer UI.


# -------------------------
# 2. USTAWIENIA GRY
# -------------------------

WIDTH = 1280         # Szerokość okna gry w pikselach.
HEIGHT = 720         # Wysokość okna gry w pikselach.
TITLE = "Orzeł - The Submarine Simulator"  # Tytuł widoczny na pasku okna.

# Wypisuje wersję Arcade w konsoli.
# Jest to przydatne, ponieważ niektóre elementy API różnią się między wersjami.
print(f"Arcade version: {arcade.__version__}")


# ============================================================
# 3. DANE GRY
# ============================================================

class GameData:
    """
    Przechowuje dane aktualnej kampanii.

    Obiekt tej klasy jest przekazywany pomiędzy widokami, dzięki czemu
    wybrany okręt, kapitan, pieniądze i inne ustawienia nie znikają
    podczas przechodzenia pomiędzy ekranami.
    """

    def __init__(self):
        # --- Dane kampanii i gracza ---

        self.money = 4000
        # Początkowa ilość pieniędzy. Może być używana później
        # do kupowania torped, napraw i ulepszeń w portach.

        self.captain = None
        # Imię i nazwisko kapitana. None oznacza, że kapitan
        # nie został jeszcze wybrany.

        self.crew = {}
        # Słownik przechowujący członków załogi i ich dane.
        # Przykładowo może zawierać imię, funkcję, doświadczenie
        # i aktualne przydzielenie marynarza.

        # --- Położenie i stan okrętu ---

        self.boat = None
        # Pełna nazwa wybranego okrętu, np. "ORP Orzeł".

        self.depth = 0
        # Aktualna głębokość zanurzenia okrętu.
        # Wartość początkowa 0 oznacza, że okręt znajduje się na powierzchni.

        self.location_x = None
        # Pozycja X okrętu na przyszłej mapie świata.

        self.location_y = None
        # Pozycja Y okrętu na przyszłej mapie świata.

        # --- Parametry konstrukcyjne okrętu ---

        self.water_displacement = []
        # Lista z dwiema wartościami:
        # [wyporność nawodna, wyporność podwodna], podawana w tonach.

        self.crew_capacity = None
        # Maksymalna liczba członków załogi, jaką może pomieścić okręt.

        self.prisoner_capacity = None
        # Maksymalna liczba jeńców, których można przewozić.

        self.passenger_capacity = None
        # Maksymalna liczba dodatkowych pasażerów.

        self.officer_capacity = None
        # Maksymalna liczba oficerów na pokładzie.

        # --- Uzbrojenie torpedowe ---

        self.torpedo_launchers = None
        # Łączna liczba wyrzutni torpedowych.
        # Jest obliczana jako suma wyrzutni przednich i tylnych.

        self.front_torpedo_launchers = None
        # Liczba wyrzutni torpedowych umieszczonych na dziobie okrętu.

        self.back_torpedo_launchers = None
        # Liczba wyrzutni torpedowych umieszczonych na rufie okrętu.

        self.type = None
        # Typ lub rodzina konstrukcyjna okrętu, np. Orzeł, Wilk albo U.

        self.torpedos_in_magazine = None
        # Liczba torped aktualnie znajdujących się w magazynie.

        self.max_torpedo_in_magazine = None
        # Maksymalna liczba torped, jaką okręt może zabrać.

        # --- Prędkość ---

        self.speed = []
        # Lista prędkości okrętu w różnych stanach.
        # W obecnym projekcie kolejność to:
        # [nawodna, częściowo zanurzona, głębokość peryskopowa, całkowicie zanurzona].
        # Wartości są podawane w węzłach.

        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        # Tekstura tła. Aktualnie jest przechowywana w GameData,
        # chociaż docelowo lepiej, aby każde tło należało do konkretnego widoku.

        # --- Czas kampanii ---

        self.starting_date = None
        # Data rozpoczęcia kampanii wybrana przez gracza.

        self.date = None
        # Aktualna data w świecie gry. Będzie zmieniać się wraz z upływem czasu.


    def set_boat(self, lodz):
        """
        Ustawia parametry wybranego okrętu.

        Argument lodz to identyfikator tekstowy, np. "orzel" albo "wilk".
        Metoda zapisuje wszystkie parametry jednostki w obiekcie GameData.
        """

        if lodz == "orzel":
            # --- ORP Orzeł ---
            self.boat = "ORP Orzeł"
            self.type = "Orzeł"
            self.water_displacement = [1100, 1473]
            self.crew_capacity = 60
            self.prisoner_capacity = 10
            self.passenger_capacity = 5
            self.officer_capacity = 6

            # Wyrzutnie torped: cztery na dziobie i cztery na rufie.
            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 4
            self.torpedo_launchers = (
                self.front_torpedo_launchers + self.back_torpedo_launchers
            )

            self.torpedos_in_magazine = 20
            self.max_torpedo_in_magazine = 20
            self.speed = [20, 12, 10, 9]

        elif lodz == "wilk":
            # --- ORP Wilk ---
            self.boat = "ORP Wilk"
            self.type = "Wilk"
            self.water_displacement = [980, 1250]
            self.crew_capacity = 46
            self.prisoner_capacity = 5
            self.passenger_capacity = 3
            self.officer_capacity = 5

            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 2
            self.torpedo_launchers = (
                self.front_torpedo_launchers + self.back_torpedo_launchers
            )

            self.torpedos_in_magazine = 10
            self.max_torpedo_in_magazine = 10
            self.speed = [14.5, 10, 9, 9]

        elif lodz == "sep":
            # --- ORP Sęp ---
            self.boat = "ORP Sęp"
            self.type = "Orzeł"
            self.water_displacement = [1100, 1473]
            self.crew_capacity = 60
            self.prisoner_capacity = 10
            self.passenger_capacity = 5
            self.officer_capacity = 6

            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 4
            self.torpedo_launchers = (
                self.front_torpedo_launchers + self.back_torpedo_launchers
            )

            self.torpedos_in_magazine = 20
            self.max_torpedo_in_magazine = 20
            self.speed = [20, 12, 10, 9]

        elif lodz == "sokol":
            # --- ORP Sokół ---
            self.boat = "ORP Sokół"
            self.type = "U"
            self.water_displacement = [540, 735]
            self.crew_capacity = 33
            self.prisoner_capacity = 10
            self.passenger_capacity = 3
            self.officer_capacity = 5

            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 0
            self.torpedo_launchers = (
                self.front_torpedo_launchers + self.back_torpedo_launchers
            )

            self.torpedos_in_magazine = 8
            self.max_torpedo_in_magazine = 8
            self.speed = [11, 10, 9, 9]

        elif lodz == "dzik":
            # --- ORP Dzik ---
            self.boat = "ORP Dzik"
            self.type = "U"
            self.water_displacement = [540, 735]
            self.crew_capacity = 33
            self.prisoner_capacity = 10
            self.passenger_capacity = 3
            self.officer_capacity = 5

            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 0
            self.torpedo_launchers = (
                self.front_torpedo_launchers + self.back_torpedo_launchers
            )

            self.torpedos_in_magazine = 8
            self.max_torpedo_in_magazine = 8
            self.speed = [11, 10, 9, 9]

        elif lodz == "jastrzab":
            # --- ORP Jastrząb ---
            self.boat = "ORP Jastrząb"
            self.type = "S-1"
            self.water_displacement = [800, 1062]
            self.crew_capacity = 38
            self.prisoner_capacity = 10
            self.passenger_capacity = 3
            self.officer_capacity = 6

            self.front_torpedo_launchers = 4
            self.back_torpedo_launchers = 0
            self.torpedo_launchers = (
                self.front_torpedo_launchers + self.back_torpedo_launchers
            )

            self.torpedos_in_magazine = 8
            self.max_torpedo_in_magazine = 8
            self.speed = [14.5, 12, 11, 11]


# ============================================================
# 4. GŁÓWNE MENU
# ============================================================

class MainMenu(arcade.View):
    """
    Ekran wyświetlany po uruchomieniu gry.

    Pozwala rozpocząć nową kampanię, wczytać zapis lub zamknąć grę.
    """

    def __init__(self):
        super().__init__()

        self.manager = arcade.gui.UIManager()
        # UIManager zarządza przyciskami i innymi elementami interfejsu.

        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        # Wczytanie grafiki tła menu.

        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,                 # Przyciski układane jeden pod drugim.
            space_between=20,               # Odstęp pomiędzy przyciskami.
            x=(WIDTH - 250) // 2,           # Pozycja X układu na środku okna.
            y=(HEIGHT - 250) // 2           # Pozycja Y układu.
        )

        # Utworzenie przycisków menu.
        self.new_game_button = arcade.gui.UIFlatButton(text="NEW GAME", width=250)
        self.load_game_button = arcade.gui.UIFlatButton(text="LOAD GAME", width=250)
        self.exit_button = arcade.gui.UIFlatButton(text="EXIT", width=250)

        # Zdarzenie kliknięcia przycisku NEW GAME.
        @self.new_game_button.event("on_click")
        def on_new_game(event):
            game_data = GameData()  # Utworzenie nowego zestawu danych kampanii.
            self.window.show_view(GameCreation(game_data))  # Przejście do konfiguracji.

        # Zdarzenie kliknięcia przycisku LOAD GAME.
        @self.load_game_button.event("on_click")
        def on_load_game(event):
            print("Load game button clicked")
            # W tym miejscu będzie później system wczytywania zapisów.

        # Zdarzenie kliknięcia przycisku EXIT.
        @self.exit_button.event("on_click")
        def on_exit_game(event):
            arcade.exit()  # Zamyka pętlę działania aplikacji Arcade.

        # Dodanie przycisków do pionowego układu.
        self.button_layout.add(self.new_game_button)
        self.button_layout.add(self.load_game_button)
        self.button_layout.add(self.exit_button)

        # Dodanie całego układu do menedżera interfejsu.
        self.manager.add(self.button_layout)

    def on_show_view(self):
        # Wywoływane, gdy ten widok staje się aktywny.
        arcade.set_background_color(arcade.color.NAVY_BLUE)
        self.manager.enable()  # Włącza obsługę przycisków.

    def on_hide_view(self):
        # Wywoływane, gdy przechodzimy do innego widoku.
        self.manager.disable()  # Wyłącza obsługę przycisków tego ekranu.

    def on_draw(self):
        # Rysowanie całego ekranu menu.
        self.clear()  # Czyści poprzednią klatkę.

        # Rysowanie tekstury tła na całym obszarze okna.
        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )

        self.manager.draw()  # Rysowanie przycisków.

        # Wyświetlenie tytułu gry.
        arcade.draw_text(
            TITLE,
            WIDTH // 2,
            650,
            arcade.color.NAVY_BLUE,
            30,
            anchor_x="center",
            bold=True
        )


# ============================================================
# 5. KONFIGURACJA NOWEJ KAMPANII
# ============================================================

class GameCreation(arcade.View):
    """
    Ekran konfiguracji nowej kampanii.

    W przyszłości będą tu ustawiane m.in. okręt, port początkowy,
    poziom trudności, kapitan i data rozpoczęcia.
    """

    def __init__(self, game_data: GameData):
        super().__init__()

        self.game_data = game_data
        # Zachowanie referencji do wspólnych danych kampanii.

        self.manager = arcade.gui.UIManager()
        # Menedżer elementów interfejsu tego widoku.

        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,                 # Przyciski jeden pod drugim.
            space_between=20,               # Odstęp pomiędzy przyciskami.
            x=(WIDTH - 250) // 2,           # Pozycja pozioma układu.
            y=(HEIGHT - 250) // 2           # Pozycja pionowa układu.
        )

        # Przyciski poszczególnych etapów konfiguracji.
        self.select_boat = arcade.gui.UIFlatButton(text="Select boat", width=250)
        self.select_starting_port = arcade.gui.UIFlatButton(text="Select starting port", width=250)
        self.select_difficulty = arcade.gui.UIFlatButton(text="Select difficulty", width=250)
        self.back_button = arcade.gui.UIFlatButton(text="Back", width=250)
        self.Captain_selection = arcade.gui.UIFlatButton(text="Select_captain", width=250)

        # Tło ekranu konfiguracji.
        self.background = arcade.load_texture("assets/backgrounds/background_1.jpg")

        # Przejście do wyboru okrętu.
        @self.select_boat.event("on_click")
        def on_select_boat(event):
            self.window.show_view(BoatSelection(self.game_data))

        # Powrót do głównego menu.
        @self.back_button.event("on_click")
        def on_back(event):
            self.window.show_view(MainMenu())

        # Dodanie przycisków do układu.
        self.button_layout.add(self.select_boat)
        self.button_layout.add(self.select_starting_port)
        self.button_layout.add(self.select_difficulty)
        self.button_layout.add(self.Captain_selection)
        self.button_layout.add(self.back_button)

        # Podłączenie układu do menedżera UI.
        self.manager.add(self.button_layout)

    def on_show_view(self):
        # Włączenie interfejsu po wejściu na ekran konfiguracji.
        arcade.set_background_color(arcade.color.NAVY_BLUE)
        self.manager.enable()

    def on_hide_view(self):
        # Wyłączenie interfejsu przed opuszczeniem tego ekranu.
        self.manager.disable()

    def on_draw(self):
        # Rysowanie tła i elementów ekranu konfiguracji.
        self.clear()

        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )

        # Jeśli okręt nie został wybrany, wyświetl "Brak".
        # W przeciwnym wypadku wyświetl nazwę wybranej jednostki.
        wybrany_okret = self.game_data.boat if self.game_data.boat else "Brak"

        arcade.draw_text(
            f"Konfiguracja gry | Wybrany okręt: {wybrany_okret}",
            WIDTH // 2,
            650,
            arcade.color.WHITE,
            24,
            anchor_x="center"
        )

        self.manager.draw()  # Rysowanie przycisków.


# ============================================================
# 6. WYBÓR OKRĘTU
# ============================================================

class BoatSelection(arcade.View):
    """
    Ekran wyboru okrętu podwodnego.

    Kliknięcie przycisku okrętu:
    - zapisuje jego parametry w GameData,
    - ustawia go jako wybraną jednostkę,
    - aktualizuje tabelę statystyk.

    Najechanie kursorem na przycisk:
    - zmienia tło na grafikę wybranego okrętu.

    Przycisk "Wybierz okręt" zatwierdza wybór i wraca do konfiguracji.
    """

    def __init__(self, game_data: GameData):
        super().__init__()

        self.game_data = game_data
        # Wspólne dane kampanii, do których zapisywany jest wybór okrętu.

        self.manager = arcade.gui.UIManager()
        # Menedżer przycisków na ekranie wyboru okrętu.

        self.selected_boat = None
        # Identyfikator okrętu wybranego kliknięciem.
        # None oznacza, że gracz nie wybrał jeszcze żadnego okrętu.

        self.boat_to_hover = None
        # Identyfikator okrętu, nad którego przyciskiem znajduje się kursor.

        # Słownik tekstur tła.
        # Klucz to identyfikator jednostki, wartość to jej grafika.
        self.backgrounds = {
            "orzel": arcade.load_texture("assets/backgrounds/background_orzel.jpg"),
            "sep": arcade.load_texture("assets/backgrounds/background_sep.jpg"),
            "wilk": arcade.load_texture("assets/backgrounds/background_wilk.jpg"),
            "sokol": arcade.load_texture("assets/backgrounds/background_sokol.jpg"),
            "dzik": arcade.load_texture("assets/backgrounds/background_dzik.jpg"),
            "jastrzab": arcade.load_texture("assets/backgrounds/background_jastrzab.jpg"),
        }

        # Domyślne tło, wyświetlane gdy kursor nie wskazuje okrętu
        # i gracz nie ma jeszcze wybranej jednostki.
        self.default_background = arcade.load_texture("assets/backgrounds/background_1.jpg")
        self.background = self.default_background

        # Układ przycisków po lewej stronie ekranu.
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,       # Przyciski ułożone pionowo.
            space_between=10,    # Odstęp pomiędzy kolejnymi przyciskami.
            x=70,                 # Odległość układu od lewej strony okna.
            y=105                 # Pozycja układu od dołu okna.
        )

        # Słownik przycisków wyboru.
        # Każdy przycisk jest przypisany do identyfikatora jednostki.
        self.boat_buttons = {
            "orzel": arcade.gui.UIFlatButton(text="ORP Orzeł", width=230),
            "sep": arcade.gui.UIFlatButton(text="ORP Sęp", width=230),
            "wilk": arcade.gui.UIFlatButton(text="ORP Wilk", width=230),
            "sokol": arcade.gui.UIFlatButton(text="ORP Sokół", width=230),
            "dzik": arcade.gui.UIFlatButton(text="ORP Dzik", width=230),
            "jastrzab": arcade.gui.UIFlatButton(text="ORP Jastrząb", width=230),
        }

        # Przycisk zatwierdzający wybrany okręt.
        self.confirm_button = arcade.gui.UIFlatButton(text="Wybierz okręt", width=230)

        # Przycisk powrotu do ekranu konfiguracji kampanii.
        self.back_button = arcade.gui.UIFlatButton(text="Wróć", width=230)

        # Rejestracja zdarzeń kliknięcia dla wszystkich sześciu okrętów.
        # Pętla pozwala uniknąć pisania sześciu niemal identycznych funkcji.
        for boat_id, button in self.boat_buttons.items():
            button.event("on_click")(self._make_select_handler(boat_id))
            self.button_layout.add(button)

        # Obsługa zatwierdzenia wyboru.
        @self.confirm_button.event("on_click")
        def on_confirm(event):
            # Nie pozwalamy zatwierdzić wyboru, jeśli nie wybrano okrętu.
            if self.selected_boat is not None:
                self.window.show_view(GameCreation(self.game_data))

        # Obsługa powrotu do konfiguracji.
        @self.back_button.event("on_click")
        def on_back(event):
            self.window.show_view(GameCreation(self.game_data))

        # Dodanie przycisków dodatkowych pod listą okrętów.
        self.button_layout.add(self.confirm_button)
        self.button_layout.add(self.back_button)

        # Dodanie całego układu do menedżera UI.
        self.manager.add(self.button_layout)

    def _make_select_handler(self, boat_id):
        """
        Tworzy funkcję obsługującą wybór konkretnego okrętu.

        boat_id jest identyfikatorem jednostki, np. "orzel".
        Funkcja zwracana przez tę metodę jest podpinana do zdarzenia on_click.
        """

        def on_select(event):
            self.game_data.set_boat(boat_id)
            # Wczytanie parametrów wybranego okrętu do wspólnych danych gry.

            self.selected_boat = boat_id
            # Zapamiętanie, który przycisk został kliknięty.

            self.background = self.backgrounds[boat_id]
            # Natychmiastowa zmiana tła na grafikę wybranej jednostki.

        return on_select

    def on_show_view(self):
        # Włączenie obsługi przycisków po pokazaniu tego widoku.
        self.manager.enable()

    def on_hide_view(self):
        # Wyłączenie obsługi przycisków po opuszczeniu tego widoku.
        self.manager.disable()

    def on_mouse_motion(self, x, y, dx, dy):
        """
        Obsługuje ruch kursora myszy.

        x, y  - aktualna pozycja kursora.
        dx, dy - zmiana pozycji kursora od poprzedniego zdarzenia.

        Sprawdzamy, czy kursor znajduje się wewnątrz prostokąta
        któregoś przycisku okrętu.
        """

        hovered_boat = None
        # Na początku zakładamy, że kursor nie wskazuje żadnego okrętu.

        for boat_id, button in self.boat_buttons.items():
            # Pobranie prostokąta zajmowanego przez dany przycisk.
            rect = button.rect

            # Sprawdzenie, czy pozycja kursora znajduje się w obrębie przycisku.
            if rect.left <= x <= rect.right and rect.bottom <= y <= rect.top:
                hovered_boat = boat_id
                break  # Nie trzeba sprawdzać kolejnych przycisków.

        self.boat_to_hover = hovered_boat

        if hovered_boat is not None:
            # Jeśli kursor wskazuje przycisk, pokaż tło tego okrętu.
            self.background = self.backgrounds[hovered_boat]

        elif self.selected_boat is not None:
            # Jeśli kursor nie wskazuje przycisku, ale wybrano już okręt,
            # pozostaw tło wybranej jednostki.
            self.background = self.backgrounds[self.selected_boat]

        else:
            # Jeśli nie ma wskazywanego ani wybranego okrętu,
            # przywróć domyślne tło.
            self.background = self.default_background

    def on_draw(self):
        # Rysowanie tła, nagłówka, przycisków i tabeli statystyk.
        self.clear()

        # Tło zajmuje całe okno.
        arcade.draw_texture_rect(
            self.background,
            arcade.rect.LBWH(0, 0, WIDTH, HEIGHT)
        )

        # Półprzezroczysta czarna warstwa na tle.
        # Dzięki niej biały tekst jest czytelniejszy niezależnie od grafiki.
        arcade.draw_lrbt_rectangle_filled(0, WIDTH, 0, HEIGHT, (0, 0, 0, 125))

        # Nagłówek ekranu wyboru jednostki.
        arcade.draw_text(
            "Wybierz okręt podwodny",
            WIDTH // 2,
            650,
            arcade.color.WHITE,
            28,
            anchor_x="center",
            bold=True
        )

        # Rysowanie wszystkich przycisków.
        self.manager.draw()

        # --- Tabela statystyk ---

        table_x = 390
        # Pozycja X lewej krawędzi tabeli.

        table_y = 515
        # Pozycja Y nagłówka tabeli.

        arcade.draw_text(
            "PARAMETRY OKRĘTU",
            table_x,
            table_y,
            arcade.color.WHITE,
            22,
            bold=True
        )

        # Nagłówki dwóch kolumn.
        arcade.draw_text("Parametr", table_x, table_y - 55, arcade.color.LIGHT_GRAY, 16)
        arcade.draw_text("Wartość", table_x + 270, table_y - 55, arcade.color.LIGHT_GRAY, 16)

        # Linia oddzielająca nagłówki od danych.
        arcade.draw_line(
            table_x,
            table_y - 65,
            table_x + 480,
            table_y - 65,
            arcade.color.WHITE,
            2
        )

        if self.selected_boat is None:
            # Komunikat wyświetlany przed wybraniem jednostki.
            arcade.draw_text(
                "Wybierz jednostkę z listy, aby zobaczyć jej statystyki.",
                table_x,
                table_y - 110,
                arcade.color.WHITE,
                16
            )

        else:
            # Skrócenie zapisu: zamiast za każdym razem pisać self.game_data,
            # korzystamy z lokalnej zmiennej data.
            data = self.game_data

            # Dane do wyświetlenia w tabeli.
            # Każdy wiersz to para: (nazwa parametru, jego wartość).
            rows = [
                ("Okręt", data.boat),
                ("Typ", data.type),
                (
                    "Wyporność naw./podw. (t)",
                    f"{data.water_displacement[0]} / {data.water_displacement[1]}"
                ),
                ("Załoga", str(data.crew_capacity)),
                (
                    "Wyrzutnie przód/tył",
                    f"{data.front_torpedo_launchers} / {data.back_torpedo_launchers}"
                ),
                ("Łączna liczba wyrzutni", str(data.torpedo_launchers)),
                ("Torpedy w magazynie", str(data.torpedos_in_magazine)),
                ("Prędkość nawodna (w.)", str(data.speed[0])),
            ]

            # Wyświetlanie kolejnych wierszy tabeli.
            for index, (label, value) in enumerate(rows):
                y = table_y - 105 - index * 38
                # Każdy kolejny wiersz jest przesunięty o 38 pikseli w dół.

                arcade.draw_text(
                    label,
                    table_x,
                    y,
                    arcade.color.LIGHT_GRAY,
                    16
                )

                arcade.draw_text(
                    value,
                    table_x + 270,
                    y,
                    arcade.color.WHITE,
                    16
                )


# ============================================================
# 7. WYBÓR PORTU POCZĄTKOWEGO – SZKIELET
# ============================================================

class Starting_port_selection:
    """
    Na razie jest to tylko pusta klasa.

    Docelowo będzie to osobny ekran wyboru portu, z którego okręt
    rozpocznie kampanię. Klasa nie dziedziczy jeszcze po arcade.View,
    więc nie jest obecnie gotowym ekranem gry.
    """

    def __init__(self):
        super().__init__()


# ============================================================
# 8. GŁÓWNY WIDOK ROZGRYWKI – SZKIELET
# ============================================================

class GameView(arcade.View):
    """
    Główny ekran właściwej rozgrywki.

    W przyszłości znajdą się tu mapa, pozycja okrętu, interfejs nawigacji,
    stan załogi, informacje o czasie i dostęp do poszczególnych stanowisk.
    """

    def __init__(self, data: GameData):
        super().__init__()

        self.data = data
        # Zachowanie danych kampanii. Dzięki temu GameView zna wybrany
        # okręt, kapitana, stan załogi, pieniądze i pozostałe parametry.

    def on_draw(self):
        # Na razie ekran rozgrywki jest pusty.
        # W przyszłości tutaj będzie rysowana mapa i interfejs symulatora.
        self.clear()


# ============================================================
# 9. URUCHAMIANIE GRY
# ============================================================

def main():
    """
    Główna funkcja programu.

    Tworzy okno Arcade, pokazuje główne menu i uruchamia pętlę gry.
    """

    window = arcade.Window(WIDTH, HEIGHT, TITLE)
    # Utworzenie okna o rozmiarze 1280 x 720 z podanym tytułem.

    menu_view = MainMenu()
    # Utworzenie pierwszego widoku, czyli głównego menu.

    window.show_view(menu_view)
    # Ustawienie głównego menu jako aktualnie wyświetlanego ekranu.

    arcade.run()
    # Uruchomienie pętli Arcade.
    # Od tego momentu biblioteka obsługuje rysowanie, wejście i aktualizacje.


# Ten warunek sprawia, że main() uruchomi się tylko wtedy,
# gdy ten plik zostanie uruchomiony bezpośrednio.
# Jeśli plik zostanie zaimportowany z innego modułu, gra nie wystartuje sama.
if __name__ == "__main__":
    main()
