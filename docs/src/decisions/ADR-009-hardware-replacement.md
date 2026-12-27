# ADR-009 · Replaceable Proxmox hardware

**Status** — IMPLEMENTED for protected profile, native media preparation
and candidate SSH reconciliation. PARTIAL for controlled enrollment and
replacement. Physical acceptance, cluster rehearsal and site reconstruction
remain gated.

## What stays the same

Git preserves the role and placement contract. Canonical inventory groups
identify the site and stable Proxmox node name. Protected inventory records
the physical identity and capacity evidence per approved machine. A
replacement can hold the same intended role before it is eligible to run
workloads. Existing Terraform addresses and VMIDs survive a reviewed native
move or restore and state reconciliation.

```mermaid
flowchart LR
    Physical["Protected physical UUID, disk and NIC"] --> Node["Canonical Proxmox node"]
    Node --> VN["Vietnam failure domain"]
    Node --> CA["Canada failure domain"]
    VN --> Prod["Production or local recovery"]
    CA --> Audit["Independent observability and DR"]
    Extra["On-demand GPU worker"] --> Accel["Accelerated compute outside quorum"]
    Prod --> Place["Approved placement"]
    Audit --> Place
```

## How to replace a host

Use the native Proxmox assistant and pinned stock media. Gate answer release
at the candidate console on independent identity, disk safety and network
evidence. Use first boot for local readiness and independent SSH trust.
Use Ansible for host-local configuration and the Proxmox Web UI for managed
enrollment. Gate cluster ownership, workload moves, writer activation,
Terraform state and hardware retirement separately. Preserve the two
independent sites and Cloudflare Free-only edge, with no automatic
cross-site voting or writer promotion.

## Recovery requirements

Keep the kit recoverable from outside the site, with offline credentials
and encryption identities held separately from encrypted artifacts. Its
[recovery procedure](../how-to/recovery.md#independent-bootstrap-kit)
covers the source, media, package and provider artifacts, state and data.
Use approved isolated rehearsals to establish installation and recovery
durations. The 99.9% SLO remains a target.

[Provisioning and replacement](../how-to/provisioning.md#provision-one-bare-metal-candidate) ·
[State boundaries](ADR-007-site-state.md) · [Edge policy](ADR-008-edge-free-only.md)
