#!/usr/bin/env bash
set -euo pipefail

terraform fmt -check -recursive infra/terraform
just --unstable --fmt --check
bash -n infra/ansible/run.sh
bash -n infra/ansible/playbooks/files/discover.sh
bash -n infra/ansible/playbooks/files/backup-openbranch.sh
bash -n infra/rollout/backup/run.sh
bash -n platform/backup/restic.sh
bash -n infra/ansible/playbooks/files/openbranch-source.sh
bash -n infra/terraform/plan.sh
bash -n tests/reliability/restore-openbranch.sh
sh -n infra/bootstrap/arm-target.sh
sh -n infra/bootstrap/first-boot.sh
bash -n tests/reliability/boot-proxmox-lab.sh
yamllint -d '{extends: default, rules: {line-length: {max: 140}, truthy: {check-keys: false}}}' \
    infra/inventory/hosts.yml infra/inventory/group_vars infra/inventory/connection.example.yml \
    infra/ansible/playbooks infra/ansible/requirements.yml .github/workflows

cd infra/ansible
ansible-lint --offline --profile basic playbooks/
