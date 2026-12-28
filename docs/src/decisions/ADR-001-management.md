# ADR-001 · Management interface and execution authority

**ACCEPTED operating policy.**

- Inspect hosts in the Proxmox web interface.
- Manage the guest lifecycle with Terraform.
- Configure hosts and applications, deploy releases and automate tasks with Ansible.
- Keep the intended configuration in Git.

## Why this matters

Multiple hosts need reproducible configuration and visibility. Scope covers host, guest and application management across both sites. See [management flow](../concepts/management.md).

## Evidence

Proxmox VE is required. The operator administers the three PVE nodes. Terraform currently targets Mini. Ansible coverage is limited to the checked-in guest inventory. [Ownership and drift](../reference/configuration-drift.md)

## Options

UI-only provisioning is quick for an emergency but creates undocumented permanent state. Adding PDM or another orchestration platform could aggregate visibility and would introduce credentials, a control service and another recovery dependency. Existing per-host UI and scoped IaC suit the current operating policy.

## When to review this choice

Record UI emergency changes and reconcile them to Git/IaC. Review additional management only if a measurable multi-site visibility or access problem remains after existing interfaces and automation are evaluated.
