# Storage

Mini and Ryzen each store guest disks on a local SSD. If the SSD fails,
several guests can go offline at once.

## Storage and replication topology

Solid lines show where data lives today. Dotted lines show possible
future copies. See the [disk inventory](../reference/storage.md) and
[backup coverage](backup-and-dr.md).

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

- Check both data and metadata use in each thin pool.
- Leave room for the host filesystem and a temporary restore.
- Back up existing USB files before reusing a disk.
- Compare disk speed, copy delays and recovery time before choosing
  a [replication method](../decisions/ADR-003-storage.md).
