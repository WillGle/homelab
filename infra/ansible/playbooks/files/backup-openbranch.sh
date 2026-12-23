#!/usr/bin/env bash
set -euo pipefail
umask 077

host=$1
port=$2
destination=$3
expected_mount=$4
expected_source=$5
scripts=$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")
budget_mib=${OPENBRANCH_CAPTURE_MAX_MIB:-1024}
stream_seconds=${OPENBRANCH_CAPTURE_STREAM_SECONDS:-900}
capture_identity=${OPENBRANCH_CAPTURE_IDENTITY:-}

if [[ ! $host =~ ^[a-zA-Z0-9.:_-]+$ || $host == -* || ! $port =~ ^[0-9]+$ ]]; then
    echo 'Invalid backup source SSH endpoint.' >&2
    exit 2
fi
if [[ ! $budget_mib =~ ^[1-9][0-9]{0,4}$ || ! $stream_seconds =~ ^[1-9][0-9]{0,4}$ ]] ||
   (( budget_mib > 10240 || stream_seconds > 7200 )); then
    echo 'Use a capture budget of 1–10240 MiB and a timeout of 1–7200 seconds per stream.' >&2
    exit 2
fi
ssh_options=(-F /dev/null -o BatchMode=yes -o ConnectTimeout=8 -o StrictHostKeyChecking=yes
             -o HostKeyAlias=pve-mini -o ServerAliveInterval=15 -o ServerAliveCountMax=3 -p "$port")
if [[ -n ${OPENBRANCH_KNOWN_HOSTS:-} ]]; then
    [[ $OPENBRANCH_KNOWN_HOSTS == /* && -f $OPENBRANCH_KNOWN_HOSTS ]] || exit 2
    ssh_options+=(-o "UserKnownHostsFile=$OPENBRANCH_KNOWN_HOSTS" -o GlobalKnownHostsFile=/dev/null)
fi
if [[ -n $capture_identity ]]; then
    if [[ $capture_identity != /* || ! -f $capture_identity || ! -O $capture_identity ||
          $(stat -c %a "$capture_identity") != 600 ]]; then
        echo 'The capture identity must be an absolute owner-only (0600) private-key path.' >&2
        exit 2
    fi
    ssh_options+=(-o IdentitiesOnly=yes -i "$capture_identity")
fi
cd -- "$destination"
if [[ $(stat -c %a .) != 700 || ! -O . ]]; then
    echo 'Backup destination must be an existing, owner-only (0700) directory.' >&2
    exit 2
fi
actual_mount=$(findmnt -T . -n -o TARGET)
actual_source=$(findmnt -T . -n -o SOURCE)
if [[ $actual_mount != "$expected_mount" || $actual_source != "$expected_source" ]]; then
    echo 'Backup destination mount or device does not match the expected filesystem.' >&2
    exit 2
fi

exec 9<.
flock -n 9
available_kib=$(df -Pk . | awk 'END {print $4}')
budget_kib=$(( budget_mib * 1024 ))
if (( available_kib < 11 * 1024 * 1024 + budget_kib )); then
    echo 'Backup requires an 11 GiB free reserve plus the capture budget.' >&2
    exit 2
fi
shopt -s nullglob
points=(openbranch-prod-*)
if (( ${#points[@]} >= 30 )); then
    echo 'Backup destination has reached the 30-point limit. Review retention.' >&2
    exit 2
fi

scratch=$(mktemp -d .openbranch-partial.XXXXXX)
trap 'rm -rf -- "$scratch"' EXIT
capture() (
    used_kib=$(du -sk -- "$scratch" | awk '{print $1}')
    remaining_kib=$(( budget_kib - used_kib ))
    if (( remaining_kib < 1 )); then
        echo 'Backup capture exhausted its aggregate size budget.' >&2
        exit 2
    fi
    ulimit -c 0
    ulimit -f "$remaining_kib"
    if [[ -n $capture_identity ]]; then
        timeout --kill-after=10 "$stream_seconds" ssh "${ssh_options[@]}" "root@$host" \
            "plank-openbranch-v1 $1" </dev/null >"$scratch/$2"
    else
        timeout --kill-after=10 "$stream_seconds" ssh "${ssh_options[@]}" "root@$host" \
            "bash -s -- $1" <"$scripts/openbranch-source.sh" >"$scratch/$2"
    fi
)

capture_start=$(date -u +%FT%TZ)
capture images images.tsv
capture references references.tsv
database_start=$(date -u +%FT%TZ)
capture database database.dump
capture originals originals.tar
capture references references-after.tsv
cmp -s "$scratch/references.tsv" "$scratch/references-after.tsv"
rm -- "$scratch/references-after.tsv"
capture roles roles.sql
capture config guests.tar
capture runtime runtime.tar
capture ingress ingress.tar
capture images images-after.tsv
cmp -s "$scratch/images.tsv" "$scratch/images-after.tsv"
rm -- "$scratch/images-after.tsv"
test -s "$scratch/database.dump"

point=openbranch-prod-$(date -u +%Y%m%dT%H%M%S%NZ)
cat >"$scratch/manifest.txt" <<EOF
format: plank-openbranch-1
capture-start-utc: $capture_start
database-dump-start-utc: $database_start
capture-end-utc: $(date -u +%FT%TZ)
source: pve-mini / LXC 108 openbranch-prod / PostgreSQL 16 openbranch_prod
database-method: pg_dump custom format, consistent PostgreSQL snapshot
datasets: database.dump roles.sql originals.tar references.tsv guests.tar runtime.tar ingress.tar
application-version: exact running image identities and repo digests in images.tsv
originals-check: active database references sampled before and after dump and capture, matched by SHA-256
capture-budget-mib: $budget_mib
stream-timeout-seconds: $stream_seconds
checksums: SHA256SUMS
prerequisites: PostgreSQL 16, exact application images, private runtime and ingress credentials, isolated restore target
procedure: docs/src/how-to/recovery.md#openbranch-backup-and-isolated-restore
EOF
(
    cd "$scratch"
    sha256sum database.dump roles.sql originals.tar references.tsv guests.tar \
        runtime.tar ingress.tar images.tsv manifest.txt > SHA256SUMS
)
python3 "$scripts/verify-openbranch.py" "$scratch" --check-ingress
test ! -e "$point"
test ! -L "$point"
mv -T -- "$scratch" "$point"
printf 'Recovery point: %s/%s\n' "$PWD" "$point"
