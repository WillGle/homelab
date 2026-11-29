# ADR-001 · Management interface and execution authority

**Decision · ACCEPTED operating policy.** Use the Proxmox Web UI as the primary operator interface, Terraform for declarative provisioning and lifecycle, Ansible for system/application configuration, deployment and operational automation, and Git as the desired-state authority.

**Purpose, context and problem.** Multiple hosts need reproducible configuration and visibility. Scope covers host, guest and application management across both sites. See [management flow](../architecture/management.md).

**Constraints and evidence.** Proxmox VE is required. The operator administers the three PVE nodes. Terraform currently targets Mini. Ansible coverage is limited to the checked-in guest inventory. [Ownership and drift](../planning/configuration-drift.md)

**Alternatives and trade-offs.** UI-only provisioning is quick for an emergency but creates undocumented permanent state. Adding PDM or another orchestration platform could aggregate visibility and would introduce credentials, a control service and another recovery dependency. Existing per-host UI and scoped IaC suit the current operating policy.

**Consequences and reconsideration.** Record UI emergency changes and reconcile them to Git/IaC. Review additional management only if a measurable multi-site visibility or access problem remains after existing interfaces and automation are evaluated.
