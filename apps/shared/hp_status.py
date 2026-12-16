# The status bar at the top of every screen:
#   left:  play/pause, shuffle, repeat      middle: title      right: Bluetooth, Wi-Fi
# Each bar refreshes itself once a second while visible; the state is shared and cached.
import time
import tkinter as tk

from config import *

REFRESH_MS = 1000
_cache = (0.0, None)


def current_state():
    """{'play': 'play'|'pause'|None, 'shuffle': bool, 'repeat': 'Off'|'One'|'All', 'bt': bool, 'wifi': bool}"""
    global _cache
    stamp, state = _cache
    if state is not None and time.time() - stamp < 0.9:
        return state
    import sys_manager
    from apps.music import hp_music
    from apps.settings.subpages import settings_bluetooth
    status, _ = hp_music.now_playing()
    shuffle, repeat = hp_music.playback_modes()
    state = {
        "play": (status or {}).get("state") if (status or {}).get("state") in ("play", "pause") else None,
        "shuffle": shuffle != "Off",
        "repeat": repeat,
        "bt": settings_bluetooth.audio_connected,
        "wifi": bool(sys_manager.has_internet),
    }
    _cache = (time.time(), state)
    return state


_icons = {}


def _icon(name):
    """Theme-tinted, scaled icon, created once and shared by all bars."""
    if name not in _icons:
        from PIL import ImageTk, Image
        from tools import tint, flattenAlpha
        img = Image.open(f"images/{name}.png")
        if name != "pod_space":
            img = tint(img, SPOT_GREEN)
        _icons[name] = ImageTk.PhotoImage(flattenAlpha(img))
    return _icons[name]


class StatusBar(tk.Frame):
    def __init__(self, parent, title=""):
        tk.Frame.__init__(self, parent, bg=SPOT_BLACK)
        # Equal-width sides keep the title centred whatever icons are shown.
        self.grid_columnconfigure(0, weight=1, uniform="side")
        self.grid_columnconfigure(1, weight=3)
        self.grid_columnconfigure(2, weight=1, uniform="side")
        left = tk.Frame(self, bg=SPOT_BLACK)
        left.grid(row=0, column=0, sticky="w")
        self.title = tk.Label(self, text=title, font=LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN)
        self.title.grid(row=0, column=1, sticky="we")
        right = tk.Frame(self, bg=SPOT_BLACK)
        right.grid(row=0, column=2, sticky="e")

        def slot(frame, padx=(0, 3)):
            lbl = tk.Label(frame, image=_icon("pod_space"), background=SPOT_BLACK, bd=0)
            lbl.pack(side="left", padx=padx)
            return lbl
        self.play = slot(left)
        self.shuffle = slot(left)
        self.repeat = slot(left)
        self.bt = slot(right)
        self.wifi = slot(right, padx=0)
        self.after(50, self._tick)

    def set_title(self, text):
        text = text if len(text) < 20 else text[:17] + "..."
        if self.title.cget("text") != text:
            self.title.configure(text=text)

    def refresh(self):
        s = current_state()
        self._show(self.play, {"play": "pod_play", "pause": "pod_pause"}.get(s["play"], "pod_space"))
        self._show(self.shuffle, "pod_shuffle" if s["shuffle"] else "pod_space")
        self._show(self.repeat, {"One": "pod_repeat_one", "All": "pod_repeat"}.get(s["repeat"], "pod_space"))
        self._show(self.bt, "pod_bluetooth" if s["bt"] else "pod_space")
        self._show(self.wifi, "hackpod_wifi" if s["wifi"] else "pod_space")

    @staticmethod
    def _show(lbl, name):
        img = _icon(name)
        if lbl.cget("image") != str(img):
            lbl.configure(image=img)

    def _tick(self):
        try:
            import sys_manager
            if sys_manager.screen_on and self.winfo_ismapped():
                self.refresh()
        except tk.TclError:
            return
        except Exception as e:
            print("[status]", e, flush=True)
        self.after(REFRESH_MS, self._tick)
