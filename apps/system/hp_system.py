# System pages for the hackP0d: About, Reboot, Shut down
import os
import shutil
import socket
import subprocess
import tkinter as tk
from config import *
import sys_manager
from apps.shared.hp_menupage import MenuPage, Rendering


# ---------------------------------------------------------------- system info

def _read(path, default=""):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def _uptime():
    secs = int(float(_read("/proc/uptime", "0").split()[0]))
    h, rem = divmod(secs, 3600)
    return f"{h}h {rem // 60:02d}m"


def _cpu_temp():
    milli = _read("/sys/class/thermal/thermal_zone0/temp")
    return f"{int(milli) / 1000:.0f}°C" if milli.isdigit() else "?"


def _os_name():
    for line in _read("/etc/os-release").splitlines():
        if line.startswith("PRETTY_NAME="):
            return line.split("=", 1)[1].strip('"').replace("GNU/Linux ", "")
    return "?"


def _free_space():
    try:
        free = shutil.disk_usage("/").free
        return f"{free / 1e9:.1f} GB free"
    except OSError:
        return "?"


def about_lines():
    return [
        ("Host", socket.gethostname()),
        ("IP", sys_manager.wifi_ip or "offline"),
        ("Uptime", _uptime()),
        ("CPU", _cpu_temp()),
        ("OS", _os_name()),
        ("Disk", _free_space()),
    ]


# ---------------------------------------------------------------- About screen

class AboutFrame(tk.Frame):
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.configure(bg=SPOT_BLACK)
        header = tk.Label(self, text="About", font=LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN)
        header.grid(sticky='we', padx=(0, 10))
        self.grid_columnconfigure(0, weight=1)
        divider = tk.Canvas(self)
        divider.configure(bg=SPOT_GREEN, height=DIVIDER_HEIGHT, bd=0, highlightthickness=0, relief='ridge')
        divider.grid(row=1, column=0, sticky="we", pady=10, padx=(10, 30))
        content = tk.Frame(self, bg=SPOT_BLACK)
        content.grid(row=2, column=0, sticky="nswe", padx=(20, 30))
        content.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.value_labels = []
        for row, (name, value) in enumerate(about_lines()):
            tk.Label(content, text=name, font=LARGEFONT, anchor="w",
                     background=SPOT_BLACK, foreground=SPOT_WHITE).grid(row=row, column=0, sticky="w", padx=(0, 12))
            val = tk.Label(content, text=value, font=LARGEFONT, anchor="w",
                           background=SPOT_BLACK, foreground=SPOT_GREEN)
            val.grid(row=row, column=1, sticky="w")
            self.value_labels.append(val)

    def update_info(self):
        for label, (_, value) in zip(self.value_labels, about_lines()):
            label.configure(text=value)


class AboutRendering(Rendering):
    def __init__(self):
        super().__init__(ABOUT_RENDER)
        self.callback = None
        self.after_id = None
        self.app = None

    def subscribe(self, app, callback):
        if callback == self.callback:
            return
        new_callback = self.callback is None
        self.callback = callback
        self.app = app
        if new_callback:
            self.refresh()

    def refresh(self):
        if not self.callback:
            return
        if self.after_id:
            self.app.after_cancel(self.after_id)
        self.callback()
        self.after_id = self.app.after(2000, self.refresh)

    def unsubscribe(self):
        super().unsubscribe()
        if self.after_id and self.app:
            self.app.after_cancel(self.after_id)
        self.after_id = None
        self.callback = None
        self.app = None


class AboutPage():
    def __init__(self, previous_page):
        self.header = "About"
        self.previous_page = previous_page
        self.has_sub_page = True
        self.is_title = False
        self.live_render = AboutRendering()

    def nav_back(self):
        return self.previous_page

    def render(self):
        return self.live_render


# ---------------------------------------------------------------- Reboot / Shut down

class _Line():
    """A plain, non-navigable line in a menu."""
    def __init__(self, header, is_title=False):
        self.header = header
        self.is_title = is_title
        self.has_sub_page = False


class MessagePage(MenuPage):
    """Final screen shown while the Pi reboots or powers off."""
    def __init__(self, header, lines):
        super().__init__(header, None, has_sub_page=False)
        self.lines = [_Line(text, is_title=True) for text in lines]

    def total_size(self):
        return len(self.lines)

    def page_at(self, index):
        return self.lines[index]


class ConfirmPage(MenuPage):
    """'Cancel' / 'Yes, <action>' — the action only runs on an explicit Yes."""
    def __init__(self, previous_page, header, confirm_text, systemctl_verb, message_lines):
        super().__init__(header, previous_page, has_sub_page=True)
        self.lines = [_Line("Cancel"), _Line(confirm_text)]
        self.verb = systemctl_verb
        self.message_lines = message_lines

    def total_size(self):
        return len(self.lines)

    def page_at(self, index):
        return self.lines[index]

    def nav_select(self):
        if self.index != 1:
            self.index = 0
            return self.previous_page
        return power_action(self.verb, self.header, self.message_lines)


SHUTDOWN_LINES = ["Shutting down...", "Wait 15 s, then", "slide Hold to off"]


def power_action(verb, header="Shut down", message_lines=SHUTDOWN_LINES):
    """Run `systemctl <verb>` (poweroff/reboot) and return the page to show meanwhile."""
    # Small delay so the message is drawn before the system goes down.
    # Plain systemctl works for the auto-logged-in console user; sudo -n is the fallback.
    subprocess.Popen(["sh", "-c", f"sleep 1; systemctl {verb} || sudo -n systemctl {verb}"],
                     start_new_session=True)
    return MessagePage(header, message_lines)


def RebootPage(previous_page):
    return ConfirmPage(previous_page, "Reboot", "Yes, reboot", "reboot",
                       ["Rebooting...", "Back in about a minute"])


def ShutdownPage(previous_page):
    return ConfirmPage(previous_page, "Shut down", "Yes, shut down", "poweroff", SHUTDOWN_LINES)
