# Storage architecture

## Quick check

| Purpose | Placement | Status |
|---|---|---|
| Production databases and uploads | Mini internal SSD, inside Proxmox-managed guest storage | In use on LVM-thin. |
| Local recovery and backup | Ryzen internal SSD | In use for the tested recovery point. |
| Local HA replica | Internal SSD on Mini and Ryzen | Planned. ZFS replication requires a storage migration with a tested rollback. |
| NAS and shared app files | Two 500 GB USB disks on Mini | Planned RAID 1, about 466 GiB before filesystem overhead. |
| Backup capacity | 1 TB USB on Ryzen, 160 GB USB for a selected offline copy | Planned after the disks are mapped and existing data is verified. |

```mermaid
flowchart LR
    Prod["Production writes"] --> SSD["Mini internal SSD"]
    SSD -.->|"HA replication target"| Replica["Ryzen internal SSD"]
    SSD -->|"Backup stored today"| Ryzen["Ryzen internal SSD backup directory"]
    Ryzen -.->|"Planned capacity expansion"| Backup["USB 1 TB datastore"]
    Backup -.->|"Selected copy if it fits"| Offline["USB 160 GB · offline"]
    Pair["Two USB 500 GB disks"] -.-> NAS["RAID 1 NAS pool"]
    NAS -.-> Files["Media, ISO and shared files"]
```

## Storage boundaries

Keep data required for application recovery on internal SSD. The NAS pool can be unavailable while production continues. RAID 1 tolerates a single member failure when the host and remaining disk are available. A two-disk mergerfs pool is the capacity-oriented option, with about 931 GiB before filesystem overhead and a restore required for files whose member disk fails.

Map external disks by UUID and serial and verify the existing contents before creating a pool. Follow [backup and recovery](backup-and-recovery-architecture.md) for retention and restore requirements.
