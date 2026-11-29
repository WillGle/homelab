set positional-arguments := true

default:
    @just --list

# Show canonical site, guest and role groups.
status:
    @cd infra/ansible && ansible-inventory --graph

# Write private read-only evidence for the selected site (vn or ca).
discover site connections:
    @bash infra/ansible/run.sh discover "$1" "$2"

# Plan with an explicit existing state snapshot and private variable file (VN).
plan site state vars:
    @bash infra/terraform/plan.sh "$1" "$2" "$3"

# Run one approved baseline or docker play on one managed guest.
configure site guest play connections:
    @bash infra/ansible/run.sh configure "$1" "$4" "$2" "$3"

# Check SSH identity, Proxmox API, bridge, Tailscale and storage visibility.
test-live site connections:
    @bash infra/ansible/run.sh check-access "$1" "$2"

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
