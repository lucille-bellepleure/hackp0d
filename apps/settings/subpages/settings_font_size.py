# Settings > Display > Font size: slider over Small / Medium / Large.
# Fonts are created at startup, so a change restarts the app (like the theme).
import os
import sys

from apps.shared.hp_slider import SliderPage
import config

NAMES = list(config.FONT_SIZES)


class FontSizePage(SliderPage):
    def __init__(self, previous_page):
        super().__init__("Font size", previous_page, step=1, minimum=0, maximum=len(NAMES) - 1)
        self.choice = None

    def get_value(self):
        if self.choice is None:
            self.choice = NAMES.index(config.FONT_NAME)
        return self.choice

    def set_value(self, value):
        self.choice = value

    def text(self, value):
        return NAMES[value]

    def on_done(self):
        name = NAMES[self.choice] if self.choice is not None else config.FONT_NAME
        self.choice = None
        if name == config.FONT_NAME:
            return
        os.makedirs(os.path.dirname(config.FONT_SIZE_FILE), exist_ok=True)
        with open(config.FONT_SIZE_FILE, "w") as f:
            f.write(name)
        os.execv(sys.executable, sys.orig_argv)   # restart with the new font
