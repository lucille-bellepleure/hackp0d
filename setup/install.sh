#!/usr/bin/env bash
# hackp0d setup for a fresh Raspberry Pi OS Lite (64-bit) on a Pi Zero 2 W.
#
# Usage (on the Pi, from inside the repo):
#   cd ~/hackp0d && ./setup/install.sh
#
# Safe to re-run.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
APP_USER="${SUDO_USER:-$USER}"
APP_HOME="$(getent passwd "$APP_USER" | cut -d: -f6)"
VENV="$REPO_DIR/.venv"

if [[ $EUID -eq 0 && -z "${SUDO_USER:-}" ]]; then
  echo "Run this as your normal user (it calls sudo itself), not as root." >&2
  exit 1
fi

echo "==> hackp0d repo: $REPO_DIR (user: $APP_USER)"

# ---------------------------------------------------------------- packages
echo "==> Installing system packages"
sudo apt-get update
sudo apt-get install -y \
  git build-essential \
  python3 python3-venv python3-pip python3-tk python3-dev \
  libjpeg-dev zlib1g-dev libopenblas-dev \
  xserver-xorg xinit x11-xserver-utils unclutter \
  wireless-tools \
  mpd mpc rclone \
  redis-server \
  bluez rfkill pipewire pipewire-pulse wireplumber libspa-0.2-bluetooth

# ---------------------------------------------------------------- pigpio
# click.c links against the pigpio C library directly.
if ! compgen -G "/usr/local/lib/libpigpio.so*" >/dev/null && ! compgen -G "/usr/lib/*/libpigpio.so*" >/dev/null; then
  echo "==> Installing pigpio"
  if ! sudo apt-get install -y pigpio libpigpio-dev; then
    echo "    apt package not available, building pigpio from source"
    tmp="$(mktemp -d)"
    git clone --depth 1 https://github.com/joan2937/pigpio.git "$tmp/pigpio"
    make -C "$tmp/pigpio"
    # 'make install' also tries to install pigpio's Python bindings, which
    # fails on newer Debian; we only need the C library, so tolerate that.
    sudo make -C "$tmp/pigpio" install || true
    rm -rf "$tmp"
  fi
  sudo /sbin/ldconfig
  ls /usr/local/lib/libpigpio.so* >/dev/null 2>&1 || ls /usr/lib/*/libpigpio.so* >/dev/null 2>&1 \
    || { echo "pigpio library not installed" >&2; exit 1; }
fi
# click talks to the hardware itself, so the pigpiod daemon must not hold it.
sudo systemctl disable --now pigpiod 2>/dev/null || true

# ---------------------------------------------------------------- clickwheel
echo "==> Building clickwheel driver"
gcc -Wall -pthread -o "$REPO_DIR/clickwheel_c/click" "$REPO_DIR/clickwheel_c/click.c" -lpigpio -lrt

sed -e "s|@REPO_DIR@|$REPO_DIR|g" "$REPO_DIR/setup/hackpod-click.service" \
  | sudo tee /etc/systemd/system/hackpod-click.service >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable hackpod-click.service

# ---------------------------------------------------------------- python
echo "==> Creating Python venv"
# --system-site-packages so the venv can see python3-tk from apt
python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/pip" install --upgrade pip
"$VENV/bin/pip" install -r "$REPO_DIR/requirements.txt"

# ---------------------------------------------------------------- boot log on the LCD
echo "==> Showing boot log on the LCD in the theme colour"
sudo systemctl disable --now hackpod-splash.service 2>/dev/null || true
sudo rm -f /etc/systemd/system/hackpod-splash.service
read -r ACCENT BACKGROUND <<EOF2
$(cd "$REPO_DIR" && "$VENV/bin/python" -c 'import theme; print(theme.ACCENT, theme.BACKGROUND)')
EOF2
sudo "$REPO_DIR/setup/set_console_color.sh" "$ACCENT" "$BACKGROUND"

# ---------------------------------------------------------------- music (mpd + put.io sync)
echo "==> Setting up music player (mpd) and put.io sync"
# mpd runs as a user service so it can play through PipeWire / Bluetooth
sudo systemctl disable --now mpd.service mpd.socket 2>/dev/null || true
mkdir -p "$APP_HOME/Music" "$APP_HOME/.config/mpd/playlists" "$APP_HOME/.cache/mpd" \
         "$APP_HOME/.config/systemd/user"
cp "$REPO_DIR/setup/music/mpd.conf" "$APP_HOME/.config/mpd/mpd.conf"
sed -e "s|@REPO_DIR@|$REPO_DIR|g" "$REPO_DIR/setup/music/hackpod-musicsync.service" \
  > "$APP_HOME/.config/systemd/user/hackpod-musicsync.service"
cp "$REPO_DIR/setup/music/hackpod-musicsync.timer" "$APP_HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable --now mpd.service
systemctl --user enable --now hackpod-musicsync.timer
if [ ! -f "$APP_HOME/.config/rclone/rclone.conf" ]; then
  echo "    NOTE: no put.io login yet - run 'rclone config' (type: putio) to enable music sync"
fi

# ---------------------------------------------------------------- UI autostart
# Console autologin on tty1 -> startx -> hackpod.py
echo "==> Configuring UI autostart"
sudo raspi-config nonint do_boot_behaviour B2   # console autologin

cat > "$APP_HOME/.xinitrc" <<EOF
#!/bin/sh
# Never blank on our own; hackpod.py handles sleep/wake via xset dpms.
xset s off
xset s noblank
xset dpms 0 0 0
unclutter -idle 0 -root &
cd "$REPO_DIR"
mkdir -p "\$HOME/.cache/hackpod"
exec "$VENV/bin/python" -u hackpod.py >>"\$HOME/.cache/hackpod/app.log" 2>&1
EOF
chmod +x "$APP_HOME/.xinitrc"

PROFILE_LINE='[ -z "$DISPLAY" ] && [ "$(tty)" = /dev/tty1 ] && exec startx -- -nocursor'
touch "$APP_HOME/.bash_profile"
grep -qxF "$PROFILE_LINE" "$APP_HOME/.bash_profile" || echo "$PROFILE_LINE" >> "$APP_HOME/.bash_profile"

# ---------------------------------------------------------------- bluetooth audio
echo "==> Enabling Bluetooth audio (PipeWire)"
sudo systemctl enable --now bluetooth
sudo rfkill unblock bluetooth || true   # the radio ships soft-blocked
bluetoothctl power on || true
sudo loginctl enable-linger "$APP_USER"
mkdir -p "$APP_HOME/.config/wireplumber/wireplumber.conf.d"
cp "$REPO_DIR/setup/audio/51-hackpod-bluetooth.conf" "$APP_HOME/.config/wireplumber/wireplumber.conf.d/"

# ---------------------------------------------------------------- display
# Waveshare 2inch LCD Module (ST7789V, 240x320, SPI0 CE0)
#   hackp0d wiring (verified): CS=GPIO8 (pin 24), DC=GPIO24 (pin 18), RST=GPIO25 (pin 22), BL=GPIO18 (pin 12)
# fbtft exposes it as /dev/fb1 (sometimes fb0); udev points X at it below.
echo "==> Configuring Waveshare 2inch LCD"
BOOT_CFG=/boot/firmware/config.txt
[[ -f $BOOT_CFG ]] || BOOT_CFG=/boot/config.txt
if ! grep -q "hackp0d display" "$BOOT_CFG"; then
  sudo tee -a "$BOOT_CFG" >/dev/null <<'EOF'

# hackp0d display: Waveshare 2inch LCD (ST7789V)
dtparam=spi=on
dtoverlay=fbtft,spi0-0,st7789v,width=240,height=320,dc_pin=24,reset_pin=25,led_pin=18,rotate=90,speed=40000000
EOF
fi
# Soft power (docs/power-switch.md): GPIO17 stays high while Linux runs and holds the
# LiPo Rider's EN (through a Schottky diode); gpio-poweroff drops it at the very end of
# shutdown so the 5V output switches off only after a clean power-off.
if ! grep -q "gpio-poweroff" "$BOOT_CFG"; then
  echo "dtoverlay=gpio-poweroff,gpiopin=17,active_low=1" | sudo tee -a "$BOOT_CFG" >/dev/null
fi
# The LCD is usually /dev/fb1, but becomes fb0 when it wins the boot race against the
# HDMI driver. X refuses a symlink, so udev rewrites the X config with the real node.
sudo mkdir -p /etc/X11/xorg.conf.d
sudo install -m 755 "$REPO_DIR/setup/hackpod-lcd-xconf" /usr/local/bin/hackpod-lcd-xconf
echo 'SUBSYSTEM=="graphics", KERNEL=="fb[0-9]*", ATTR{name}=="fb_st7789v", SYMLINK+="fb_lcd", RUN+="/usr/local/bin/hackpod-lcd-xconf %k"' \
  | sudo tee /etc/udev/rules.d/99-hackpod-lcd.rules >/dev/null
sudo /usr/local/bin/hackpod-lcd-xconf fb1   # default until the next boot
# Screen sleep: let the app switch the backlight (bl_power) without sudo.
# (Brightness itself is PWM on GPIO18, done by the clickwheel driver on UDP 9091.)
echo 'SUBSYSTEM=="backlight", KERNEL=="fb_st7789v", RUN+="/bin/chgrp video /sys%p/bl_power", RUN+="/bin/chmod g+w /sys%p/bl_power"' \
  | sudo tee /etc/udev/rules.d/98-hackpod-backlight.rules >/dev/null

echo
echo "==> Done. Remaining manual steps:"
echo "  - Create $REPO_DIR/gpt/.env with your Spotify credentials if you use gpt/."
echo "  - Pair headphones/speakers: Settings -> Bluetooth -> Find new devices"
echo "  - Reboot:  sudo reboot"
