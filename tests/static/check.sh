#!/usr/bin/env bash
set -euo pipefail
umask 077

just lint
just inventory-check
python3 tests/static/test-catalog.py
python3 tests/static/test-rollout.py
python3 tests/static/test-draw.py
python3 tests/static/test-draw-restore.py
python3 tests/static/check-edge-policy.py
python3 tests/static/test-bootstrap.py
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT

# Validate the tracked configuration in isolation from production state and inputs.
mkdir -p "$scratch/infra/inventory"
cp infra/inventory/hosts.yml "$scratch/infra/inventory/"
for target in infra/terraform/stacks/{vn,ca,platform}; do
    mkdir -p "$scratch/$target"
    cp "$target"/.terraform.lock.hcl "$scratch/$target/"
    for file in "$target"/*.tf; do
        case "$file" in
            */override.tf|*_override.tf) ;;
            *) cp "$file" "$scratch/$target/" ;;
        esac
    done
    terraform -chdir="$scratch/$target" init -backend=false -input=false -lockfile=readonly
    terraform -chdir="$scratch/$target" validate -no-color
done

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
python3 tests/static/check-book.py
python3 tests/static/check-diagrams.py
