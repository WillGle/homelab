#!/usr/bin/env bash
# Fail if the isolated server has been initialized.
set -euo pipefail
umask 077
tmp=$(mktemp -d)
isolation=$PWD/platform/openbao/check-isolation.sh
prepare=$PWD/platform/openbao/prepare.sh
cp platform/openbao/{bao.hcl,compose.yml} "$tmp"
cd "$tmp"
mkdir tls
project=kepler-smoke-${tmp##*.}
project=${project,,}
function compose() { docker compose -p "$project" -f compose.yml "$@"; }
function cleanup_smoke() {
    compose down -v --timeout 5
    rm -f "$tmp/held.pem" "$tmp/status.json" "$tmp/tls/key.pem" "$tmp/tls/cert.pem" "$tmp/bao.hcl" "$tmp/compose.yml"
    rmdir "$tmp/tls" "$tmp"
}
trap cleanup_smoke EXIT
bash "$prepare"
fingerprint=$(sha256sum tls/cert.pem)
bash "$prepare"
test "$fingerprint" = "$(sha256sum tls/cert.pem)"
mv tls/cert.pem "$tmp/held.pem"
if bash "$prepare"; then exit 1; fi
mv "$tmp/held.pem" tls/cert.pem
function verify_sealed() {
    local rc attempt container
    container=$(compose ps -q bao)
    bash "$isolation" "$container"
    for attempt in {1..10}; do
        rc=0
        compose exec -T bao bao status -format=json >status.json || rc=$?
        if [[ $rc == 2 ]] && jq -e '.initialized==false and .sealed==true and .storage_type=="raft"' status.json >/dev/null; then
            echo "TLS verified. OpenBao is sealed and not initialized."
            return 0
        fi
        sleep 2
    done
    return 1
}
compose up -d --quiet-pull
verify_sealed
compose restart --timeout 5 bao
verify_sealed
