# Theme picker for the hackP0d settings menu
import os
import subprocess
import sys
from apps.shared.hp_menupage import MenuPage
from config import MENU_PAGE_SIZE
import theme


class _ThemeLine():
    def __init__(self, name):
        self.name = name
        current = name == theme.CURRENT_THEME
        self.header = ("✓ " if current else "   ") + name
        self.is_title = False
        self.has_sub_page = False


class ThemePage(MenuPage):
    def __init__(self, previous_page):
        super().__init__("Theme", previous_page, has_sub_page=True)
        self.lines = [_ThemeLine(name) for name in theme.THEMES]
        # Start with the cursor on the current theme
        names = list(theme.THEMES)
        self.index = names.index(theme.CURRENT_THEME)
        self.page_start = max(0, self.index - MENU_PAGE_SIZE + 1)

    def total_size(self):
        return len(self.lines)

    def page_at(self, index):
        return self.lines[index]

    def nav_select(self):
        name = self.lines[self.index].name
        if name == theme.CURRENT_THEME:
            return self.previous_page
        theme.save_theme_name(name)
        # Boot-log colour on the LCD follows the theme (takes effect next boot)
        accent, background, _ = theme.THEMES[name]
        script = os.path.join(os.path.dirname(os.path.abspath(theme.__file__)), "setup", "set_console_color.sh")
        subprocess.run(["sudo", "-n", script, accent, background],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # Colours are read once at startup: restart the app in place.
        os.execv(sys.executable, sys.orig_argv)   # keep interpreter flags like -u
