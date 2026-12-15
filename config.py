from sys import platform

from theme import ACCENT, BACKGROUND, SECONDARY

# Names kept from the original green theme; values come from the chosen theme.
SPOT_GREEN = ACCENT       # accent: text, highlight bar, icons
SPOT_BLACK = BACKGROUND   # background (and text on the highlight bar)
SPOT_WHITE = SECONDARY    # secondary text
SPOT_RED = "#D30000"

SCALE = 0.15


LARGEFONT =("consolas", int(72 * SCALE))
MED_FONT =("consolas", int(52 * SCALE))
SMALL_FONT =("consolas", int(42 * SCALE))
UDP_IP = "127.0.0.1"
UDP_PORT = 9090

DIMENSIONS = "320x240"
DIVIDER_HEIGHT = 3

MENU_PAGE_SIZE = 6

SCREEN_TIMEOUT_SECONDS = 60

LINE_NORMAL = 0
LINE_HIGHLIGHT = 1
LINE_TITLE = 2

MENU_RENDER_TYPE = 0
ETH_PRICE_RENDER = 3
WIFI_RENDER = 1
ABOUT_RENDER = 4
NOW_PLAYING_RENDER = 5
SLIDER_RENDER = 6

UP_KEY_CODE = 8255233 if platform == "darwin" else 116 
DOWN_KEY_CODE = 8320768 if platform == "darwin" else 111
LEFT_KEY_CODE = 8124162 if platform == "darwin" else 113
RIGHT_KEY_CODE = 8189699 if platform == "darwin" else 114
PREV_KEY_CODE = 2818092 if platform == "darwin" else 0
NEXT_KEY_CODE = 3080238 if platform == "darwin" else 0
PLAY_KEY_CODE = 3211296 if platform == "darwin" else 0