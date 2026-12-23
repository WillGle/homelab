#!/usr/bin/env bash
# Run a bounded restore in disposable containers sharing a loopback-only network.
set -euo pipefail
shopt -s inherit_errexit
umask 077

if [[ $# -lt 2 || $# -gt 3 || ( $# -eq 3 && $3 != --cold-cache ) ]]; then
    echo 'Usage: restore-openbranch.sh POINT IMAGE_DIRECTORY [--cold-cache]' >&2
    exit 2
fi
cold_cache=${3:-}

point=$(realpath -e -- "$1")
archive_dir=$(realpath -e -- "$2")
repo=$(realpath -- "$(dirname -- "${BASH_SOURCE[0]}")/../..")
python3 "$repo/infra/ansible/playbooks/files/verify-openbranch.py" "$point" --images "$archive_dir"

engine=${DOCKER_HOST:-$(docker context inspect --format '{{.Endpoints.docker.Host}}')}
if [[ $engine != unix://* ]] || [[ -n ${DOCKER_CONTEXT:-} ]]; then
    echo 'The restore needs a local Unix-socket Docker context with no context override.' >&2
    exit 2
fi
if [[ $cold_cache ]]; then
    initial_images=$(docker image ls --all --quiet)
    initial_containers=$(docker container ls --all --quiet)
    if [[ -n $initial_images || -n $initial_containers ]]; then
        echo 'Cold-cache verification requires a dedicated, initially empty local Docker engine.' >&2
        exit 2
    fi
    (
        cd "$archive_dir"
        sha256sum --strict --check images.SHA256SUMS
    )
    echo 'Cold-cache preflight passed: empty local engine and checked image archives.'
fi
resolve_image() {
    local service=$1 image archive config
    image=$(awk -v name="openbranch-prod-$service-1" '$1==name {print $2}' "$point/images.tsv")
    [[ $image =~ ^sha256:[0-9a-f]{64}$ ]]
    if [[ ! $cold_cache ]] && docker image inspect "$image" >/dev/null 2>&1; then
        printf '%s\n' "$image"
        return
    fi

    # The production engine identifies images by OCI manifest. A classic
    # receiver store identifies the same loaded image by its config digest.
    archive="$archive_dir/openbranch-$service-image.tar.gz"
    config=$(python3 - "$archive" "$image" <<'PY'
import hashlib
import json
import sys
import tarfile

archive_name, image = sys.argv[1:]
with tarfile.open(archive_name, "r:gz") as archive:
    manifest = archive.extractfile("blobs/sha256/" + image.removeprefix("sha256:")).read()
if "sha256:" + hashlib.sha256(manifest).hexdigest() != image:
    raise SystemExit("Archived OCI manifest does not match the running image")
print(json.loads(manifest)["config"]["digest"])
PY
    )
    [[ $config =~ ^sha256:[0-9a-f]{64}$ ]]
    if [[ $cold_cache ]] || ! docker image inspect "$config" >/dev/null 2>&1; then
        timeout 180 docker load --input "$archive" >&2
    fi
    if docker image inspect "$image" >/dev/null 2>&1; then
        printf '%s\n' "$image"
    else
        test "$(docker image inspect --format '{{.Id}}' "$config")" = "$config"
        printf '%s\n' "$config"
    fi
}

image_started=$(date +%s)
db_image=$(resolve_image db)
web_image=$(resolve_image web)
worker_image=$(resolve_image worker)
if [[ $cold_cache ]]; then
    image_seconds=$(( $(date +%s) - image_started ))
    printf 'Loaded and verified all three exact image archives in %s seconds.\n' "$image_seconds"
fi

scratch=$(mktemp -d)
db=
web=
worker=
cleanup() {
    local status=$?
    if [[ -n $worker ]]; then docker rm -fv "$worker" >/dev/null || status=1; fi
    if [[ -n $web ]]; then docker rm -fv "$web" >/dev/null || status=1; fi
    if [[ -n $db ]]; then docker rm -fv "$db" >/dev/null || status=1; fi
    rm -rf -- "$scratch" || status=1
    exit "$status"
}
trap cleanup EXIT
started=$(date +%s)
# Check the actual namespace before importing any customer records.
verify_isolation() {
    local container=$1 expected=$2
    test "$(docker inspect --format '{{.HostConfig.NetworkMode}}' "$container")" = "$expected"
    test "$(docker inspect --format '{{len .HostConfig.PortBindings}}' "$container")" = 0
    test "$(docker inspect --format '{{.HostConfig.Privileged}}' "$container")" = false
    docker exec "$container" sh -ec '
        found_lo=0
        for path in /sys/class/net/*; do
            test -d "$path" || continue
            test "${path##*/}" = lo || exit 1
            found_lo=1
        done
        test "$found_lo" = 1
        test "$(grep -Ec "^[[:space:]]*[[:alnum:]_.-]+:" /proc/net/dev)" = 1
        grep -Eq "^[[:space:]]*lo:" /proc/net/dev
    '
}

db=$(docker run -d --pull=never --network none --restart=no --memory 512m --cpus 1 \
    --tmpfs /var/lib/postgresql/data:rw,size=256m \
    -e POSTGRES_USER=plank_restore -e POSTGRES_PASSWORD=isolated-restore \
    -e POSTGRES_DB=postgres "$db_image")
timeout 45 sh -c 'until docker exec "$1" pg_isready -q -h 127.0.0.1 -U plank_restore; do sleep 1; done' sh "$db"
verify_isolation "$db" none
docker exec "$db" sh -ec 'grep -q " /var/lib/postgresql/data tmpfs " /proc/mounts'
mkdir -m 0755 "$scratch/originals"
tar --no-same-owner --no-same-permissions -xf "$point/originals.tar" -C "$scratch/originals"
find "$scratch/originals" -type f -exec chmod a+r -- {} +

psql=(docker exec -i "$db" psql -XqAt -v ON_ERROR_STOP=1 -U plank_restore)
timeout 30 "${psql[@]}" -d postgres <"$point/roles.sql"
timeout 90 docker exec -i "$db" pg_restore --exit-on-error --create -U plank_restore \
    -d postgres <"$point/database.dump"
timeout 30 "${psql[@]}" -d openbranch_prod >"$scratch/restored-references.tsv" <<'SQL'
COPY (
    SELECT v.checksum, v.object_key
    FROM file_versions v JOIN materials m ON m.id = v.material_id
    WHERE m.purged_at IS NULL
    ORDER BY v.object_key
) TO STDOUT;
ALTER ROLE wisdomtree_web PASSWORD 'isolated-web';
ALTER ROLE wisdomtree_worker PASSWORD 'isolated-worker';
BEGIN;
CREATE TEMP TABLE plank_restore_check (value integer);
INSERT INTO plank_restore_check VALUES (1);
SELECT value FROM plank_restore_check;
ROLLBACK;
SQL
test "$(tail -1 "$scratch/restored-references.tsv")" = 1
sed -i '$d' "$scratch/restored-references.tsv"
cmp "$point/references.tsv" "$scratch/restored-references.tsv"

web=$(docker run -d --pull=never --network "container:$db" --restart=no --memory 768m --cpus 1 \
    -v "$scratch/originals:/data/originals:ro" \
    -e DATABASE_URL=postgresql://wisdomtree_web:isolated-web@127.0.0.1:5432/openbranch_prod \
    -e APP_URL=http://127.0.0.1:3000 -e FILE_STORAGE_DIR=/data/originals "$web_image")
verify_isolation "$web" "container:$db"
timeout 45 bash -c '
    until docker exec "$1" node -e '\''
        fetch("http://127.0.0.1:3000/blog", {signal: AbortSignal.timeout(4000)})
          .then(async r => {
              if (r.status !== 200 || !(await r.text()).includes("OpenBranch / Blog"))
                  process.exitCode = 1;
          })
          .catch(() => { process.exitCode = 1; });
    '\''; do sleep 1; done
' bash "$web"
printf 'Isolated restore verified in %s seconds. PostgreSQL refs=%s, write transaction and /blog passed.\n' \
    "$(( $(date +%s) - started ))" "$(wc -l <"$scratch/restored-references.tsv")"

# Rebuild the worker separately against the restored queue through loopback.
# Only the disposable database URL is passed to the worker.
worker_started=$(date +%s)
worker=$(docker run -d --pull=never --network "container:$db" --restart=no --memory 768m --cpus 1 \
    --read-only --tmpfs /tmp:rw,size=128m --pids-limit 64 --cap-drop ALL \
    --security-opt no-new-privileges:true -v "$scratch/originals:/data/originals:ro" \
    -e DATABASE_URL=postgresql://wisdomtree_worker:isolated-worker@127.0.0.1:5432/openbranch_prod \
    -e APP_URL=http://127.0.0.1:3000 -e FILE_STORAGE_DIR=/data/originals "$worker_image")
verify_isolation "$worker" "container:$db"
timeout 45 bash -c '
    until docker logs "$1" 2>&1 | grep -F "Extraction worker ready" >/dev/null; do
        test "$(docker inspect --format "{{.State.Running}}" "$1")" = true || exit 1
        sleep 1
    done
' bash "$worker"
printf 'Isolated worker connected to the restored extraction queue in %s seconds.\n' \
    "$(( $(date +%s) - worker_started ))"
