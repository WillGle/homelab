#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
export CHECKPOINT_DISABLE=1
stack=infra/terraform/stacks/platform
private=$(realpath plank-private/rollout)
export SSL_CERT_FILE="$private/ryzen-ca.pem"
test -s "$SSL_CERT_FILE"
if [[ ${KEPLER_OFFLINE:-0} == 1 ]]; then
    private="$private/offline"
    mkdir -p "$private"
else
    : "${PROXMOX_VE_API_TOKEN:?Set a scoped Ryzen API token}"
    [[ $PROXMOX_VE_API_TOKEN != offline@* ]]
fi
target=${1:?select guest}
case "$target" in
    bao) enabled='["bao"]' ;;
    identity) enabled='["bao","identity"]' ;;
    glance) enabled='["bao","identity","loki","glance"]' ;;
    loki) enabled='["bao","identity","loki"]' ;;
    *) exit 2 ;;
esac
export TF_DATA_DIR="$private/platform-data"
export TF_VAR_enabled="$enabled"
export TF_VAR_ssh_public_key="$(cat "$HOME/.ssh/id_ed25519.pub")"
export TF_VAR_endpoint="https://pve-hp-ryzen:8006"
opts=()
cache=$PWD/terraform/nodes/node-mini1/.terraform/providers
if [[ -d $cache ]]; then opts+=("-plugin-dir=$cache"); fi
terraform -chdir="$stack" init -input=false -lockfile=readonly -backend-config="path=$private/platform.tfstate" "${opts[@]}" >/dev/null
work=$(mktemp -d "$private/plan-XXXXXXXX")
trap 'rm -f "$work/result.plan" "$work/result.json"; rmdir "$work"' EXIT
terraform -chdir="$stack" plan -input=false -no-color -out="$work/result.plan" >"$private/$target.log"
terraform -chdir="$stack" show -json "$work/result.plan" >"$work/result.json"
python3 infra/rollout/guard.py "$work/result.json" --target "$target"
mv "$work/result.json" "$private/$target.json"
mv "$work/result.plan" "$private/$target.plan"
