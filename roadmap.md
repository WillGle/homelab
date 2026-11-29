# Homelab roadmap

This roadmap covers platform work across three Proxmox nodes in Vietnam and Canada. The [architecture index](docs/README.md) describes the design. This page gives the implementation order and the evidence needed to move forward.

## Starting point

| Area | Verified baseline |
|---|---|
| Placement | Mini runs the gateway, primary workloads and staging. Ryzen holds a tested local recovery point. Lenovo is a standalone host in Canada. |
| Deployment | CI and private staging exist. Production releases have been performed manually. A common deployment pipeline is planned. |
| Recovery | A pre-launch backup was restored on Ryzen during a rehearsal. Scheduled backups and cross-site recovery are planned. |
| Storage | Production uses internal SSDs. The USB NAS and backup layout is planned. |

**Next priority:** reconcile workload placement and design the deployment pipeline. In parallel, establish scheduled backups and alerts before changing the production storage or cluster.

## Dependencies

```mermaid
flowchart LR
    Base["1. Reconcile baseline"]
    Place["2. Prepare workload placement"]
    Pipeline["3. Prove deployment pipeline"]
    Backup["4. Schedule backup and alerts"]
    Local["Restore workloads and ingress on Ryzen"]
    ProdAuto["Production automation"]
    HA["5. Rehearse Vietnam HA"]
    DR["6. Rehearse Canada DR"]
    USB["7. Map and validate USB storage"]

    Base --> Place --> Pipeline
    Base --> Backup --> Local
    Pipeline --> ProdAuto
    Local -->|"Verified recovery required"| ProdAuto
    Place --> HA
    Local --> HA
    Local --> DR
    Base --> USB
```

Pipeline design and staging tests can begin while scheduled backups are being built. Production automation depends on verified backup and recovery. USB work is a separate track for shared files and backup capacity.

## Milestones

| Milestone | Work | Acceptance evidence |
|---|---|---|
| **1. Reconcile the baseline** | Compare running guests, disks and network assignments with Terraform state and Ansible inventory. Confirm actual RAM and storage on each node. | The inventory matches the observed platform. A scoped Terraform plan shows no unintended creation, replacement or deletion. |
| **2. Prepare workload placement** | Keep the primary workloads and gateway on Mini. After the Ryzen RAM upgrade, plan the staging and deploy runner moves. Keep staging data and credentials separate from production. | Staging works on its destination and production remains reachable. Ryzen retains enough capacity to recover the gateway and primary workloads. |
| **3. Prove the multi-service deployment pipeline** | Keep testing, builds and scans on GitHub-hosted runners. Use a private runner for staging only. Review configuration changes, pinned upstream images and application releases independently. | One application image digest passes CI and staging. An operator can approve and deploy that digest. An ingress change passes config validation and a route check. A failed deployment has a tested rollback or recovery path. |
| **4. Schedule backup and alerts** | Capture consistent DB and file recovery points, plus the configuration needed to bring back workloads and ingress. Add backup-age, HTTPS and capacity alerts. | A current backup restores on Ryzen with Mini unavailable. Record recovery point and recovery time against the workload targets. A controlled failure sends an alert. |
| **5. Rehearse Vietnam HA** | Confirm stable LAN addressing, an independent quorum witness, fencing and SSD replication. Plan storage migration with a tested rollback. Verify how ingress follows the recovered workload. | Loss of either Vietnam node is rehearsed, including quorum and access from outside the LAN. Only one origin accepts writes. |
| **6. Rehearse Canada DR** | Confirm which data may be copied off-site and measure transfer time and disk needs. Set up a backup destination and independent probe on Lenovo. | Restore workloads and ingress with Vietnam unavailable. Verify one write-capable origin and test returning data and traffic to Vietnam. |
| **7. Map and validate USB storage** | Inventory disks by UUID and serial. Preserve existing files before creating the NAS pool. Add backup capacity and an offline copy where practical. | Verify the pool and a file restore. Confirm production, databases and ingress remain available with USB storage unavailable. |

## Design references

- [Node and workload placement](docs/node-and-workload-placement.md)
- [Deployment architecture](docs/deployment-architecture.md)
- [Security architecture](docs/security-architecture.md)
- [Observability architecture](docs/observability-architecture.md)
- [Backup and recovery architecture](docs/backup-and-recovery-architecture.md)
- [Network and ingress](docs/network-and-ingress.md)
- [Storage architecture](docs/storage-architecture.md)
- [Platform architecture](docs/platform-architecture.md)
