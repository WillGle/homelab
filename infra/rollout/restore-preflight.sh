#!/usr/bin/env bash
# Read-only checks on the Ryzen receiver. Do not start the guest.
set -euo pipefail
test "$(hostname -s)" = pve-hp-ryzen
test "$(pct status 107)" = 'status: stopped'
config=$(pct config 107)
for field in 'hostname: openbranch-restore-check' 'unprivileged: 1' 'onboot: 0' 'memory: 4096' 'cores: 3' 'ostype: debian' 'features: nesting=1,keyctl=1'; do
    grep -Fxq "$field" <<<"$config" || { echo "Unexpected guest settings" >&2; exit 1; }
done
grep -Eq '^rootfs: local-lvm:vm-107-disk-[0-9]+,size=20G$' <<<"$config"
if grep -Eq '^(net[0-9]+|mp[0-9]+|dev[0-9]+|hookscript|lxc\.[^:]+|lock):' <<<"$config"; then
    echo 'Review guest connections, custom settings or locks before recovery.' >&2
    exit 1
fi
awk '/^MemAvailable:/ {ok = $2 > 5 * 1024 * 1024} END {exit !ok}' /proc/meminfo
cd /srv/openbranch-backups/production
point=$(readlink current)
[[ $point =~ ^openbranch-prod-[0-9]+T[0-9]+Z$ ]]
test -d "$point" && test ! -L "$point" || exit 1
for file in SHA256SUMS database.dump roles.sql originals.tar references.tsv guests.tar runtime.tar ingress.tar images.tsv manifest.txt; do
    test -f "$point/$file" && test ! -L "$point/$file" || exit 1
done
digest=$(sha256sum "$point/SHA256SUMS" | cut -d' ' -f1)
python3 /usr/local/libexec/kepler-backup/verify-openbranch.py "$point" \
    --check-age --check-ingress --images images-20261222
test "$(readlink current)" = "$point"
test "$(pct status 107)" = 'status: stopped'
test "$(pct config 107)" = "$config"
test "$digest" = "$(sha256sum "$point/SHA256SUMS" | cut -d' ' -f1)"
echo "Ryzen CT 107 remains stopped. Verified $point $digest"
