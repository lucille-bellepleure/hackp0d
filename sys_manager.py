import threading
import requests
import time
import os
from wifi import Cell, Scheme
import subprocess
import socket

has_internet = True
wifi_ssid = "Unknown"
wifi_ip = ""
wifi_host = ""

screen_on = True

def _backlight(on):
    """Switch the LCD backlight (fbtft drives it via GPIO18). bl_power: 0 = on, 4 = off."""
    import glob
    for path in glob.glob("/sys/class/backlight/*/bl_power"):
        try:
            with open(path, "w") as f:
                f.write("0" if on else "4")
        except OSError:
            subprocess.run(["sudo", "-n", "tee", path], input=b"0" if on else b"4",
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

BRIGHTNESS_FILE = os.path.expanduser("~/.config/hackpod/brightness")
SCREEN_TIMEOUT_FILE = os.path.expanduser("~/.config/hackpod/screen-timeout")
SCREEN_TIMEOUT_DEFAULT = 60

def _load_screen_timeout():
    try:
        with open(SCREEN_TIMEOUT_FILE) as f:
            return max(0, int(f.read().strip()))
    except (OSError, ValueError):
        return SCREEN_TIMEOUT_DEFAULT

screen_timeout = _load_screen_timeout()   # seconds; 0 = never

def save_screen_timeout(seconds):
    global screen_timeout
    screen_timeout = seconds
    os.makedirs(os.path.dirname(SCREEN_TIMEOUT_FILE), exist_ok=True)
    with open(SCREEN_TIMEOUT_FILE, "w") as f:
        f.write(str(seconds))

def load_brightness():
    try:
        with open(BRIGHTNESS_FILE) as f:
            return max(5, min(100, int(f.read().strip())))
    except (OSError, ValueError):
        return 100

def save_brightness(level):
    os.makedirs(os.path.dirname(BRIGHTNESS_FILE), exist_ok=True)
    with open(BRIGHTNESS_FILE, "w") as f:
        f.write(str(level))

def _log(msg):
    print(time.strftime("%H:%M:%S"), "[screen]", msg, flush=True)

def set_brightness(level):
    """PWM the backlight via the clickwheel driver (it owns the GPIOs through pigpio)."""
    _log(f"brightness {level}")
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.sendto(bytes([max(0, min(100, int(level)))]), ("127.0.0.1", 9091))
        s.close()
    except OSError:
        pass

def screen_sleep():
    global screen_on
    screen_on = False
    _log("sleep")
    set_brightness(0)
    _backlight(False)

def screen_wake():
    global screen_on
    screen_on = True
    _log("wake")
    _backlight(True)
    set_brightness(load_brightness())

def check_internet(request):
    global has_internet
    try:
        result = request()
        has_internet = True
    except Exception as _:
        print("no ints")
        result = None
        has_internet = False
    return result

def get_wifi_networks():
    get_wifi_ssid()

def get_wifi_ssid():
    global has_internet
    global wifi_ssid
    global wifi_host
    global wifi_ip
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('192.255.255.255', 1))
        IP = s.getsockname()[0]
        output = subprocess.check_output(['iwgetid']).decode()
        wifi_ssid = output.split('"')[1]
        wifi_host = socket.gethostname()   
        wifi_ip = IP   
        has_internet = True
        print("Your Computer Name is:"+wifi_host)   
        print("Your Computer IP Address is:"+wifi_ip)   
        print("Connected Wifi SSID: " + output.split('"')[1])
    except Exception as e:
        has_internet = False
        print(e)

get_wifi = threading.Thread(target=get_wifi_networks, name="get_wifi")
get_wifi.start()