#!/bin/sh
# Show the boot log on the LCD (fbcon on /dev/fb1) with text in the theme colour.
# Usage: sudo set_console_color.sh '#RRGGBB' '#RRGGBB'   (text colour, background colour)
# Rewrites the console-related options in /boot/firmware/cmdline.txt; takes effect next boot.
set -e
TEXT=${1:-#1DB954}
BG=${2:-#000000}
CMDLINE=/boot/firmware/cmdline.txt
[ -f "$CMDLINE" ] || CMDLINE=/boot/cmdline.txt

hex() { printf '0x%s' "$(echo "$1" | sed 's/#//' | cut -c"$2"-"$(($2 + 1))")"; }

# Standard Linux console palette, with entry 0 = background and 7/15 = text.
palette() { # $1 = channel offset in #RRGGBB (1=R, 3=G, 5=B)
  t=$(hex "$TEXT" "$1"); b=$(hex "$BG" "$1")
  case $1 in
    1) set -- "$b" 0xaa 0x00 0xaa 0x00 0xaa 0x00 "$t" 0x55 0xff 0x55 0xff 0x55 0xff 0x55 "$t" ;;
    3) set -- "$b" 0x00 0xaa 0x55 0x00 0x00 0xaa "$t" 0x55 0x55 0xff 0xff 0x55 0x55 0xff "$t" ;;
    5) set -- "$b" 0x00 0x00 0x00 0xaa 0xaa 0xaa "$t" 0x55 0x55 0x55 0x55 0xff 0xff 0xff "$t" ;;
  esac
  echo "$*" | tr ' ' ','
}

OPTS="fbcon=map:1 fbcon=font:VGA8x8 vt.global_cursor_default=0 consoleblank=0"
OPTS="$OPTS vt.default_red=$(palette 1) vt.default_grn=$(palette 3) vt.default_blu=$(palette 5)"

# Drop any previous console options, then append the new ones (cmdline.txt is one line).
CUR=$(tr -s ' \n' ' ' < "$CMDLINE" | sed -E 's/ ?(fbcon=[^ ]*|vt\.global_cursor_default=[^ ]*|consoleblank=[^ ]*|vt\.default_(red|grn|blu)=[^ ]*)//g; s/ +$//')
echo "$CUR $OPTS" > "$CMDLINE"
echo "console colour set to $TEXT on $BG (next boot)"
