#!/usr/bin/env bash
# Rotate synthetic stdout using the same Docker policy as the collectors.
set -euo pipefail
config=$(docker compose -f platform/logging/compose.yml config --format json)
policy=$(jq -ce '.services.loki.logging | select(.driver == "local")' <<<"$config")
test "$policy" = "$(jq -c '.services.alloy.logging' <<<"$config")"
size=$(jq -er '.options["max-size"]' <<<"$policy")
count=$(jq -er '.options["max-file"]' <<<"$policy")
[[ $size == 10m && $count == 3 ]]
image=caddy@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0
id=$(docker create --network none --memory 64m --cpus 1 --log-driver local \
    --log-opt "max-size=$size" --log-opt "max-file=$count" --entrypoint sh "$image" \
    -ec 'echo begin; awk "BEGIN {for (i=1; i<=36000; i++) printf \"%01024d\\n\",i}"; echo end')
trap 'docker rm -fv "$id" >/dev/null' EXIT
docker start "$id" >/dev/null
test "$(timeout 60 docker wait "$id")" = 0
docker logs "$id" | awk '
    NR == 1 {first=$0}
    {last=$0; bytes+=length($0)+1}
    END {
        print "Retained bytes", bytes
        exit !(first != "begin" && last == "end" && bytes > 10485760 && bytes <= 31457280)
    }'
