#!/usr/bin/env bash
set -euo pipefail

if [[ $1 != vn ]]; then
    echo "No Terraform root for '$1'. VN is the only provisioned scope." >&2
    exit 1
fi
if [[ ! -f $2 || ! -s $2 || ! -r $2 || ! -f $3 || ! -r $3 ]]; then
    echo 'Supply a nonempty state snapshot and a readable private .tfvars file.' >&2
    exit 1
fi

root=infra/terraform/stacks/vn
state=$(realpath -- "$2")
vars=$(realpath -- "$3")
terraform -chdir="$root" init -input=false -lockfile=readonly
exec terraform -chdir="$root" plan -input=false -detailed-exitcode "-state=$state" "-var-file=$vars"
