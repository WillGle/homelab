# ADR-003 · Replication and shared storage

**Decision · BLOCKED.** Retain existing storage during discovery. Select a replication design only against measured recovery and growth requirements.

**Purpose, context and problem.** Determine which data needs local restartable volumes, geographic copies and version history. [Storage boundaries](../architecture/storage.md)

**Constraints and evidence.** Current guest disks use node-local LVM-thin. Mini's production disk and Ryzen's local archives each have a physical disk failure boundary. An additional disk layout, clean migration workspace and sustained cross-site throughput are unverified. [Disk and datastore inventory](../inventory/storage.md) · [Network measurements](../inventory/network.md)

| Alternative | Trade-offs and consequences |
|---|---|
| Keep LVM-thin and restore app/guest backups | Preserves current topology and proves recoverability. Recovery excludes writes after the last consistent point |
| Native PVE ZFS replication in Vietnam | Can shorten local recovery with suitable local ZFS volumes. Requires migration, spare capacity, measured lag, takeover and rollback |
| Ceph shared storage | Requires independent storage failure domains, suitable devices, network and quorum. Current topology supplies insufficient evidence for maintenance or degraded-mode performance |
| Cross-site application/log/volume replication | May reduce data loss, but lag, write fencing, bandwidth and data residency must be measured. Replication can propagate corruption |
| Versioned cross-site backups | Establishes independent history with simpler failure isolation. Recovery time and transfer schedule depend on tested restore and capacity |

**Reconsideration.** Measure change rate, disk endurance and I/O, LAN and approved WAN transfer behavior, replica lag under load and isolated restore. Inventory external disk contents before any move. Select the smallest option that meets approved RPO/RTO and retention, with a tested rollback for migrations.

**Technical reference.** [Proxmox storage replication](https://pve.proxmox.com/pve-docs/chapter-pvesr.html)
