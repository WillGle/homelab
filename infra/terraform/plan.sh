#!/usr/bin/env bash
set -euo pipefail

case "$1" in
    vn|ca) root="infra/terraform/stacks/$1" ;;
    *) echo "Unknown Terraform scope '$1'. Use vn or ca." >&2; exit 1 ;;
esac
if [[ ! -f $3 || ! -r $3 || $# -gt 4 ]]; then
    echo 'Supply a state path, a readable private .tfvars file and optionally one plan path.' >&2
    exit 1
fi
if [[ $1 == vn || -e $2 ]]; then
    if [[ ! -f $2 || ! -s $2 || ! -r $2 ]]; then
        echo 'Supply a readable, nonempty state snapshot for an existing deployment.' >&2
        exit 1
    fi
fi

umask 077
if [[ $1 == vn && -z ${SSL_CERT_FILE:-} && -s plank-private/rollout/mini-ca.pem ]]; then
    export SSL_CERT_FILE="$PWD/plank-private/rollout/mini-ca.pem"
fi
state=$(realpath -m -- "$2")
vars=$(realpath -- "$3")
plan_options=("-var-file=$vars")
if [[ $# == 4 ]]; then
    output=$(realpath -m -- "$4")
    if [[ $output == "$state" || $output == "$vars" || -e $output || -L $4 ]]; then
        echo 'Use a new plan path distinct from the state and variable files.' >&2
        exit 1
    fi
    plan_options+=("-out=$output")
fi
if [[ $1 == ca ]]; then
    terraform -chdir="$root" init -input=false -lockfile=readonly -reconfigure "-backend-config=path=$state"
else
    terraform -chdir="$root" init -input=false -lockfile=readonly
    plan_options+=("-state=$state")
fi
exec terraform -chdir="$root" plan -input=false -detailed-exitcode "${plan_options[@]}"
