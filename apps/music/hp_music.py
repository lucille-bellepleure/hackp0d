# Music app for the hackP0d: browse and play ~/Music through mpd.
#
# mpd runs as a user service (see setup/music/), music is synced from put.io
# by hackpod-musicsync.service. This module only talks to mpd on localhost.
import os
import subprocess
import time
import tkinter as tk

from config import *
from apps.shared.hp_menupage import Rendering
from apps.shared.hp_listpage import Entry, ListPage, InfoPage

MPD_HOST, MPD_PORT = "127.0.0.1", 6600


# ---------------------------------------------------------------- mpd helpers

def _mpd(fn, default=None):
    """Run fn(client) on a fresh mpd connection; return default if mpd is unavailable."""
    try:
        from mpd import MPDClient
        client = MPDClient()
        client.timeout = 5
        client.connect(MPD_HOST, MPD_PORT)
        try:
            return fn(client)
        finally:
            try:
                client.close()
                client.disconnect()
            except Exception:
                pass
    except Exception:
        return default


def _values(rows, key):
    """mpd 'list' results come back as dicts; return the non-empty values, sorted."""
    out = set()
    for row in rows or []:
        value = row.get(key) if isinstance(row, dict) else row
        if isinstance(value, list):
            out.update(v for v in value if v)
        elif value:
            out.add(value)
    return sorted(out, key=str.lower)


def _track_no(song):
    try:
        return int(str(song.get("track", "0")).split("/")[0])
    except ValueError:
        return 0


def _tag(song, key):
    """mpd returns a list when a file has the same tag more than once."""
    value = song.get(key, "")
    return " / ".join(value) if isinstance(value, list) else value


def _title(song):
    return _tag(song, "title") or song.get("file", "?").rsplit("/", 1)[-1]


def play_files(files, start=0):
    def go(c):
        c.clear()
        for f in files:
            c.add(f)
        c.play(start)
    _mpd(go)


def shuffle_all():
    def go(c):
        c.clear()
        c.add("/")
        c.shuffle()
        c.play()
    _mpd(go)


def toggle_play():
    def go(c):
        state = c.status().get("state")
        if state == "play":
            c.pause(1)
        elif state == "pause":
            c.pause(0)
        else:
            c.play()
    _mpd(go)


def next_track():
    _mpd(lambda c: c.next())


def prev_track():
    _mpd(lambda c: c.previous())


def seek(seconds):
    def go(c):
        status = c.status()
        if status.get("state") not in ("play", "pause"):
            return
        elapsed = float(status.get("elapsed", 0) or 0)
        total = float(status.get("duration", 0) or 0)
        target = max(0.0, elapsed + seconds)
        if total:
            target = min(target, max(0.0, total - 1))
        c.seekcur(f"{target:.1f}")
    _mpd(go)


def change_volume(delta):
    def go(c):
        vol = int(c.status().get("volume", 50))
        c.setvol(max(0, min(100, vol + delta)))
    _mpd(go)


def now_playing():
    def go(c):
        return c.status(), c.currentsong()
    return _mpd(go, default=(None, None))


_modes_cache = (0.0, None)
SHUFFLE_FILE = os.path.expanduser("~/.config/hackpod/shuffle")   # "albums" when album shuffle is on


def _album_shuffle_on():
    try:
        with open(SHUFFLE_FILE) as f:
            return f.read().strip() == "albums"
    except OSError:
        return False


def _set_album_shuffle(on):
    os.makedirs(os.path.dirname(SHUFFLE_FILE), exist_ok=True)
    with open(SHUFFLE_FILE, "w") as f:
        f.write("albums" if on else "")


def playback_modes():
    """(shuffle, repeat): shuffle in 'Off' / 'Songs' / 'Albums', repeat in 'Off' / 'One' / 'All'.
    Cached for 1 s (the menus redraw several times per second)."""
    global _modes_cache
    stamp, modes = _modes_cache
    if modes is not None and time.time() - stamp < 1:
        return modes
    status = _mpd(lambda c: c.status())
    if status is None:
        return ("Off", "Off")
    if status.get("random") == "1":
        shuffle = "Songs"
    elif _album_shuffle_on():
        shuffle = "Albums"
    else:
        shuffle = "Off"
    if status.get("repeat") != "1":
        repeat = "Off"
    elif status.get("single") == "1":
        repeat = "One"
    else:
        repeat = "All"
    modes = (shuffle, repeat)
    _modes_cache = (time.time(), modes)
    return modes


def _shuffle_albums(c):
    """Reorder the queue: albums in random order, tracks in order within each album.
    The playing song's album goes first. Uses moves, so playback isn't interrupted."""
    import random
    songs = c.playlistinfo()
    current = c.currentsong().get("id")
    albums, order = {}, []
    for song in songs:
        key = (_tag(song, "album") or song["file"].rsplit("/", 1)[0], _tag(song, "albumartist") or _tag(song, "artist"))
        if key not in albums:
            albums[key] = []
            order.append(key)
        albums[key].append(song)
    random.shuffle(order)
    for key in order:
        if any(song["id"] == current for song in albums[key]):
            order.remove(key)
            order.insert(0, key)
            break
    new_ids = [song["id"] for key in order
               for song in sorted(albums[key], key=lambda x: (str(x.get("disc", "0")), _track_no(x)))]
    c.command_list_ok_begin()
    for pos, song_id in enumerate(new_ids):
        c.moveid(song_id, pos)
    c.command_list_end()


def cycle_shuffle():
    """Off -> Songs -> Albums -> Off, like the iPod."""
    global _modes_cache
    shuffle, _ = playback_modes()
    nxt = {"Off": "Songs", "Songs": "Albums", "Albums": "Off"}[shuffle]

    def go(c):
        c.random(1 if nxt == "Songs" else 0)
        if nxt == "Albums":
            _shuffle_albums(c)
    _mpd(go)
    _set_album_shuffle(nxt == "Albums")
    _modes_cache = (0.0, None)


def cycle_repeat():
    """Off -> One -> All -> Off, like the iPod."""
    global _modes_cache
    _, repeat = playback_modes()
    nxt = {"Off": "One", "One": "All", "All": "Off"}[repeat]

    def go(c):
        c.repeat(0 if nxt == "Off" else 1)
        c.single(1 if nxt == "One" else 0)
    _mpd(go)
    _modes_cache = (0.0, None)


class ModeSetting():
    """A settings row whose value changes in place when selected (iPod style)."""
    def __init__(self, name, value, change):
        self.name = name
        self._value = value
        self.change = change
        self.has_sub_page = False
        self.is_title = False

    @property
    def header(self):
        return f"{self.name}: {self._value()}"

    def action(self, page):
        self.change()
        return None          # stay on the settings page


class MusicSettingsPage(ListPage):
    """Settings > Music"""
    def __init__(self, previous_page):
        super().__init__("Music", previous_page, [
            ModeSetting("Shuffle", lambda: playback_modes()[0], cycle_shuffle),
            ModeSetting("Repeat", lambda: playback_modes()[1], cycle_repeat),
        ])


def start_sync():
    subprocess.Popen(["systemctl", "--user", "start", "--no-block", "hackpod-musicsync.service"],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- menu pages

def _offline(previous):
    return InfoPage("Music", previous, ["Music service", "is not running"])


def artists_page(previous):
    names = _mpd(lambda c: _values(c.list("albumartist"), "albumartist")
                 or _values(c.list("artist"), "artist"))
    if names is None:
        return _offline(previous)
    return ListPage("Artists", previous,
                    [Entry(n, lambda page, n=n: albums_page(page, artist=n)) for n in names])


def albums_page(previous, artist=None):
    def fetch(c):
        if artist is None:
            return _values(c.list("album"), "album")
        return (_values(c.list("album", "albumartist", artist), "album")
                or _values(c.list("album", "artist", artist), "album"))
    names = _mpd(fetch)
    if names is None:
        return _offline(previous)
    return ListPage(artist or "Albums", previous,
                    [Entry(n, lambda page, n=n: album_songs_page(page, n, artist)) for n in names])


def _song_list(previous, header, songs):
    files = [s["file"] for s in songs]
    entries = [Entry("Play all", lambda page: (play_files(files), NowPlayingPage(page))[1])]
    for i, song in enumerate(songs):
        entries.append(Entry(_title(song), lambda page, i=i: (play_files(files, i), NowPlayingPage(page))[1],
                             has_sub_page=False))
    return ListPage(header, previous, entries)


def album_songs_page(previous, album, artist=None):
    def fetch(c):
        songs = c.find("album", album)
        if artist:
            songs = [s for s in songs
                     if artist in _values([s], "albumartist") + _values([s], "artist")] or songs
        return sorted(songs, key=lambda s: (str(s.get("disc", "0")), _track_no(s)))
    songs = _mpd(fetch)
    if songs is None:
        return _offline(previous)
    return _song_list(previous, album, songs)


def all_songs_page(previous):
    songs = _mpd(lambda c: [s for s in c.listallinfo() if "file" in s])
    if songs is None:
        return _offline(previous)
    return _song_list(previous, "Songs", sorted(songs, key=lambda s: _title(s).lower()))


def _shuffle(page):
    shuffle_all()
    return NowPlayingPage(page)


def _sync(page):
    start_sync()
    return InfoPage("Sync", page, ["Syncing with put.io...", "New songs appear", "when it's done"])


class MusicPage(ListPage):
    def __init__(self, previous_page):
        super().__init__("Music", previous_page, [
            Entry("Now Playing", lambda page: NowPlayingPage(page)),
            Entry("Shuffle all", _shuffle),
            Entry("Artists", artists_page),
            Entry("Albums", albums_page),
            Entry("Songs", all_songs_page),
            Entry("Sync now", _sync),
        ])


# ---------------------------------------------------------------- Now Playing

def _fmt(seconds):
    seconds = int(float(seconds or 0))
    return f"{seconds // 60}:{seconds % 60:02d}"


SCRUB_SECONDS = 5          # per wheel tick
SCRUB_TIMEOUT = 4          # back to volume after this long without turning
scrub_until = 0            # while time.time() < scrub_until the wheel scrubs


def scrubbing():
    return time.time() < scrub_until


class NowPlayingFrame(tk.Frame):
    def __init__(self, parent, controller):
        tk.Frame.__init__(self, parent)
        self.configure(bg=SPOT_BLACK)
        self.grid_columnconfigure(0, weight=1)
        header = tk.Label(self, text="Now Playing", font=LARGEFONT, background=SPOT_BLACK, foreground=SPOT_GREEN)
        header.grid(row=0, sticky='we')
        divider = tk.Canvas(self, bg=SPOT_GREEN, height=DIVIDER_HEIGHT, bd=0, highlightthickness=0)
        divider.grid(row=1, sticky="we", pady=10, padx=(10, 30))

        def label(row, font, color, pady=0):
            lbl = tk.Label(self, text="", font=font, background=SPOT_BLACK, foreground=color)
            lbl.grid(row=row, sticky="we", padx=(10, 30), pady=pady)
            return lbl
        self.title = label(2, LARGEFONT, SPOT_GREEN, pady=(6, 2))
        self.artist = label(3, MED_FONT, SPOT_WHITE)
        self.album = label(4, MED_FONT, SPOT_WHITE)

        self.bar = tk.Canvas(self, bg=SPOT_BLACK, height=10, bd=0, highlightthickness=1,
                             highlightbackground=SPOT_GREEN)
        self.bar.grid(row=5, sticky="we", padx=(30, 50), pady=(14, 4))
        self.fill = self.bar.create_rectangle(0, 0, 0, 12, fill=SPOT_GREEN, width=0)
        self.times = label(6, MED_FONT, SPOT_GREEN)
        self.state = label(7, MED_FONT, SPOT_WHITE, pady=(6, 0))
        self.modes = label(8, MED_FONT, SPOT_GREEN, pady=(2, 0))

    @staticmethod
    def _cut(text, n):
        return text if len(text) <= n else text[:n - 1] + "…"

    def update_now_playing(self):
        status, song = now_playing()
        shuffle, repeat = playback_modes()
        parts = ([f"shuffle {shuffle.lower()}"] if shuffle != "Off" else []) + \
                ([f"repeat {repeat.lower()}"] if repeat != "Off" else [])
        self.modes.configure(text="  ·  ".join(parts))
        if status is None:
            self.title.configure(text="Music service offline")
            for w in (self.artist, self.album, self.times, self.state):
                w.configure(text="")
            self.bar.coords(self.fill, 0, 0, 0, 12)
            return
        if not song:
            self.title.configure(text="Nothing playing")
            self.artist.configure(text="Pick something in Music")
            self.album.configure(text="")
            self.times.configure(text="")
            self.state.configure(text=f"vol {status.get('volume', '?')}%")
            self.bar.coords(self.fill, 0, 0, 0, 12)
            return
        self.title.configure(text=self._cut(_title(song), 24))
        self.artist.configure(text=self._cut(_tag(song, "artist"), 30))
        self.album.configure(text=self._cut(_tag(song, "album"), 30))
        elapsed = float(status.get("elapsed", 0) or 0)
        total = float(status.get("duration", song.get("time", 0)) or 0)
        width = self.bar.winfo_width()
        self.bar.coords(self.fill, 0, 0, int(width * elapsed / total) if total else 0, 12)
        self.times.configure(text=f"{_fmt(elapsed)} / {_fmt(total)}")
        if scrubbing():
            self.bar.configure(highlightthickness=3)
            self.state.configure(text="◀◀  scrubbing  ▶▶")
        else:
            self.bar.configure(highlightthickness=1)
            icon = {"play": "▶ playing", "pause": "❚❚ paused"}.get(status.get("state"), "■ stopped")
            self.state.configure(text=f"{icon}   vol {status.get('volume', '?')}%")


class NowPlayingRendering(Rendering):
    def __init__(self):
        super().__init__(NOW_PLAYING_RENDER)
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
        self.after_id = self.app.after(1000, self.refresh)

    def unsubscribe(self):
        super().unsubscribe()
        if self.after_id and self.app:
            self.app.after_cancel(self.after_id)
        self.after_id = None
        self.callback = None
        self.app = None


class NowPlayingPage():
    """Wheel = volume (or scrubbing after a center click), PLAY = play/pause,
    NEXT/PREV = skip, MENU = back."""
    def __init__(self, previous_page):
        self.header = "Now Playing"
        self.previous_page = previous_page
        self.has_sub_page = True      # so the center button reaches nav_select
        self.is_title = False
        self.live_render = NowPlayingRendering()

    def render(self):
        return self.live_render

    def _redraw(self):
        if self.live_render.callback:
            self.live_render.refresh()

    def nav_back(self):
        global scrub_until
        scrub_until = 0
        return self.previous_page

    def nav_select(self):
        global scrub_until
        scrub_until = 0 if scrubbing() else time.time() + SCRUB_TIMEOUT
        return self

    def _turn(self, direction):
        global scrub_until
        if scrubbing():
            seek(direction * SCRUB_SECONDS)
            scrub_until = time.time() + SCRUB_TIMEOUT
        else:
            change_volume(direction * 5)
        self._redraw()

    def nav_up(self):
        self._turn(+1)

    def nav_down(self):
        self._turn(-1)

    def nav_play(self):
        toggle_play()
        self._redraw()

    def nav_next(self):
        next_track()
        self._redraw()

    def nav_prev(self):
        prev_track()
        self._redraw()
