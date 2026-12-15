# A full-screen slider for the hackP0d: turn the wheel to change a value, MENU or
# center to go back (like the volume bar on a real iPod).
import tkinter as tk

from config import *
from apps.shared.hp_menupage import Rendering


class SliderRendering(Rendering):
    def __init__(self, header, value, text):
        super().__init__(SLIDER_RENDER)
        self.header = header
        self.value = value          # 0-100, how full the bar is
        self.text = text            # big label above the bar, e.g. "60%"


class SliderFrame(tk.Frame):
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.configure(bg=SPOT_BLACK)
        self.grid_columnconfigure(0, weight=1)
        self.header = tk.Label(self, text="", font=LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN)
        self.header.grid(row=0, sticky='we')
        divider = tk.Canvas(self, bg=SPOT_GREEN, height=DIVIDER_HEIGHT, bd=0, highlightthickness=0)
        divider.grid(row=1, sticky="we", pady=10, padx=(10, 30))
        self.value = tk.Label(self, text="", font=LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN)
        self.value.grid(row=2, sticky='we', pady=(24, 10))
        self.bar = tk.Canvas(self, bg=SPOT_BLACK, height=18, bd=0, highlightthickness=2,
                             highlightbackground=SPOT_GREEN)
        self.bar.grid(row=3, sticky="we", padx=(30, 50))
        self.fill = self.bar.create_rectangle(0, 0, 0, 22, fill=SPOT_GREEN, width=0)
        hint = tk.Label(self, text="turn the wheel  ·  MENU = done", font=MED_FONT,
                        background=SPOT_BLACK, foreground=SPOT_WHITE)
        hint.grid(row=4, sticky='we', pady=(22, 0))

    def update_slider(self, rendering):
        self.header.configure(text=rendering.header)
        self.value.configure(text=rendering.text)
        width = max(self.bar.winfo_width(), 1)
        self.bar.coords(self.fill, 0, 0, int(width * rendering.value / 100), 22)


class SliderPage():
    """Base page: subclasses implement get_value() and set_value(v); on_done() when leaving."""
    def __init__(self, header, previous_page, step=5, minimum=0, maximum=100):
        self.header = header
        self.previous_page = previous_page
        self.step, self.minimum, self.maximum = step, minimum, maximum
        self.has_sub_page = True
        self.is_title = False

    def get_value(self):
        return 0

    def set_value(self, value):
        pass

    def on_done(self):
        pass

    def text(self, value):
        return f"{value}%"

    def _change(self, delta):
        value = max(self.minimum, min(self.maximum, self.get_value() + delta))
        self.set_value(value)

    def nav_up(self):
        self._change(+self.step)

    def nav_down(self):
        self._change(-self.step)

    def nav_select(self):
        self.on_done()
        return self.previous_page

    def nav_back(self):
        self.on_done()
        return self.previous_page

    def nav_play(self):
        from apps.music import hp_music
        hp_music.toggle_play()

    def nav_next(self):
        from apps.music import hp_music
        hp_music.next_track()

    def nav_prev(self):
        from apps.music import hp_music
        hp_music.prev_track()

    def render(self):
        value = self.get_value()
        span = (self.maximum - self.minimum) or 1
        return SliderRendering(self.header, int(100 * (value - self.minimum) / span), self.text(value))
