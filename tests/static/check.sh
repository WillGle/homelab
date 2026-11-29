#!/usr/bin/env bash
set -euo pipefail
umask 077

just lint
python3 tests/static/check-edge-policy.py
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

# Validate the tracked configuration in isolation from production state and inputs.
target=infra/terraform/stacks/vn
mkdir -p "$scratch/$target" "$scratch/infra/inventory"
cp "$target"/.terraform.lock.hcl "$scratch/$target/"
for file in "$target"/*.tf; do
    case "$file" in
        */override.tf|*_override.tf) ;;
        *) cp "$file" "$scratch/$target/" ;;
    esac
done
cp infra/inventory/hosts.yml "$scratch/infra/inventory/"
terraform -chdir="$scratch/$target" init -backend=false -input=false -lockfile=readonly
terraform -chdir="$scratch/$target" validate -no-color

(
    cd infra/ansible
    for play in playbooks/*.yml; do
        ansible-playbook --syntax-check "$play"
    done
    ansible-inventory --list > "$scratch/inventory.json"
)
python3 tests/static/check-repo.py "$scratch/inventory.json"

# Scan the current Git-visible checkout, excluding ignored operator artifacts.
mkdir "$scratch/checkout"
while IFS= read -r -d '' file; do
    if [[ -f $file && ! -L $file ]]; then
        install -D -m 0600 -- "$file" "$scratch/checkout/$file"
    fi
done < <(git ls-files --cached --others --exclude-standard -z)
gitleaks dir --redact=100 --no-banner "$scratch/checkout"

just docs
python3 tests/static/check-diagrams.py
