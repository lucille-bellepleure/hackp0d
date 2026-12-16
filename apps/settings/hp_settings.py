# Settings Menu for the hackP0d
# MIT / mplur.eth 2023
from apps.shared.hp_menupage import MenuPage
from apps.settings.subpages.settings_wifi import WifiPage, WifiCommand
from apps.settings.subpages.settings_theme import ThemePage
from apps.settings.subpages.settings_bluetooth import BluetoothPage
from apps.settings.subpages.settings_brightness import BrightnessPage
from apps.settings.subpages.settings_screen_timeout import ScreenTimeoutPage
from apps.settings.subpages.settings_font_size import FontSizePage
from apps.music.hp_music import MusicSettingsPage

class SubMenu(MenuPage):
    """A plain menu of sub pages, e.g. Settings > Display."""
    def __init__(self, header, previous_page, make_pages):
        super().__init__(header, previous_page, has_sub_page=True)
        self.pages = make_pages(self)

    def total_size(self):
        return len(self.pages)

    def page_at(self, index):
        return self.pages[index]


class SettingsPage(MenuPage):
    """Per-app settings first (Music, Display), then system (Wi-Fi, Bluetooth)."""
    def __init__(self, previous_page):
        super().__init__("Settings", previous_page, has_sub_page=True)
        self.pages = [
            MusicSettingsPage(self),
            SubMenu("Display", self, lambda parent: [BrightnessPage(parent), ScreenTimeoutPage(parent), FontSizePage(parent), ThemePage(parent)]),
            WifiPage(self, "Wi-Fi", WifiCommand()),
            BluetoothPage(self),
        ]
        self.index = 0
        self.page_start = 0

    def get_pages(self):
        return self.pages
    
    def total_size(self):
        return len(self.get_pages())

    def page_at(self, index):
        return self.get_pages()[index]

class WifiCommand():
    def __init__(self, runnable = lambda:()):
        self.has_run = False
        self.runnable = runnable
    
    def run(self):
        self.has_run = True
        self.runnable()
