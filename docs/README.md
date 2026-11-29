# Plank Platform operator index

**Purpose and scope.** This page owns navigation for inventory, design, operations and planning. Start with [platform boundaries](architecture/platform.md) or the [read-only discovery procedure](operations/discovery.md). Baseline collected 2026-11-29.

| Operator question | Owner |
|---|---|
| What exists? | [Hardware](inventory/hardware.md) · [Hypervisors](inventory/hypervisors.md) · [Storage](inventory/storage.md) · [Network](inventory/network.md) · [Workloads](inventory/workloads.md) |
| How is it organized? | [Platform](architecture/platform.md) · [Compute](architecture/compute.md) · [Networking](architecture/networking.md) · [Storage](architecture/storage.md) · [Services](architecture/services.md) |
| How is it operated and recovered? | [Discovery](operations/discovery.md) · [Provisioning](operations/provisioning.md) · [Deployment](operations/deployment.md) · [Incident response and recovery](operations/recovery.md) |
| How is reliability evaluated? | [Observability](architecture/observability.md) · [Backup and DR](architecture/backup-and-dr.md) · [Reliability and failure scenarios](architecture/reliability.md) |
| Who can make changes? What choices are open? | [Management](architecture/management.md) · [ADR catalog](decisions/README.md) |
| What should change next? | [Configuration drift](planning/configuration-drift.md) · [Gaps and unknowns](planning/gap-analysis.md) · [Roadmap](planning/roadmap.md) |
| Where did older docs go? | [Documentation ownership audit](planning/documentation-audit.md) |

## Diagram catalog

| View | Owner |
|---|---|
| Physical infrastructure topology | [Platform](architecture/platform.md#physical-infrastructure-topology) |
| Current platform architecture | [Platform](architecture/platform.md#current-platform-architecture) |
| Target platform architecture | [Platform](architecture/platform.md#target-platform-architecture) |
| Network topology | [Networking](architecture/networking.md#network-topology) |
| Service traffic flow | [Services](architecture/services.md#service-traffic-flow) |
| Compute and workload placement | [Compute](architecture/compute.md#compute-and-workload-placement) |
| HA and quorum topology | [Compute](architecture/compute.md#ha-and-quorum-topology) |
| Storage and replication topology | [Storage](architecture/storage.md#storage-and-replication-topology) |
| Backup and disaster recovery flow | [Backup and DR](architecture/backup-and-dr.md#backup-and-disaster-recovery-flow) |
| Observability architecture | [Observability](architecture/observability.md#observability-architecture) |
| Management and automation flow | [Management](architecture/management.md#management-and-automation-flow) |
| Production failure and recovery flow | [Recovery](operations/recovery.md#production-failure-and-recovery-flow) |

## Evidence labels

| Label | Meaning |
|---|---|
| OBSERVED | Direct point-in-time runtime reading or bounded measurement. |
| VERIFIED | Confirmed by authoritative configuration or a named verification test, within the stated scope. |
| DOCUMENTED | Dated source or operator statement awaiting live verification. |
| INFERRED | Conclusion drawn from identified evidence. |
| PROPOSED | Candidate architecture, control or procedure awaiting acceptance or implementation. |
| UNKNOWN | Evidence insufficient. The owner or [gap register](planning/gap-analysis.md) provides a check. |

Inventory describes actual state. Git defines desired configuration. State records Terraform ownership and last-known attributes. Record disagreements in the [drift report](planning/configuration-drift.md).
