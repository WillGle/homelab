# Architecture decision records

These records explain why a design was chosen and what still needs testing.
The original review was on 29 November 2026. Check the [discovery evidence](../reference/discovery-evidence.md),
[open questions](../reference/gap-analysis.md) and [roadmap](../roadmap.md) for later changes.

| ADR | Decision area | Status |
|---|---|---|
| [001](ADR-001-management.md) | PVE Web UI, Terraform and Ansible boundaries | ACCEPTED operating policy |
| [002](ADR-002-compute.md) | Two-node HA, local/Canada QDevice, third node, GPU lifecycle | HA and witness BLOCKED · GPU boundary ACCEPTED |
| [003](ADR-003-storage.md) | Local ZFS replication, Ceph and cross-site data replication | BLOCKED |
| [004](ADR-004-network.md) | Canada IPv6-only, direct vs. DERP | PROPOSED |
| [005](ADR-005-ingress.md) | Caddy, HAProxy, Tunnel redundancy and global routing | Caddy retention PROPOSED · redundancy/routing BLOCKED |
| [006](ADR-006-protection.md) | PBS placement, backup, monitoring and Canada standby | Off-host backup and independent probe PROPOSED · PBS and standby BLOCKED |
| [007](ADR-007-site-state.md) | Separate Terraform state by site | Layout accepted. Production migration and Canada state deferred |
| [008](ADR-008-edge-free-only.md) | Cloudflare cost and edge capability limits | ACCEPTED operating policy · account audit BLOCKED_DEPENDENCY |
| [009](ADR-009-hardware-replacement.md) | Physical identity, native installation, enrollment and independent bootstrap | PARTIAL |

ACCEPTED describes an explicit operating policy. PROPOSED marks a candidate. BLOCKED means a choice depends on missing evidence. Implementation and measured outcomes are tracked by the relevant inventory or architecture owner.
