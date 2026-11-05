import arcade

WIDTH = 1280 # Width of the screen
HEIGHT = 720 # Height of the screen
TITLE = "Orzeł the submarine" # Title of the window


class Main_menu(arcade.Window):
    def __init__(self): # game initializetion function
        super().__init__(WIDTH, HEIGHT, TITLE) #Initialises the window
        arcade.set_background_color(arcade.color.NAVY_BLUE) #Setting the background colour
    
    def on_draw(self):
        self.clear()
        arcade.draw_text("Orzeł the submarine simulator", WIDTH // 2,HEIGHT // 2,arcade.color.WHITE,30,anchor_x="center",anchor_y="top")
        arcade.gui

def main():
    window = Main_menu()
    arcade.run()


if __name__ == "__main__":
    main()

