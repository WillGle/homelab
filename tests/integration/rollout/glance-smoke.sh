#!/usr/bin/env bash
set -euo pipefail
umask 077
d=$(mktemp -d)
project="kepler-glance-$(basename "$d" | tail -c 9 | tr '[:upper:]' '[:lower:]')"
cp platform/glance/{glance.yml,compose.yml} "$d"
sed -i 's/127.0.0.1:8080/127.0.0.1:18957/' "$d/compose.yml"
sed -i -E 's#https://[^ ]+#http://fixture/#g' "$d/glance.yml"
export KEPLER_METRICS_URL=http://fixture
cat >>"$d/compose.yml" <<'YAML'
  fixture:
    image: caddy@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0
    ports:
      - "127.0.0.1:18958:80"
    volumes:
      - ./site:/usr/share/caddy:ro
YAML
mkdir -p "$d/site/api/v1"
chmod 755 "$d/site" "$d/site/api" "$d/site/api/v1"
echo healthy >"$d/site/index.html"
chmod 644 "$d/site/index.html" "$d/glance.yml"
function dashboard() { docker compose -p "$project" -f "$d/compose.yml" "$@"; }
function cleanup_dashboard() {
    dashboard down -v
    rm -rf -- "$d"
}
trap cleanup_dashboard EXIT
function verify_age() {
    printf '{"status":"success","data":{"resultType":"scalar","result":[0,"%s"]}}' "$1" >"$d/site/api/v1/query"
    chmod 644 "$d/site/api/v1/query"
    dashboard up -d --force-recreate --no-deps glance
    curl --noproxy '*' --retry 2 --retry-all-errors -fsS --max-time 4 http://127.0.0.1:18957/api/pages/kepler/content/ >"$d/body" || { dashboard logs --tail 5 glance; exit 1; }
    grep -Fq "$2" "$d/body" || { grep -Ei "old|error|backup|unavailable"  "$d/body"; dashboard logs --tail 5 glance; exit 1; }
    grep -Fq 'OpenBranch' "$d/body"
    grep -Fq 'Draw' "$d/body"
    grep -Fq 'Gleworks' "$d/body"
    echo "$2"
}
dashboard up -d fixture
verify_age 3600 '60 minutes old'
verify_age 90000 '25 hours old'
verify_age -1 'Backup age unavailable'

verify_age NaN 'Backup age unavailable'
dashboard stop glance
[[ $(curl --noproxy '*' -fsS --max-time 3 http://127.0.0.1:18958/) == healthy ]]
echo 'The test service stayed reachable after Glance stopped.'
