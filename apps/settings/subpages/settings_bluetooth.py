# Bluetooth settings for the hackP0d: find, pair, pick and forget speakers/headphones.
#
# Everything goes through `bluetoothctl` in a background thread so the wheel never
# freezes; the pages only read the shared state and redraw ~4x per second.
import os
import re
import subprocess
import threading
import time

from apps.shared.hp_listpage import Entry, DynamicListPage

ANSI = re.compile(r"\x1b\[[0-9;]*m")
MAC = re.compile(r"Device ([0-9A-F:]{17}) ?(.*)")
SCAN_SECONDS = 20
REFRESH_SECONDS = 3
STATUS_SECONDS = 5


def _ctl(*args, timeout=30):
    try:
        out = subprocess.run(["bluetoothctl", *args], capture_output=True, text=True, timeout=timeout)
        return ANSI.sub("", out.stdout + out.stderr)
    except Exception:
        return ""


def _macs(*args):
    return [m.group(1) for m in (MAC.search(l) for l in _ctl("devices", *args).splitlines()) if m]


class Device():
    def __init__(self, mac, info):
        self.mac = mac
        self.name = info.get("Name") or info.get("Alias") or mac
        self.has_name = "Name" in info
        self.paired = info.get("Paired") == "yes"
        self.connected = info.get("Connected") == "yes"
        icon = info.get("Icon", "")
        self.audio = icon.startswith("audio") or "Audio Sink" in info.get("_uuids", "")


def _device(mac):
    info, uuids = {}, []
    for line in _ctl("info", mac).splitlines():
        key, _, value = line.strip().partition(":")
        if key == "UUID":
            uuids.append(value)
        elif value and key not in info:
            info[key] = value.strip()
    info["_uuids"] = " ".join(uuids)
    return Device(mac, info)


class BluetoothState():
    """Shared, thread-safe view of the adapter, refreshed in the background."""
    def __init__(self):
        self.lock = threading.Lock()
        self.powered = None
        self.devices = []
        self.busy = None              # e.g. "Connecting..." while an action runs
        self.scanning = False
        self.message = None
        self.message_time = 0
        self.last_refresh = 0
        self.refreshing = False

    # -- reading
    def header(self, default):
        if self.busy:
            return self.busy
        if self.message and time.time() - self.message_time < STATUS_SECONDS:
            return self.message
        return default

    def maybe_refresh(self):
        if self.refreshing or self.busy or time.time() - self.last_refresh < REFRESH_SECONDS:
            return
        self.refreshing = True
        threading.Thread(target=self._refresh, daemon=True).start()

    def _refresh(self):
        try:
            powered = "Powered: yes" in _ctl("show")
            devices = [_device(mac) for mac in _macs()]
            with self.lock:
                self.powered = powered
                self.devices = devices
        finally:
            self.last_refresh = time.time()
            self.refreshing = False

    def paired(self):
        return sorted((d for d in self.devices if d.paired), key=lambda d: (not d.connected, d.name.lower()))

    def found(self):
        new = [d for d in self.devices if not d.paired and d.has_name]
        return sorted(new, key=lambda d: (not d.audio, d.name.lower()))

    # -- actions (each runs in its own thread)
    def _run(self, busy, work):
        if self.busy:
            return
        self.busy = busy

        def go():
            try:
                result = work()
            except Exception:
                result = "Failed"
            self._refresh()
            self.message, self.message_time = result, time.time()
            self.busy = None
        threading.Thread(target=go, daemon=True).start()

    def power_on(self):
        def work():
            subprocess.run(["sudo", "-n", "rfkill", "unblock", "bluetooth"], capture_output=True)
            ok = "succeeded" in _ctl("power", "on")
            return "Bluetooth on" if ok else "Could not turn on"
        self._run("Turning on...", work)

    def scan(self):
        if self.scanning:
            return
        self.scanning = True

        def go():
            try:
                _ctl("power", "on")
                # Speakers/headphones are classic Bluetooth; skip the BLE noise.
                out = _ctl("--timeout", str(SCAN_SECONDS), "scan", "bredr", timeout=SCAN_SECONDS + 10)
                if "Invalid" in out or "not available" in out:
                    _ctl("--timeout", str(SCAN_SECONDS), "scan", "on", timeout=SCAN_SECONDS + 10)
            finally:
                self.scanning = False
                self._refresh()
        threading.Thread(target=go, daemon=True).start()

    def _connect_only(self, device):
        # One audio output at a time: drop whatever else is connected first.
        for other in self.devices:
            if other.connected and other.mac != device.mac:
                _ctl("disconnect", other.mac)
        out = _ctl("connect", device.mac, timeout=40)
        return "Connection successful" in out or _device(device.mac).connected

    def connect(self, device):
        user_disconnected.discard(device.mac)
        self._run("Connecting...",
                  lambda: "Connected" if self._connect_only(device) else "Could not connect")

    def pair(self, device):
        def work():
            _ctl("scan", "off")
            out = _ctl("pair", device.mac, timeout=40)
            if "Pairing successful" not in out and "AlreadyExists" not in out \
                    and not _device(device.mac).paired:
                return "Pairing failed"
            _ctl("trust", device.mac)
            return "Connected" if self._connect_only(device) else "Paired"
        self._run("Pairing...", work)

    def disconnect(self, device):
        user_disconnected.add(device.mac)
        self._run("Disconnecting...", lambda: (_ctl("disconnect", device.mac), "Disconnected")[1])

    def forget(self, device):
        user_disconnected.add(device.mac)
        self._run("Forgetting...", lambda: (_ctl("remove", device.mac), "Forgotten")[1])


STATE = BluetoothState()

AUDIO_CHECK_SECONDS = 20
FAST_RECONNECT_SECONDS = 180      # after start: try the last device every check...
SLOW_RECONNECT_SECONDS = 60       # ...then once a minute
LAST_DEVICE_FILE = os.path.expanduser("~/.config/hackpod/bt-last")
user_disconnected = set()         # MACs the user disconnected on purpose: don't auto-reconnect
maxed = set()                     # MACs whose output volume we already set to 100% this connection


def _max_volume(mac):
    """Volume is controlled in the hackpod (mpd); keep the Bluetooth sink itself at 100%.
    WirePlumber restores its own saved level (often 40%), so set it on every connect."""
    node = "bluez_output." + mac.replace(":", "_")
    status = subprocess.run(["wpctl", "status"], capture_output=True, text=True, timeout=10).stdout
    for line in status.split("Sinks:", 1)[-1].split("Sources:", 1)[0].splitlines():
        m = re.search(r"(\d+)\. ", line)
        if not m:
            continue
        info = subprocess.run(["wpctl", "inspect", m.group(1)], capture_output=True, text=True, timeout=10).stdout
        if node in info:
            subprocess.run(["wpctl", "set-volume", m.group(1), "1.0"], timeout=10)
            return True
    return False


def _load_last():
    try:
        with open(LAST_DEVICE_FILE) as f:
            return f.read().strip() or None
    except OSError:
        return None


def _save_last(mac):
    if mac and mac != _load_last():
        os.makedirs(os.path.dirname(LAST_DEVICE_FILE), exist_ok=True)
        with open(LAST_DEVICE_FILE, "w") as f:
            f.write(mac)


def _wlog(*args):
    print(time.strftime("%H:%M:%S"), "[bluetooth]", *args, flush=True)


def _audio_watchdog():
    """Keeps Bluetooth audio working without touching the menu:
    - reconnects the last used speaker/earbuds (at boot, or when they come back in range)
    - if PipeWire lost a device that is still 'connected' (silent), reconnects it."""
    started = time.time()
    last_try = 0
    while True:
        time.sleep(AUDIO_CHECK_SECONDS)
        try:
            if STATE.busy or STATE.scanning:
                continue
            status = subprocess.run(["wpctl", "status"], capture_output=True, text=True, timeout=10).stdout
            sinks = status.split("Sinks:", 1)[1].split("Sources:", 1)[0] if "Sinks:" in status else ""
            audio = [d for d in (_device(m) for m in _macs("Connected")) if d.audio]
            for d in audio:
                if d.name in sinks:
                    _save_last(d.mac)
                    user_disconnected.discard(d.mac)
                    if d.mac not in maxed and _max_volume(d.mac):
                        maxed.add(d.mac)
                        _wlog("output volume 100% for", d.name)
                else:
                    _wlog("no audio sink for", d.name, "- reconnecting")
                    _ctl("disconnect", d.mac)
                    time.sleep(3)
                    _ctl("connect", d.mac, timeout=40)
            maxed.intersection_update(d.mac for d in audio)   # forget devices that left
            last = _load_last()
            if audio or not last or last in user_disconnected:
                continue
            interval = AUDIO_CHECK_SECONDS if time.time() - started < FAST_RECONNECT_SECONDS \
                else SLOW_RECONNECT_SECONDS
            if time.time() - last_try >= interval:
                last_try = time.time()
                if "Connection successful" in _ctl("connect", last, timeout=20):
                    _wlog("auto-connected", last)
                    STATE.last_refresh = 0
        except Exception as e:
            _wlog("watchdog:", e)


threading.Thread(target=_audio_watchdog, daemon=True).start()


def _label(device):
    return ("✓ " if device.connected else "   ") + device.name


class DevicePage(DynamicListPage):
    def __init__(self, previous_page, device):
        self.device = device
        super().__init__(device.name, previous_page)

    def build(self):
        d = next((x for x in STATE.devices if x.mac == self.device.mac), self.device)
        self.header = STATE.header(d.name)
        first = (Entry("Disconnect", lambda p: (STATE.disconnect(d), p.previous_page)[1], has_sub_page=False)
                 if d.connected else
                 Entry("Connect", lambda p: (STATE.connect(d), p.previous_page)[1], has_sub_page=False))
        return [first, Entry("Forget", lambda p: (STATE.forget(d), p.previous_page)[1], has_sub_page=False)]

    def render(self):
        STATE.maybe_refresh()
        return super().render()


class ScanPage(DynamicListPage):
    """Lists devices that are not paired yet; selecting one pairs and connects it."""
    def __init__(self, previous_page):
        STATE.scan()
        super().__init__("Searching...", previous_page)

    def build(self):
        self.header = STATE.header("Searching..." if STATE.scanning else "New devices")
        found = STATE.found()
        entries = [Entry(d.name, lambda p, d=d: (STATE.pair(d), p.previous_page)[1], has_sub_page=False)
                   for d in found]
        if not STATE.scanning:
            entries.append(Entry("Search again", lambda p: STATE.scan(), has_sub_page=False))
        elif not found:
            entries.append(Entry("Put speaker in", has_sub_page=False, is_title=True))
            entries.append(Entry("pairing mode", has_sub_page=False, is_title=True))
        return entries

    def render(self):
        STATE.maybe_refresh()
        return super().render()


class BluetoothPage(DynamicListPage):
    def __init__(self, previous_page):
        super().__init__("Bluetooth", previous_page)
        STATE.maybe_refresh()

    def build(self):
        self.header = STATE.header("Bluetooth")
        if STATE.powered is False:
            return [Entry("Turn Bluetooth on", lambda p: STATE.power_on(), has_sub_page=False)]
        entries = [Entry("Find new devices", lambda p: ScanPage(p))]
        entries += [Entry(_label(d), lambda p, d=d: DevicePage(p, d)) for d in STATE.paired()]
        return entries

    def render(self):
        STATE.maybe_refresh()
        return super().render()
