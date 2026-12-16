# Settings > Display > Screen timeout: a wheel slider over fixed steps (0 = never).
from apps.shared.hp_slider import SliderPage
import sys_manager

STEPS = [15, 30, 60, 120, 300, 600, 0]


def _label(seconds):
    if seconds == 0:
        return "Never"
    return f"{seconds} s" if seconds < 60 else f"{seconds // 60} min"


class ScreenTimeoutPage(SliderPage):
    def __init__(self, previous_page):
        super().__init__("Screen timeout", previous_page, step=1, minimum=0, maximum=len(STEPS) - 1)
        self.choice = None

    def get_value(self):
        if self.choice is None:
            current = sys_manager.screen_timeout
            self.choice = STEPS.index(current) if current in STEPS else STEPS.index(60)
        return self.choice

    def set_value(self, value):
        self.choice = value

    def text(self, value):
        return _label(STEPS[value])

    def on_done(self):
        if self.choice is not None:
            sys_manager.save_screen_timeout(STEPS[self.choice])
        self.choice = None
