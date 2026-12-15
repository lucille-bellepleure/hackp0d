#!/bin/bash
# Move the hackp0d SD card to a bigger card, keeping everything (music, logins, pairing).
#
#   sudo setup/clone-sd.sh backup  /dev/sdX  ~/hackpod-backup   # old card in the reader
#   sudo setup/clone-sd.sh restore /dev/sdX  ~/hackpod-backup   # new card in the reader
#
# Only used blocks of the root filesystem are copied, the disk ID is kept (so the
# PARTUUIDs in cmdline.txt/fstab still match) and root is grown to fill the new card.
set -euo pipefail

MODE=${1:-}; DEV=${2:-}; DIR=${3:-}
[ -n "$MODE" ] && [ -b "$DEV" ] && [ -n "$DIR" ] || { echo "usage: $0 backup|restore /dev/sdX DIR"; exit 1; }
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }

# Safety: only ever touch a whole USB/MMC disk, never the laptop's own drive.
TRAN=$(lsblk -dno TRAN "$DEV" | tr -d ' ')
TYPE=$(lsblk -dno TYPE "$DEV" | tr -d ' ')
SIZE=$(blockdev --getsize64 "$DEV")
GB=$((SIZE / 1000000000))
if [ "$TYPE" != disk ] || { [ "$TRAN" != usb ] && [[ "$DEV" != /dev/mmcblk* ]]; }; then
  echo "refusing: $DEV is not a removable card reader disk ($TYPE/$TRAN)"; exit 1
fi
[ "$SIZE" -gt 0 ] || { echo "no card in $DEV"; exit 1; }
# Old table -> new table: drop device names, and the size of the last partition.
fix_table() {
  grep -v -E '^(device|last-lba|first-lba):' "$1" \
    | sed -E 's#^/dev/[^ ]+ : *##' \
    | awk '/start=/{n=NR} {l[NR]=$0} END{for(i=1;i<=NR;i++){if(i==n) sub(/size= *[0-9]+, */,"",l[i]); print l[i]}}'
}
part() { if [[ "$DEV" =~ [0-9]$ ]]; then echo "${DEV}p$1"; else echo "${DEV}$1"; fi; }
P1=$(part 1); P2=$(part 2)
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS "$DEV"
for p in $(lsblk -lno NAME "$DEV" | tail -n +2); do umount "/dev/$p" 2>/dev/null || true; done

case $MODE in
backup)
  [ "$GB" -lt 100 ] || { echo "refusing: $DEV is ${GB}GB, expected the old (small) card"; exit 1; }
  [ "$(blkid -o value -s TYPE "$P2")" = ext4 ] || { echo "no ext4 root on $P2"; exit 1; }
  mkdir -p "$DIR"
  echo "==> partition table";  sfdisk -d "$DEV" > "$DIR/table.sfdisk"
  echo "==> boot partition";   dd if="$P1" of="$DIR/boot.img" bs=4M status=progress conv=fsync
  echo "==> checking root";    e2fsck -fp "$P2" || [ $? -le 1 ]
  echo "==> root (used blocks only)"
  rm -f "$DIR/root.img"; e2image -ra -p "$P2" "$DIR/root.img"
  sync
  chown -R "${SUDO_USER:-root}" "$DIR"
  du -sh --apparent-size "$DIR"/*; du -sh "$DIR"
  echo "backup done: swap in the new card and run: sudo $0 restore /dev/sdX $DIR"
  ;;
restore)
  [ "$GB" -ge 60 ] || { echo "refusing: $DEV is only ${GB}GB, expected the new (big) card"; exit 1; }
  [ -s "$DIR/table.sfdisk" ] && [ -s "$DIR/boot.img" ] && [ -s "$DIR/root.img" ] || { echo "backup missing in $DIR"; exit 1; }
  echo "==> ERASING $DEV (${GB}GB) in 5 seconds, Ctrl-C to stop"; sleep 5
  wipefs -a "$DEV" >/dev/null
  # Same disk ID and start sectors; partition 2 without a size grows to the end of the card.
  fix_table "$DIR/table.sfdisk" | sfdisk --no-reread "$DEV"
  partprobe "$DEV" 2>/dev/null || blockdev --rereadpt "$DEV"; sleep 2
  echo "==> boot partition";   dd if="$DIR/boot.img" of="$P1" bs=4M status=progress conv=fsync
  echo "==> root";             e2image -ra -p "$DIR/root.img" "$P2"
  echo "==> grow root to fill the card"
  e2fsck -fp "$P2" || [ $? -le 1 ]
  resize2fs "$P2"
  sync
  lsblk -o NAME,SIZE,FSTYPE,PARTUUID "$DEV"
  echo "restore done: put the card in the hackpod"
  ;;
*) echo "usage: $0 backup|restore /dev/sdX DIR"; exit 1 ;;
esac
