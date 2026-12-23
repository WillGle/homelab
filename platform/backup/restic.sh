#!/usr/bin/env bash
# Keep the password outside both the source and the repository.
set -euo pipefail
umask 077
mount=${BACKUP_MOUNT:?}
src=${VERIFIED_EXPORT:?}
key=${RESTIC_PASSWORD_FILE:?}
expected=${BACKUP_DEVICE:?}
test -f "$key" && test -O "$key" && test "$(stat -c %a "$key")" = 600 || exit 2
[[ $src == /* ]] || exit 2
if [[ ${1:-} == restore ]]; then
    src=$(realpath -m -- "$src")
else
    test -d "$src" || exit 2
    src=$(realpath -e -- "$src")
fi
key=$(realpath -e -- "$key")
[[ $src != / && $mount != "$src"/* && $src != "$mount"/* ]] || exit 2
test "$(realpath -e -- "$mount")" = "$mount"
test "$mount" != /
test "$(findmnt -n -o TARGET -T "$mount")" = "$mount" || { echo "Missing backup mount" >&2; exit 2; }
test "$(findmnt -n -o SOURCE -T "$mount")" = "$expected" || { echo "Wrong backup device" >&2; exit 2; }
if [[ -e $src ]]; then
    test "$(stat -c %d "$mount")" != "$(stat -c %d "$src")"
fi
test "$(stat -c %d "$mount")" != "$(stat -c %d "$key")"
[[ $key != "$src"/* && $key != "$mount"/* ]] || exit 2
exec 8<"$mount"
flock -n 8
id=${REPOSITORY_NAME:-kepler-restic}
[[ "$id" =~ ^kepler-restic(-[a-zA-Z0-9]+)?$ ]]
repo="$mount/$id"
test ! -L "$repo" && { test ! -e "$repo" || test -O "$repo"; } || exit 2
if [[ $1 == init ]]; then mkdir -m 700 "$repo"; fi
test -d "$repo" && test -O "$repo" && test "$(stat -c %a "$repo")" = 700 || exit 2
function run_restic() {
    restic --no-cache -r "$repo" --password-file "$key" "$@"
}
case "${1:-}" in
    init) run_restic init ;;
    backup)
        # Some restic versions print only the short ID in the backup summary.
        short=$(cd "$src" && run_restic backup . --host kepler --json |
            jq -er 'select(.message_type == "summary") | .snapshot_id')
        [[ $short =~ ^[a-f0-9]{8,64}$ ]] || exit 2
        snapshot=$(run_restic snapshots --json "$short" |
            jq -er 'select(length == 1 and .[0].hostname == "kepler") | .[0].id')
        [[ $snapshot =~ ^[a-f0-9]{64}$ && $snapshot == "$short"* ]] || exit 2
        run_restic check --read-data >&2
        printf '%s\n' "$snapshot" ;;
    restore)
        dest=$(realpath -e -- "${2:?}")
        snapshot=${3:?Provide the full verified snapshot ID}
        [[ $snapshot =~ ^[a-f0-9]{64}$ ]] || exit 2
        [[ $dest != / && $dest != "$src" && $dest != "$src"/* ]] || exit 2
        [[ $dest != "$mount" && $dest != "$mount"/* ]] || exit 2
        test -d "$dest" && test -O "$dest" && test "$(stat -c %a "$dest")" = 700 || exit 2
        contents=$(find "$dest" -mindepth 1 -maxdepth 1 -printf x -quit)
        test -z "$contents" || exit 2
        run_restic restore "$snapshot" --target "$dest" --verify ;;
    *) exit 2 ;;
esac
