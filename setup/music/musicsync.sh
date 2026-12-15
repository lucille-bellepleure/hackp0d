#!/bin/sh
# Mirror the put.io music folder into ~/Music, then tell mpd to rescan.
# The remote is set in ~/.config/hackpod/music-remote (default: putio:HackpodMusic).
set -e
REMOTE=$(cat "$HOME/.config/hackpod/music-remote" 2>/dev/null || echo "putio:HackpodMusic")
mkdir -p "$HOME/Music" "$HOME/.cache/hackpod"
rclone sync "$REMOTE" "$HOME/Music" \
    --transfers 2 --checkers 4 \
    --exclude "*.{nfo,txt,log,cue,m3u,url,sfv}" \
    --log-file "$HOME/.cache/hackpod/musicsync.log" --log-level INFO
mpc -q update || true
