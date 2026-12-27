# Storage architecture

Guest disks are local to each host. A disk failure can take several guests offline.

See [actual storage](../reference/storage.md), [backup retention and restore](backup-and-dr.md) and [storage ADR](../decisions/ADR-003-storage.md). Current volumes are **OBSERVED**. Replication and offline retention options are **PROPOSED**.

## Storage and replication topology

**Current and proposed · volumes, device failure domains and candidate copies.** Solid edges show current backing. Dotted edges show an unselected future path.

```mermaid
flowchart TB
    W[OpenBranch data · CT 108] --> S[mini-sata · LVM-thin]
    S --> D[(Mini SATA SSD)]
    S -.-> RR[Proposed Ryzen replica]
    W -.-> C[Versioned backups on Lenovo]
    L[Restore guest · LVM-thin] --> RD[(Ryzen SATA SSD)]
    B[Archives on host root] --> RD
```

A failed Mini SATA SSD affects all Mini guest roots even with its NVMe boot disk intact. A failed Ryzen SATA SSD affects both the available restore guest and archives on Ryzen.

## Capacity checks

Track thin data and metadata growth, filesystem reserve and free restore workspace separately. Preserve any existing USB data before assigning devices. Keep shared files and media independent of required production state. Compare application backups, replicated local guest volumes and shared storage using the measured IO, lag and failure budget in the ADR.
