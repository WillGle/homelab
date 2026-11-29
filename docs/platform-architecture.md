# Platform architecture

## Quick check

| Area | Observed baseline | Target |
|---|---|---|
| Vietnam | Mini runs the public gateway and primary workloads. Ryzen runs the one-node `glework` cluster. | Two-node Proxmox HA on the Vietnam LAN, with an independent quorum witness. |
| Canada | Lenovo is a standalone Proxmox host with no guests. | Off-site backup, independent monitoring and manual site recovery. |
| Recovery | A backup made on Mini was restored on Ryzen in a controlled rehearsal. | Scheduled backups and a rehearsed path that restores both workloads and public ingress. |

```mermaid
flowchart LR
    Users["Users"] --> Edge["Public edge"]
    subgraph VN["Vietnam · local HA target"]
        Mini["Mini · primary"]
        Ryzen["Ryzen · recovery and failover"]
        Witness["Independent quorum witness<br/>Location to be selected"]
        Mini -.->|"LAN replication"| Ryzen
        Mini -.- Witness
        Ryzen -.- Witness
    end
    subgraph CA["Canada · separate site"]
        Lenovo["Lenovo · off-site recovery"]
    end
    Edge --> Mini
    Edge -.->|"Local failover"| Ryzen
    Ryzen -.->|"Versioned backup"| Lenovo
    Edge -.->|"Manual site recovery"| Lenovo
```

Solid arrows show the normal traffic path. Dashed links show planned connections or recovery paths. The witness participates in quorum. It holds no workload data.

## Failure boundaries

| Failure | Recovery design |
|---|---|
| Primary node fails | Recover both the workload and its ingress on Ryzen. Start with a manual rehearsal before enabling automated failover. |
| Vietnam site fails | Restore from the off-site copy on Lenovo and switch ingress after confirming the old origin has stopped accepting writes. |
| Logical data loss | Restore a verified historical version. Replication may already contain the same bad change. |

Before enabling local HA, confirm survivor capacity, stable LAN addressing, quorum, fencing and storage replication. A two-node cluster can lose quorum if only one Vietnam node is available and the witness is unreachable. [Placement](node-and-workload-placement.md) · [Recovery](backup-and-recovery-architecture.md)
