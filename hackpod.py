import tkinter as tk 
from sys import platform
import os
from config import *
from tools import *
import sys_manager
import socket
from select import select
import time
from apps.settings.hp_settings import SettingsPage
from apps.settings.subpages.settings_wifi import WifiPage, WifiFrame
from apps.shared.hp_menupage import Rendering, MenuPage
from apps.homepage.hp_homepage import StartFrame
from apps.music.hp_music import MusicPage, NowPlayingFrame
from apps.shared.hp_slider import SliderFrame
from apps.system.hp_system import AboutPage, AboutFrame, RebootPage, ShutdownPage, power_action

class tkinterApp(tk.Tk): 
      
    # __init__ function for class tkinterApp  
    def __init__(self, *args, **kwargs):  
        # __init__ function for class Tk 
        tk.Tk.__init__(self, *args, **kwargs)

        self.geometry(DIMENSIONS)
        self.configure(bg=SPOT_BLACK)

        if platform.startswith('linux'):
            self.attributes('-fullscreen', True)
        self.geometry("320x240")
        self.bind('<Escape>', lambda e: self.quit())

        # creating a container 
        container = tk.Frame(self, bg=SPOT_BLACK)
        container.pack(fill = "both", expand = True)  
        container.grid_rowconfigure(0, weight = 1) 
        container.grid_columnconfigure(0, weight = 2) 
        

        # initializing frames to an empty array 
        self.frames = {}   
   
        # iterating through a tuple consisting 
        # of the different page layouts 
        for F in (StartFrame, WifiFrame, AboutFrame, NowPlayingFrame, SliderFrame): 
   
            frame = F(container, self) 
   
            # initializing frame of that object from 
            # startpage, page1, page2 respectively with  
            # for loop 
            self.frames[F] = frame  
   
            frame.grid(row = 0, column = 0, sticky ="nsew") 
   
        # self.show_frame(StartFrame) 

    def show_frame(self, cont): 
        frame = self.frames[cont] 
        frame.tkraise() 

# Scrollwheel stuff
wheel_position = -1
last_button = -1
last_interaction = time.time()

# Hold PLAY this long to shut down (like a real iPod)
PLAY_BUTTON = 10
HOLD_TO_SHUTDOWN_SECONDS = 3
play_down_since = None
shutting_down = False

 
WAKE_GRACE_SECONDS = 0.5   # input right after waking only wakes, it doesn't scroll/select
woke_at = 0

def processInput(app, input, page):
    global wheel_position, last_button, last_interaction, woke_at
    position = input[2]
    button = input[0]
    button_state = input[1]
    now = time.time()
    if not sys_manager.screen_on:
        sys_manager.screen_wake()
        woke_at = now
    if now - woke_at < WAKE_GRACE_SECONDS:
        last_interaction = now
        wheel_position = -1
        if button_state == 0:
            last_button = -1
        return
    global play_down_since
    if button == PLAY_BUTTON:
        play_down_since = time.time() if button_state else None
    if button == 29 and button_state == 0:
        wheel_position = -1
    elif wheel_position == -1:
        wheel_position = position
    elif position % 2 != 0:
        pass
    elif wheel_position <=1 and position > 44:
        onDownPressed()
        wheel_position = position
    elif wheel_position >=44 and position < 1:
        onUpPressed()
        wheel_position = position
    elif abs(wheel_position - position) > 6:
        wheel_position = -1
    elif wheel_position > position:
        onDownPressed()
        wheel_position = position
    elif wheel_position < position:
        onUpPressed()
        wheel_position = position
    
    if button_state == 0:
        last_button = -1
    elif button == last_button:
        pass
    elif button == 7:
        onSelectPressed()
        last_button = button
    elif button == 11:
        onBackPressed()
        last_button = button
    elif button == 10:
        onPlayPressed()
        last_button = button
    elif button == 8:
        onNextPressed()
        last_button = button
    elif button == 9:
        onPrevPressed()
        last_button = button
    
    last_interaction = now

def onKeyPress(event):
    c = event.keycode
    if (c == UP_KEY_CODE):
        onUpPressed()
    elif (c == DOWN_KEY_CODE):
        onDownPressed()
    elif (c == RIGHT_KEY_CODE):
        onSelectPressed()
    elif (c == LEFT_KEY_CODE):
        onBackPressed()
    elif (c == NEXT_KEY_CODE):
        onNextPressed()
    elif (c == PREV_KEY_CODE):
        onPrevPressed()
    elif (c == PLAY_KEY_CODE):
        onPlayPressed()
    else:
        print("unrecognized key: ", c)

def onPlayPressed():
    global page, app
    page.nav_play()
    render(app, page.render())
    
def onSelectPressed():
    global page, app
    if (not page.has_sub_page):
        return
    page.render().unsubscribe()
    page = page.nav_select()
    render(app, page.render())

def onBackPressed():
    global page, app
    previous_page = page.nav_back()
    if (previous_page):
        page.render().unsubscribe()
        page = previous_page
        render(app, page.render())
    
def onNextPressed():
    global page, app
    page.nav_next()
    render(app, page.render())

def onPrevPressed():
    global page, app
    page.nav_prev()
    render(app, page.render())

def onUpPressed():
    global page, app
    page.nav_up()
    render(app, page.render())

def onDownPressed():
    global page, app
    page.nav_down()
    render(app, page.render())

class RootPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__("hackP0dR00t", previous_page, has_sub_page=True)
        self.pages = [
            MusicPage(self),
            SettingsPage(self),
            AboutPage(self),
            RebootPage(self),
            ShutdownPage(self),
        ]
        self.index = 0
        self.page_start = 0
    
    def get_pages(self):
        return self.pages
    
    def total_size(self):
        return len(self.get_pages())

    def page_at(self, index):
        return self.get_pages()[index]

def render_menu(app, menu_render):
    app.show_frame(StartFrame)
    page = app.frames[StartFrame]
    if(menu_render.total_count > MENU_PAGE_SIZE):
        page.show_scroll(menu_render.page_start, menu_render.total_count)
    else:
        page.hide_scroll()
    for (i, line) in enumerate(menu_render.lines):
        page.set_list_item(i, text=line.title, line_type = line.line_type, show_arrow = line.show_arrow) 
    page.set_header(menu_render.header, menu_render.now_playing, menu_render.has_internet)

def update_wifi():
    frame = app.frames[WifiFrame]
    frame.update_wifi()

def render_wifi(app, wifi_render):
    app.show_frame(WifiFrame)
    wifi_render.subscribe(app, update_wifi)

def update_about():
    app.frames[AboutFrame].update_info()

def render_about(app, about_render):
    app.show_frame(AboutFrame)
    about_render.subscribe(app, update_about)

def update_now_playing():
    app.frames[NowPlayingFrame].update_now_playing()

def render_now_playing(app, np_render):
    app.show_frame(NowPlayingFrame)
    np_render.subscribe(app, update_now_playing)

def render(app, render):
    if (render.type == MENU_RENDER_TYPE):
        render_menu(app, render)
    elif (render.type == WIFI_RENDER):
        render_wifi(app, render)
    elif (render.type == ABOUT_RENDER):
        render_about(app, render)
    elif (render.type == NOW_PLAYING_RENDER):
        render_now_playing(app, render)
    elif (render.type == SLIDER_RENDER):
        app.show_frame(SliderFrame)
        app.frames[SliderFrame].update_slider(render)

# Driver Code 
app = tkinterApp() 
app.overrideredirect(False)

app.configure(bg=SPOT_BLACK)

sock = socket.socket(socket.AF_INET, # Internet
                     socket.SOCK_DGRAM) # UDP
sock.bind((UDP_IP, UDP_PORT))
sock.setblocking(0)
socket_list = [sock]
loop_count = 0

page = RootPage(None)
# After a reboot mpd restores the last song (paused): open Now Playing on it.
from apps.music import hp_music
if hp_music.now_playing()[1]:
    page = hp_music.NowPlayingPage(page.pages[0])   # MENU -> Music -> main menu

def check_hold_to_shutdown():
    global page, shutting_down
    if shutting_down or play_down_since is None:
        return
    if time.time() - play_down_since >= HOLD_TO_SHUTDOWN_SECONDS:
        shutting_down = True
        page.render().unsubscribe()
        page = power_action("poweroff")
        render(app, page.render())

def app_main_loop():
    global app, page, loop_count, last_interaction, screen_on

    try:
        read_sockets = select(socket_list, [], [], 0)[0]
        got_input = False
        for socket in read_sockets:
            data = socket.recv(128)
            processInput(app, data, page)
            got_input = True
        loop_count += 1
        check_hold_to_shutdown()
        if sys_manager.screen_on and sys_manager.screen_timeout and \
                time.time() - last_interaction > sys_manager.screen_timeout:
            sys_manager.screen_sleep()
        # Redraw right after input, otherwise only ~4x/s (live pages refresh themselves).
        # Nothing to draw while the backlight is off.
        if loop_count >= 300 and sys_manager.screen_on and (got_input or loop_count % 125 == 0):
            render(app, page.render())
    except Exception:
        # Log (at most once per distinct error) instead of hiding problems.
        import traceback
        msg = traceback.format_exc()
        if msg != getattr(app_main_loop, "last_error", None):
            app_main_loop.last_error = msg
            print(time.strftime("%H:%M:%S"), "[main loop]", msg, flush=True)
    finally:
        app.after(2, app_main_loop)

app.bind('<KeyPress>', onKeyPress)
sys_manager.screen_wake()   # backlight on at the saved brightness
app.after(5, app_main_loop)

app.mainloop()
