#!/usr/bin/env bash
set -euo pipefail
umask 077
test "$(hostname -s)" = pve-hp-ryzen
base=/srv/openbranch-backups/production
lib=/usr/local/libexec/kepler-backup
config=/etc/kepler-backup
metrics=/var/lib/prometheus/node-exporter
cd "$base"
exec 8>/run/lock/kepler-openbranch.lock
flock -n 8
publish() {
    local tmp
    tmp=$(mktemp "$metrics/.openbranch.XXXXXX")
    printf 'kepler_openbranch_backup_success %d\n' "$1" >"$tmp"
    chmod 0644 "$tmp"
    mv -T "$tmp" "$metrics/kepler-openbranch.prom"
}
trap 'test "$?" = 0 || publish 0' EXIT
export OPENBRANCH_CAPTURE_IDENTITY="$config/capture"
export OPENBRANCH_CAPTURE_MAX_MIB=4096
export OPENBRANCH_KNOWN_HOSTS="$config/known_hosts"
read -r source <"$config/source"
output=$(bash "$lib/backup-openbranch.sh" "$source" 22 "$base" "$base" "/dev/mapper/pve-root[$base]")
point=${output##*Recovery point: }
[[ $point =~ ^/srv/openbranch-backups/production/openbranch-prod-[0-9]+T[0-9]+Z$ ]] || exit 1
python3 "$lib/verify-openbranch.py" "$point" --check-age --check-ingress --images "$base/images-20261222"
timestamp=$(awk '/^database-dump-start-utc: /{print $2}' "$point/manifest.txt")
test -n "$timestamp"
mkdir -p /var/lib/plank
ln -s "${point##*/}" ".current.$$"
mv -Tf ".current.$$" current
touch -d "$timestamp" /var/lib/plank/latest-backup-point
publish 1
echo "Published ${point##*/}"
