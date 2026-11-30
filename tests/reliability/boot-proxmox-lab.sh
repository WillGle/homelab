#!/usr/bin/env bash
# Boot a prepared bundle using only new, disposable file-backed disks.
set -euo pipefail
umask 077

if [[ $# != 2 ]]; then
    echo 'Usage: boot-proxmox-lab.sh PRIVATE_BUNDLE normal|missing-disk|ambiguous-disk|wrong-dmi|wrong-nic' >&2
    exit 2
fi
bundle=$(realpath -e -- "$1")
if [[ $bundle == *,* || ${TMPDIR:-/tmp} == *,* ]]; then
    echo 'Bundle and temporary disk paths must not contain commas.' >&2
    exit 2
fi
case "$2" in
    normal|missing-disk|ambiguous-disk|wrong-dmi|wrong-nic) ;;
    *) echo 'Unknown lab scenario.' >&2; exit 2 ;;
esac
if [[ ! -d $bundle || $(stat -c '%a' "$bundle") != 700 || ! -f $bundle/installer.iso
      || -L $bundle/installer.iso ]]; then
    echo 'Supply a protected bundle with a regular installer ISO.' >&2
    exit 2
fi
(
    cd "$bundle"
    sha256sum --strict --check SHA256SUMS
)
lab=$(mktemp -d "${TMPDIR:-/tmp}/plank-pve-lab.XXXXXX")
trap 'rm -rf -- "$lab"' EXIT
mkdir "$lab/input"
cp -- "$bundle"/{answer.toml,arm-target,match-devices.pl} "$lab/input/"
uuid=4d36e96e-e325-11ce-bfc1-08002be10318
mac=02:00:00:00:00:01
if [[ $2 == wrong-dmi ]]; then uuid=4d36e96e-e325-11ce-bfc1-08002be10319; fi
if [[ $2 == wrong-nic ]]; then mac=02:00:00:00:00:02; fi
disk_args=()
if [[ $2 != missing-disk ]]; then
    truncate -s 32G "$lab/boot.raw"
    disk_args+=(-drive "file=$lab/boot.raw,format=raw,if=none,id=boot"
                -device ide-hd,drive=boot,bus=ide.1,serial=PLANKLAB0001,bootindex=2)
fi
if [[ $2 == ambiguous-disk ]]; then
    truncate -s 32G "$lab/duplicate.raw"
    disk_args+=(-drive "file=$lab/duplicate.raw,format=raw,if=none,id=duplicate"
                -device ide-hd,drive=duplicate,bus=ide.2,serial=PLANKLAB0001)
fi
qemu-system-x86_64 -machine q35,accel=kvm:tcg -m 4096 -smp 2 -uuid "$uuid" \
    -device e1000,netdev=lab,mac="$mac" -netdev user,id=lab,restrict=on \
    -drive "file=$bundle/installer.iso,media=cdrom,readonly=on,format=raw" \
    -drive "file=fat:ro:$lab/input,format=raw,if=none,id=input,readonly=on" \
    -device qemu-xhci -device usb-storage,drive=input,id=answer-media \
    -boot order=c,once=d,menu=on "${disk_args[@]}"
