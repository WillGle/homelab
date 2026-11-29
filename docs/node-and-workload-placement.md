# Node and workload placement

## Quick check

| Node | Site | Installed RAM | Internal storage | Preferred workload placement |
|---|---|---|---|---|
| `pve-mini` | Vietnam | 16 GB, 24 GB planned | 119.2 GiB NVMe and 223.6 GiB SATA SSD | Public ingress, primary workloads and local metrics collection. |
| `pve-hp-ryzen` | Vietnam | 8 GB, 16 GB planned | 465.8 GiB SATA SSD | Local backup and recovery. Move staging and the deploy runner here after the RAM upgrade. |
| `pve-lenovo-m920q` | Canada | 16 GB | 238.5 GiB SATA SSD | Off-site backup, independent availability probe and a recovery guest when required. |

Installed RAM is shown in GB. Proxmox may report a lower usable amount. Disk capacities are raw device sizes.

```mermaid
flowchart LR
    subgraph Mini["Mini"]
        Gateway["Public ingress"]
        Primary["Primary workloads"]
        Metrics["Local metrics"]
        StageNow["Staging today"]
    end
    subgraph Ryzen["Ryzen"]
        Backups["Local backup and restore"]
        StageNext["Staging and deploy runner<br/>After RAM upgrade"]
        Reserve["Reserved recovery capacity"]
    end
    subgraph Lenovo["Lenovo"]
        Probe["External availability probe"]
        Storage["Off-site backup"]
        Recovery["Site recovery capacity"]
    end
    StageNow -.->|"Planned move"| StageNext
    Primary -->|"Recovery point"| Backups
    Backups -.->|"Planned replication of backups"| Storage
```

## Placement rules

- Keep ingress and the workloads it exposes within reach of the same local recovery procedure. Rehearse both on Ryzen.
- Separate staging from production at the guest or project level. Keep databases, volumes and credentials separate even while both share Mini.
- Before local failover, confirm Ryzen has enough capacity for ingress, the database and the application under load. Staging and the deploy runner can be stopped to free resources.
- Keep Lenovo outside the Vietnam Corosync cluster. Allocate disk space for both retained backup versions and a restored guest. [Storage](storage-architecture.md) · [Network](network-and-ingress.md)
