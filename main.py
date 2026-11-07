import arcade
import arcade.gui
import sys


WIDTH = 1280
HEIGHT = 720
TITLE = "Orzeł - The Submarine Simulator"

print(arcade.__version__)

class MainMenu(arcade.Window):
    def __init__(self):
        super().__init__(WIDTH, HEIGHT, TITLE)
        arcade.set_background_color(arcade.color.NAVY_BLUE)

        self.manager = arcade.gui.UIManager()
        self.manager.enable()

        # Układ przycisków
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=20,
            x=(WIDTH - 250) // 2,
            y = (HEIGHT - 250) // 2
        )

        # Przyciski
        self.new_game_button = arcade.gui.UIFlatButton(
            text="NEW GAME",
            width=250
        )

        self.load_game_button = arcade.gui.UIFlatButton(
            text="LOAD GAME",
            width=250
        )

        self.exit_button = arcade.gui.UIFlatButton(
            text="EXIT",
            width=250
        )

        @self.new_game_button.event("on_click")
        def New_game():
            self.show_view(Game_creation())
        @self.load_game_button.event("on_click")
        def Load_game():
            print("button clicked")
            pass
        @self.exit_button.event("on_click")
        def Exit_game():
            sys.exit()
        # Dodawanie przycisków do układu
        self.button_layout.add(self.new_game_button)
        self.button_layout.add(self.load_game_button)
        self.button_layout.add(self.exit_button)

        self.manager.add(self.button_layout)

    def on_draw(self):
        self.clear()

        arcade.draw_text(
            "Orzeł - The Submarine Simulator",
            WIDTH // 2,
            650,
            arcade.color.WHITE,
            30,
            anchor_x="center"
        )

        self.manager.draw()
class Game_creation(arcade.View):
    def __init__(self):
        super().__init__(WIDTH, HEIGHT, TITLE)
        arcade.set_background_color(arcade.color.NAVY_BLUE)

        self.manager = arcade.gui.UIManager()
        self.manager.enable()

        # Układ przycisków
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=20,
            x=(WIDTH - 250) // 2,
            y = (HEIGHT - 250) // 2
        )

        # Przyciski
        self.select_boat = arcade.gui.UIFlatButton(
            text="Select boat",
            width=250
        )


        self.select_starting_port = arcade.gui.UIFlatButton(
            text="Select starting port",
            width=250
        )

        self.select_difficulty = arcade.gui.UIFlatButton(
            text="Select difficulty",
            width=250
        )

        self.button_layout.add(self.select_boat)
        self.button_layout.add(self.select_starting_port)
        self.button_layout.add(self.select_difficulty)

        self.manager.add(self.button_layout)
class Boat_selection(arcade.View):
    def __init__(self):
        super().__init__(WIDTH, HEIGHT, TITLE)
        arcade.set_background_color(arcade.color.NAVY_BLUE)

        self.manager = arcade.gui.UIManager()
        self.manager.enable()

        # Układ przycisków
        self.button_layout = arcade.gui.UIBoxLayout(
            vertical=True,
            space_between=20,
            x=(WIDTH - 250) // 2,
            y = (HEIGHT - 250) // 2
        )

        # Przyciski
        self.orzel = arcade.gui.UIFlatButton(
            text="Orp Orzeł",
            width=250
        )
        @self.orzel.event("on_click")
        wybierz_lodz(orzel):



        self.sep = arcade.gui.UIFlatButton(
            text="Orp Sęp",
            width=250
        )

        self.wilk = arcade.gui.UIFlatButton(
            text="Orp Wilk",
            width=250
        )
        self.back = arcade.gui.UIFlatButton(
            text="Orp Wilk",
            width=250
        )


        self.button_layout.add(self.orzel)
        self.button_layout.add(self.sep)
        self.button_layout.add(self.wilk)
        self.button_layout.add(self.back)

        self.manager.add(self.button_layout)
    def wybierz_lodz(lodz):
        if lodz == "orzel":
            Game_data
class Game_view(arcade.View):
    def __init__(self, data):
        super().__init__()
        self.data = data

    def on_draw(self):
        pass


class Game_data():
    def __init__(self):
        self.money = 4000
        self.captain = None
        self.crew = {}
        self.boat = None
        self.depth = 0
        self.location_x = None
        self.location_y = None
        self.water_displacment = [] # Wyporność wynurzona,predkość częściowo zanurzone, wyporność na wysokości peryskopowej, wypoerność zanurzona
        self.crew_capacity = None
        self.prisoner_capacity = None
        self.passager_capacity = None
        self.officer_capacity = None
        self.torpedo_launchers = None
        self.front_torpedo_launchers = None
        self.back_torpedo_launchers = None
        self.type = None
        self.speed = [] #prędkość wynurzona,predkość częściowo zanurzone prędkość na peryskopowej, predkość całkowite zanurzenie
def main():
    window = MainMenu()
    arcade.run()


if __name__ == "__main__":
    main()