#!/usr/bin/env bash
set -euo pipefail
umask 077

host=$1
port=$2
destination=$3
expected_mount=$4
expected_source=$5
scripts=$(dirname -- "$(realpath -- "${BASH_SOURCE[0]}")")

if [[ ! $host =~ ^[a-zA-Z0-9.:_-]+$ || $host == -* || ! $port =~ ^[0-9]+$ ]]; then
    echo 'Invalid backup source SSH endpoint.' >&2
    exit 2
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
if (( available_kib < 11 * 1024 * 1024 )); then
    echo 'Backup requires at least 11 GiB free on the destination filesystem.' >&2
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
    # Bound each stream to 64 MiB and two minutes. Partial data stays private.
    ulimit -f 65536
    timeout 120 ssh -F /dev/null -o BatchMode=yes -o ConnectTimeout=8 \
        -o StrictHostKeyChecking=yes -o HostKeyAlias=pve-mini -p "$port" "root@$host" \
        "bash -s -- $1" <"$scripts/openbranch-source.sh" >"$scratch/$2"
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
checksums: SHA256SUMS
prerequisites: PostgreSQL 16, exact application images, private runtime and ingress credentials, isolated restore target
procedure: docs/src/how-to/recovery.md#openbranch-backup-and-isolated-restore
EOF
(
    cd "$scratch"
    sha256sum database.dump roles.sql originals.tar references.tsv guests.tar \
        runtime.tar ingress.tar images.tsv manifest.txt > SHA256SUMS
)
python3 "$scripts/verify-openbranch.py" "$scratch"
mv -T -- "$scratch" "$point"
printf 'Recovery point: %s/%s\n' "$PWD" "$point"
