set positional-arguments := true

default:
    @just --list

# Show canonical site, guest and role groups.
inventory:
    @cd infra/ansible && ansible-inventory --graph

# Compatibility alias for the static inventory listing.
status: inventory

# Write private read-only evidence for the selected site (vn or ca).
discover site connections:
    @bash infra/ansible/run.sh discover "$1" "$2"

# Plan from a private state path and variable file, optionally saving an exact plan.
plan site state vars *output:
    @bash infra/terraform/plan.sh "$@"

# Run one approved baseline or docker play on one managed guest.
configure site guest play connections:
    @bash infra/ansible/run.sh configure "$1" "$4" "$2" "$3"

# Check SSH identity, Proxmox API, bridge, Tailscale and storage visibility.
test-live site connections:
    @bash infra/ansible/run.sh check-access "$1" "$2"

# Create a private OpenBranch point on an explicitly identified filesystem.
backup site connections destination mount source:
    @bash infra/ansible/run.sh backup "$1" "$2" "$3" "$4" "$5"

# Verify the contents and PostgreSQL/originals correspondence for a saved point.
verify-backup point:
    @python3 infra/ansible/playbooks/files/verify-openbranch.py "$1"

# Check a saved production point against its 24-hour recovery objective.
backup-status point:
    @python3 infra/ansible/playbooks/files/verify-openbranch.py "$1" --check-age

# Sample the public OpenBranch /blog path from Canada's native IPv6 uplink.
probe-openbranch connections:
    @bash infra/ansible/run.sh probe-openbranch ca "$1"

# Configure the approved Canada monitoring guest through Lenovo's private console.
configure-ca-monitoring connections:
    @bash infra/ansible/run.sh configure-ca-monitoring ca "$1"

# Validate an explicitly registered candidate and protected identity evidence.
validate-profile profile identities:
    @python3 infra/bootstrap/provision.py "$1" "$2"

# Validate an answer and render the private installer bundle on disk.
bootstrap-iso profile identities credentials source_iso output:
    @python3 infra/bootstrap/provision.py "$1" "$2" --credentials "$3" --iso "$4" --output "$5"

# Check a fresh node using the independently verified SSH host key.
validate-node profile identities host_key ssh_identity:
    @python3 infra/bootstrap/provision.py "$1" "$2" --check-node --host-key "$3" --ssh-identity "$4"

# Reconcile only the candidate's host-local SSH baseline.
bootstrap-node profile identities host_key ssh_identity:
    @python3 infra/bootstrap/provision.py "$1" "$2" --configure-node --host-key "$3" --ssh-identity "$4"

# Verify a protected recovery kit against its required components and hashes.
validate-kit directory:
    @python3 infra/bootstrap/validate-kit.py "$1"

# Reject managed changes in a full copied-state Terraform plan JSON.
check-reconciliation plan *imports:
    @python3 tests/reliability/check-reconciliation.py "$@"

# Run offline checks used by pull request CI, including the book and diagrams.
test:
    @bash tests/static/check.sh

lint:
    @bash tests/static/lint.sh

fmt:
    terraform fmt -recursive infra/terraform
    just --unstable --fmt

docs:
    mdbook-mermaid install docs
    mdbook build docs
