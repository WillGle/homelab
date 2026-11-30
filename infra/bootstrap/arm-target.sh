# Appended after the approved target and answer digest by provision.py.
set -eu
umask 077

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

[ "$#" -eq 1 ] || fail 'Supply the protected, generated answer file.'
[ "$(id -u)" -eq 0 ] || fail 'Run at the installer console.'
[ -r /run/proxmox-installer/run-env-udev.json ] || fail 'Native installer device evidence is missing.'
[ "$(tr '[:upper:]' '[:lower:]' </sys/class/dmi/id/product_uuid)" = "$uuid" ] ||
    fail 'Hardware UUID mismatch.'
[ "$(uname -m)" = x86_64 ] || fail 'Unsupported architecture.'
grep -Fq "$label" /cdrom/auto-installer-mode.toml || fail 'The booted ISO does not match this bundle.'
label_upper=$(printf '%s' "$label" | tr '[:lower:]' '[:upper:]')
[ ! -e "/dev/disk/by-label/$label" ] && [ ! -e "/dev/disk/by-label/$label_upper" ] ||
    fail 'Remove the unexpected answer partition.'
mkdir -p /mnt/answer
if mountpoint -q /mnt/answer; then
    fail 'An answer mount already exists. Start over from a fresh installer boot.'
fi

# The native installer takes the first match. Count matches in its exact
# snapshot before it can consume the answer, including disks it could choose.
devices=$(perl -MJSON::PP -0777 "$(dirname -- "$0")/match-devices.pl" "$disk_key" "$disk_id" "enx$(printf %s "$mac" | tr -d ':')" /run/proxmox-installer/run-env-udev.json)
disk=${devices% *}
nic=${devices#* }
[ -b "$disk" ] || fail 'Boot disk is unavailable.'
[ "$(lsblk -dn -o TYPE,RM,RO,TRAN "$disk" | awk '{$1=$1; print}')" = "disk 0 0 $disk_bus" ] ||
    fail 'Boot disk is removable, read-only, or on the wrong transport.'
# Refresh and independently confirm the disk identity before using the snapshot.
properties=$(udevadm info --query=property --name="$disk")
printf '%s\n' "$properties" | grep -Fxq "$disk_key=$disk_id" || fail 'Boot disk identity changed.'
if printf '%s\n' "$properties" | grep -Eq '^ID_BUS=usb$|^ID_PATH=.*usb|^ID_FS_|^ID_PART_TABLE_'; then
    fail 'Boot disk contains metadata or is attached by USB.'
fi
[ "$(lsblk -ln -o TYPE "$disk")" = disk ] || fail 'Boot disk has partitions or active children.'
holders=$(ls -A "/sys/class/block/${disk##*/}/holders")
[ -z "$holders" ] || fail 'Boot disk is in use.'
mounts=$(lsblk -n -o MOUNTPOINTS "$disk")
[ -z "$mounts" ] || fail 'Boot disk is mounted.'
# Fail if another writable non-USB disk is still present. Guest and backup
# disks must be disconnected even when their identifiers differ.
listed=$(lsblk -dnpo NAME,TYPE,RO,TRAN)
printf '%s\n' "$listed" | awk -v boot="$disk" '
    $2 == "disk" && $1 != boot && $3 != "1" && $4 != "usb" { bad=1 }
    END { exit bad }
' || fail 'Disconnect the other writable disk before continuing.'
signatures=$(wipefs --noheadings --output TYPE "$disk")
[ -z "$signatures" ] || fail 'Boot disk contains a recognized signature.'

[ "$(cat "/sys/class/net/$nic/address")" = "$mac" ] || fail 'NIC identity changed.'
# The installer debug shell starts before native network setup.
ip link set dev "$nic" up
for attempt in 1 2 3 4 5; do
    [ "$(cat "/sys/class/net/$nic/carrier")" = 1 ] && break
    sleep 1
done
[ "$(cat "/sys/class/net/$nic/carrier")" = 1 ] || fail 'Management NIC has no carrier.'

# Only RAM holds the answer released to the installer. Publish after checking
# the copied bytes so a substituted answer cannot change the validated filter.
mount -t tmpfs -o mode=0700,nosuid,nodev,noexec,size=1M tmpfs /mnt/answer
trap 'umount /mnt/answer' EXIT
install -m 0600 -- "$1" /mnt/answer/pending
printf '%s  %s\n' "$digest" /mnt/answer/pending | sha256sum --check --status ||
    fail 'Answer file checksum mismatch.'
mv /mnt/answer/pending /mnt/answer/answer.toml
trap - EXIT
printf '%s\n' 'Target checks passed. Continue only within the approved installation window.'
