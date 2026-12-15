# Backlight brightness: a slider on the wheel. Changes apply live and are saved on MENU/center.
from apps.shared.hp_slider import SliderPage
import sys_manager

MIN_BRIGHTNESS = 5   # never fully dark: 0 is reserved for screen sleep


class BrightnessPage(SliderPage):
    def __init__(self, previous_page):
        super().__init__("Brightness", previous_page, step=5, minimum=MIN_BRIGHTNESS, maximum=100)
        self.level = None

    def get_value(self):
        if self.level is None:
            self.level = sys_manager.load_brightness()
        return self.level

    def set_value(self, value):
        self.level = value
        sys_manager.set_brightness(value)

    def on_done(self):
        if self.level is not None:
            sys_manager.save_brightness(self.level)
        self.level = None
