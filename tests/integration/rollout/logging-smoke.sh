#!/usr/bin/env bash
# No host logs. Use a new Compose project, synthetic input and loopback only.
set -euo pipefail
umask 077
d=$(mktemp -d)
project="kepler-logs-$(basename "$d" | tail -c 9 | tr '[:upper:]' '[:lower:]')"
cp platform/logging/{compose.yml,loki.yml,config.alloy} "$d"
sed -i 's/127.0.0.1:3100/127.0.0.1:18955/' "$d/compose.yml"
mkdir "$d/events"
touch "$d/events/health.log"
chmod 644 "$d/events/health.log"
chmod 755 "$d/events"
chmod 644 "$d"/{loki.yml,config.alloy}
function logging_compose() { docker compose -p "$project" -f "$d/compose.yml" "$@"; }
function cleanup_logs() {
    logging_compose down --timeout 5 -v
    rm -rf -- "$d"
}
trap cleanup_logs EXIT
logging_compose up -d
for service in loki alloy; do
    docker inspect --format '{{json .HostConfig.LogConfig}}' "$(logging_compose ps -q "$service")" |
        jq -e '.Type == "local" and .Config["max-size"] == "10m" and .Config["max-file"] == "3"' >/dev/null
done
for attempt in {1..45}; do
    if curl -fsS http://127.0.0.1:18955/ready >/dev/null 2>&1; then break; fi
    sleep 1
done
if ! curl -fsS http://127.0.0.1:18955/ready; then
    logging_compose logs --tail=8
    exit 1
fi
printf '%s\n' 'draw healthy' 'openbranch failed' 'draw healthy customer sample' 'token=synthetic' >>"$d/events/health.log"
chmod 644 "$d/events/health.log"
for attempt in {1..35}; do
    curl -fsSG http://127.0.0.1:18955/loki/api/v1/query_range --data-urlencode 'query={job="kepler-health"}' >"$d/result"
    if jq -e '.data.result | length > 0' "$d/result" >/dev/null; then break; fi
    sleep 1
done
jq -e '[.data.result[].values[][1]]|sort == ["draw healthy","openbranch failed"]' "$d/result" || {
    logging_compose logs --tail=35
    exit 1
}
echo "Two health events received. Both disallowed lines were excluded."

# Send a short burst of allowed events and verify the collector drops the excess.
for i in {1..300}; do echo 'backup healthy'; done >>"$d/events/health.log"
for attempt in {1..20}; do
    curl -fsSG http://127.0.0.1:18955/loki/api/v1/query_range \
        --data-urlencode 'query={job="kepler-health"}' --data-urlencode 'limit=400' >"$d/result"
    if jq -e '[.data.result[].values[][1]] | index("backup healthy") != null' "$d/result" >/dev/null; then break; fi
    sleep 1
done
sleep 3
curl -fsSG http://127.0.0.1:18955/loki/api/v1/query_range \
    --data-urlencode 'query={job="kepler-health"}' --data-urlencode 'limit=400' >"$d/result"
jq -e '[.data.result[].values[][1]] |
    (all(. == "draw healthy" or . == "openbranch failed" or . == "backup healthy")) and
    (map(select(. == "backup healthy")) | length > 0 and length < 300)' "$d/result"
echo 'Burst limited. Both containers use bounded local logs.'
