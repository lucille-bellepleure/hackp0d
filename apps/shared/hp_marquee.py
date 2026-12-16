# Horizontal scrolling for labels whose text doesn't fit (like the iPod's song titles).
# Works per character: the UI font is monospace, so characters are equally wide.
import tkinter as tk
import tkinter.font as tkfont

import sys_manager

TICK_MS = 250          # one character every 250 ms
PAUSE_TICKS = 6        # wait ~1.5 s at the start before scrolling (and after each loop)
GAP = "   "            # spacing between the end and the restart of the text


class Marquee():
    """Wraps a tk.Label. set(text) shows text; if it's too wide and scrolling is on,
    the text scrolls; otherwise it's cut off with an ellipsis."""
    def __init__(self, label, font, margin=0, scroll=True):
        self.label = label
        self.char_w = max(1, tkfont.Font(root=label, font=font).measure("0"))
        self.margin = margin          # pixels inside the label not available for text
        self.scroll = scroll
        self.text = ""
        self.offset = 0
        self.pause = PAUSE_TICKS
        self.label.after(TICK_MS, self._tick)

    def capacity(self):
        width = self.label.winfo_width() - self.margin
        if width <= 1:                       # not laid out yet: assume the screen width
            width = self.label.winfo_toplevel().winfo_width() - 60
        return max(4, width // self.char_w)

    def set(self, text, scroll=None):
        text = text or ""
        if scroll is not None and scroll != self.scroll:
            self.scroll = scroll
            self.offset, self.pause = 0, PAUSE_TICKS
        if text != self.text:
            self.text = text
            self.offset, self.pause = 0, PAUSE_TICKS
        self._draw()

    def _draw(self):
        cap = self.capacity()
        if len(self.text) <= cap:
            shown = self.text
        elif not self.scroll:
            shown = self.text[:cap - 1] + "…"
        else:
            loop = self.text + GAP + self.text
            shown = loop[self.offset:self.offset + cap]
        if self.label.cget("text") != shown:
            self.label.configure(text=shown)

    def _tick(self):
        try:
            if self.scroll and sys_manager.screen_on and len(self.text) > self.capacity():
                if self.pause > 0:
                    self.pause -= 1
                else:
                    self.offset += 1
                    if self.offset >= len(self.text) + len(GAP):
                        self.offset, self.pause = 0, PAUSE_TICKS
                self._draw()
        except tk.TclError:
            return                            # widget destroyed
        self.label.after(TICK_MS, self._tick)
