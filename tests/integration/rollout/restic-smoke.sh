#!/usr/bin/env bash
# Use a unique disposable repository on shared memory and dummy input only.
set -euo pipefail
umask 077
tmp=$(mktemp -d)
export REPOSITORY_NAME=kepler-restic-${tmp##*.}
repo=/dev/shm/$REPOSITORY_NAME
test ! -e "$repo"
function clean_test() {
    rm -rf -- "$tmp" "$repo"
}
trap clean_test EXIT
mkdir "$tmp"/{source,target,recovery}
echo example >"$tmp/source/check.txt"
head -c 32 /dev/urandom | base64 >"$tmp/password"
export BACKUP_MOUNT=$tmp/target VERIFIED_EXPORT=$tmp/source RESTIC_PASSWORD_FILE=$tmp/password BACKUP_DEVICE=tmpfs
if bash platform/backup/restic.sh backup; then exit 1; fi
export BACKUP_MOUNT=/dev/shm
export BACKUP_DEVICE
BACKUP_DEVICE=$(findmnt -n -o SOURCE -T /dev/shm)
function backup_tool() { bash platform/backup/restic.sh "$@"; }
function expect_denial() {
    if backup_tool "$@"; then echo "Unexpected success" >&2; exit 1; fi
}
BACKUP_DEVICE=wrong expect_denial init
backup_tool init
chmod 644 "$tmp/password"
expect_denial backup
chmod 600 "$tmp/password"
cp "$tmp/password" "$tmp/source/key"
RESTIC_PASSWORD_FILE="$tmp/source/key" expect_denial backup
rm "$tmp/source/key"
mkdir "$tmp/source/nested"
head -c 4096 /dev/urandom >"$tmp/source/nested/blob"
cp -a "$tmp/source" "$tmp/original"
first=$(backup_tool backup)
echo updated >"$tmp/source/check.txt"
second=$(backup_tool backup)
[[ $first != "$second" ]]
expect_denial restore "$tmp/recovery" latest
mkdir "$tmp/source/unsafe" "$repo/unsafe"
expect_denial restore "$tmp/source/unsafe" "$first"
expect_denial restore "$repo/unsafe" "$first"
rmdir "$tmp/source/unsafe" "$repo/unsafe"
mv "$tmp/source" "$tmp/offline"
expect_denial backup
backup_tool restore "$tmp/recovery" "$first"
expect_denial restore "$tmp/recovery" "$second"
diff -r "$tmp/original" "$tmp/recovery"
mkdir "$tmp/new"
backup_tool restore "$tmp/new" "$second"
diff -r "$tmp/offline" "$tmp/new"
