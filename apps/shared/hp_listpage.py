# Generic list menus for the hackP0d: entries with an action instead of fixed sub pages.
from apps.shared.hp_menupage import MenuPage


class Entry():
    def __init__(self, header, action=None, has_sub_page=True, is_title=False):
        self.header = header
        self.action = action          # action(page) -> page to show, or None to stay
        self.has_sub_page = has_sub_page
        self.is_title = is_title


class ListPage(MenuPage):
    """A menu built from a list of Entry objects."""
    def __init__(self, header, previous_page, entries):
        super().__init__(header, previous_page, has_sub_page=True)
        self.entries = entries or [Entry("(nothing here yet)", has_sub_page=False, is_title=True)]

    def total_size(self):
        return len(self.entries)

    def page_at(self, index):
        return self.entries[index]

    def nav_select(self):
        if self.index >= len(self.entries):
            return self
        entry = self.entries[self.index]
        if entry.action is None:
            return self
        return entry.action(self) or self


class InfoPage(ListPage):
    def __init__(self, header, previous_page, lines):
        super().__init__(header, previous_page,
                         [Entry(text, has_sub_page=False, is_title=True) for text in lines])


class DynamicListPage(ListPage):
    """A ListPage whose entries are rebuilt from build() every time it is drawn."""
    def __init__(self, header, previous_page):
        super().__init__(header, previous_page, [])
        self.entries = self.build()

    def build(self):
        return []

    def render(self):
        self.entries = self.build() or [Entry("(nothing here yet)", has_sub_page=False, is_title=True)]
        # Keep the cursor inside the list when it shrinks.
        last = len(self.entries) - 1
        if self.index > last:
            self.index = last
        if self.page_start > self.index:
            self.page_start = self.index
        return super().render()
