# Colour themes for the hackP0d.
# The chosen theme is stored outside the repo so it survives updates.
import os

# name: (accent, background, secondary text)
THEMES = {
    "Green":  ("#1DB954", "#000000", "#FFFFFF"),
    "Amber":  ("#FFB000", "#000000", "#FFFFFF"),
    "Cyan":   ("#00D7FF", "#000000", "#FFFFFF"),
    "Pink":   ("#FF4FA3", "#000000", "#FFFFFF"),
    "Purple": ("#A879FF", "#000000", "#FFFFFF"),
    "Red":    ("#FF3B30", "#000000", "#FFFFFF"),
    "White":  ("#E6E6E6", "#000000", "#9A9A9A"),
    "Paper":  ("#202020", "#F2F2F2", "#5A5A5A"),
}
DEFAULT_THEME = "Green"

_THEME_FILE = os.path.join(os.path.expanduser("~"), ".config", "hackpod", "theme")


def load_theme_name():
    try:
        with open(_THEME_FILE) as f:
            name = f.read().strip()
        return name if name in THEMES else DEFAULT_THEME
    except OSError:
        return DEFAULT_THEME


def save_theme_name(name):
    os.makedirs(os.path.dirname(_THEME_FILE), exist_ok=True)
    with open(_THEME_FILE, "w") as f:
        f.write(name)


CURRENT_THEME = load_theme_name()
ACCENT, BACKGROUND, SECONDARY = THEMES[CURRENT_THEME]
