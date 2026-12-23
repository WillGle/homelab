#!/usr/bin/env bash
# Assert that unsafe destinations fail before SSH or package changes.
set -euo pipefail
umask 077
d=$(mktemp -d)
trap 'rm -rf -- "$d"' EXIT
export ANSIBLE_LOCAL_TEMP="$d/tmp"
function expect_rejection() {
    local name=$1 vmid=$2 rule=$3 group=${4:-kepler_bao}
    cat >"$d/hosts" <<INVENTORY
[docker_hosts]
$name ansible_host=192.0.2.1 ansible_connection=ssh kepler_node=pve-hp-ryzen kepler_vmid=$vmid
[$group:children]
docker_hosts
INVENTORY
    if ansible-playbook --check -i "$d/hosts" infra/ansible/playbooks/02-docker.yml >"$d/log" 2>&1; then
        exit 1
    fi
    grep -Fq "$rule" "$d/log"
    grep -Eq 'unreachable=0 +failed=1' "$d/log"
    if grep -Fq 'Verify the connected guest identity' "$d/log"; then exit 1; fi
}
expect_rejection app-gateway-01 100 'Require a private endpoint'
expect_rejection openbranch-prod 108 'Require a private endpoint'
expect_rejection kepler-bao 108 'Check the OpenBao placement'
expect_rejection kepler-glance 123 'Check the Glance placement' kepler_glance
expect_rejection kepler-loki 122 'Check the logging placement' kepler_loki
echo 'Guest checks rejected all unsafe targets before SSH.'
function reject_candidate() {
    local host=$1 connection=$2 guest=$3 root=$4
    printf '[kepler_candidates]\n%s ansible_host=192.0.2.1 ansible_connection=%s kepler_node=pve-hp-ryzen kepler_vmid=%s\n' \
        "$host" "$connection" "$guest" >"$d/hosts"
    if ansible-playbook --check -i "$d/hosts" infra/ansible/playbooks/release-compose.yml \
        -e "release_name=demo release_slot=blue release_root=$root release_port=80 release_health=/ release_memory_mib=128 release_cores=0.5" \
        -e "release_image=caddy@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0" >"$d/log" 2>&1; then
        exit 1
    fi
    grep -Fq 'Require a dedicated staging or test target' "$d/log"
    grep -Eq 'unreachable=0 +failed=1' "$d/log"
    if grep -Fq 'Confirm the staging guest' "$d/log"; then exit 1; fi
}
reject_candidate kepler-stage ssh 108 /opt/kepler/staging
reject_candidate kepler-stage local 110 /opt/kepler/staging
reject_candidate kepler-local-test ssh 110 /tmp/kepler-release-sample
reject_candidate kepler-local-test local 110 /opt/kepler/staging
echo 'Rejected wrong VMIDs, transports and release directories.'
