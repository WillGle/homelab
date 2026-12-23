#!/bin/bash
set -euo pipefail
umask 077
dir=/var/backups/kepler-draw
mkdir -p "$dir"
pct exec 111 -- mountpoint -q /srv/draw
tmp=$(mktemp "$dir/.snapshot.XXXXXX")
trap 'rm -f "$tmp"' EXIT
pct exec 111 -- tar --exclude=.upload --exclude=lost+found -C /srv/draw -czf - . > "$tmp"
tar -tzf "$tmp" >/dev/null
mv "$tmp" "$dir/$(date -u +%F).tar.gz"
find "$dir" -name '*.tar.gz' -type f -mtime +6 -delete
