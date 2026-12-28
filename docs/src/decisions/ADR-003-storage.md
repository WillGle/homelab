# ADR-003 · Replication and shared storage

**BLOCKED.** Retain existing storage during discovery. Select a replication design only against measured recovery and growth requirements.

## Why this matters

Determine which data needs local restartable volumes, geographic copies and version history. [Storage boundaries](../concepts/storage.md)

## Evidence

Current guest disks use node-local LVM-thin. Mini's production disk and Ryzen's local archives each have a physical disk failure boundary. An additional disk layout, clean migration workspace and sustained cross-site throughput are unverified. [Disk and datastore inventory](../reference/storage.md) · [Network measurements](../reference/network.md)

## Options

| Alternative | Trade-offs and consequences |
|---|---|
| Keep LVM-thin and restore app/guest backups | Preserves current topology and proves recoverability. Recovery excludes writes after the last consistent point |
| Native PVE ZFS replication in Vietnam | Can shorten local recovery with suitable local ZFS volumes. Requires migration, spare capacity, measured lag, takeover and rollback |
| Ceph shared storage | Requires independent storage failure domains, suitable devices, network and quorum. Current topology supplies insufficient evidence for maintenance or degraded-mode performance |
| Cross-site application/log/volume replication | May reduce data loss, but lag, write fencing, bandwidth and data residency must be measured. Replication can propagate corruption |
| Versioned cross-site backups | Establishes independent history with simpler failure isolation. Recovery time and transfer schedule depend on tested restore and capacity |

## When to review this choice

Measure change rate, disk endurance and I/O, LAN and approved WAN transfer behavior, replica lag under load and isolated restore. Inventory external disk contents before any move. Select the smallest option that meets approved RPO/RTO and retention, with a tested rollback for migrations.

## Further reading

[Proxmox storage replication](https://pve.proxmox.com/pve-docs/chapter-pvesr.html)
