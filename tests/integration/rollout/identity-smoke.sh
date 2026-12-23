#!/usr/bin/env bash
# A local identity with no public listener or production keys.
set -euo pipefail
umask 077
d=$(mktemp -d)
project="kepler-id-$(basename "$d" | tail -c 9 | tr '[:upper:]' '[:lower:]')"
cp platform/kanidm/{server.toml,compose.yml} "$d"
sed -i 's/127.0.0.1:8443/127.0.0.1:18956/' "$d/compose.yml"
sed -i 's/auth.gleworks.io.vn/auth.kepler.test/g' "$d/server.toml"
function identity() { docker compose -p "$project" -f "$d/compose.yml" "$@"; }
function cleanup_identity() {
    identity down -v --timeout 10
    rm -rf -- "$d"
}
trap cleanup_identity EXIT
mkdir "$d/tls"
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes \
    -subj /CN=auth.kepler.test -addext subjectAltName=DNS:auth.kepler.test \
    -keyout "$d/tls/key.pem" -out "$d/tls/chain.pem" -days 1
chmod 644 "$d/server.toml" "$d/tls/chain.pem"
identity up -d --quiet-pull
function ready() {
    for attempt in {1..35}; do
        if curl --noproxy '*' --cacert "$d/tls/chain.pem" --resolve auth.kepler.test:18956:127.0.0.1 \
            --max-time 3 -fs https://auth.kepler.test:18956/status -o /dev/null; then return; fi
        sleep 1
    done
    identity logs --tail=8
    return 1
}
ready
identity stop identity
identity run --rm --no-deps --entrypoint kanidmd identity database backup -C gzip /data/rehearsal.json.gz
identity run --rm --no-deps --entrypoint kanidmd identity database restore /data/rehearsal.json.gz
identity start identity
ready
echo 'Kanidm passed TLS, backup, restore and restart checks.'
