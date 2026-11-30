# Storage inventory

**Purpose and scope.** Owns physical drives, layout, health, storage capacities and guest volume placement. **OBSERVED** on 2026-11-29 at 05:04 UTC via `lsblk`, `findmnt`, LVM commands, `pvesm status`, `smartctl -n standby`, `efibootmgr`, `zpool status` and `/proc/mdstat`. See [storage design](../concepts/storage.md) and [backup capacity assumptions](../concepts/backup-and-dr.md).

| Host / physical disk | Model, interface and media | Raw GiB | Partitions, filesystem and boot | Health |
|---|---|---:|---|---|
| Mini `nvme0n1` | Samsung MZVPW128HEGM-00000, NVMe SSD | 119.24 | ~1 MiB p1, 1 GiB EFI p2, ~118 GiB p3 LVM PV. UEFI boot, ext4 root LV, swap and thin pool | SMART pass. NVMe critical warning 0, 9% used, 0 media/data integrity errors |
| Mini `sda` | Corsair Force LS, SATA SSD | 223.57 | Whole-device LVM PV, `mini-sata` VG and thin pool, ext4 LXC volumes | SMART pass |
| Mini `sdb` | Hitachi HTS545050A7E380, USB-attached HDD | 465.76 | One ext4 partition, unmounted. Contents UNKNOWN | SMART pass, 0 reallocated/pending/uncorrectable sectors reported |
| Ryzen `sda` | Samsung 860 EVO 500 GB, SATA SSD | 465.76 | ~1 MiB p1, 1 GiB EFI p2, ~465 GiB p3 LVM PV. UEFI boot, ext4 root LV, swap and thin pool | SMART pass, 0 reallocated sectors reported |
| Lenovo `sda` | Samsung MZ7LH256HAJD-000L7, SATA SSD | 238.47 | ~1 MiB p1, 1 GiB EFI p2, ~237 GiB p3 LVM PV. UEFI boot, ext4 root LV, swap and thin pool | SMART pass, 0 reallocated sectors reported |
| Lenovo `sdb` | OnlyDisk, USB. Physical media type UNKNOWN | 57.99 | iso9660 signature and four partitions, including FAT and HFS+, unmounted | UNKNOWN, USB bridge rejected SMART query |
| Specialized node | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |

Ansible reobserved successful SMART health checks on the five supported disks at 12:50 UTC. The Lenovo USB bridge still rejected the SMART query. Capacity figures below are from the earlier capture.

No active md RAID arrays or imported ZFS pools were reported on these hosts. SMART results are self-assessments from the query. Controller RAID and offline/external disks require physical verification.

| Host / PVE storage | Type and backing | Usable GiB | Provisioned guest GiB | Used GiB | Available GiB |
|---|---|---:|---:|---:|---:|
| Mini `local` | Directory on NVMe ext4 root | 38.58 | — | 5.95 | 30.64 |
| Mini `local-lvm` | NVMe LVM-thin | 53.87 | 15 | 0.41 | 53.46 |
| Mini `mini-sata` | SATA LVM-thin | 218.97 | 259 | 29.87 | 189.10 |
| Mini `backup-hdd`, `cold-archive` | Mount-gated directories, both inactive | UNKNOWN | — | UNKNOWN | UNKNOWN |
| Ryzen `local` | Directory on SATA ext4 root, also backs local application archive space | 93.93 | — | 6.45 | 82.67 |
| Ryzen `local-lvm` | SATA LVM-thin | 339.14 | 20 | 3.12 | 336.02 |
| Lenovo `local` | Directory on SATA ext4 root | 67.73 | — | 5.52 | 58.73 |
| Lenovo `local-lvm` | SATA LVM-thin | 141.23 | 0 | 0 | 141.23 |

Proxmox capacity is in GiB converted from its KiB output. Directory availability excludes filesystem reserves. Thin provisioning sums virtual LV sizes. Thin usage counts allocated blocks, while guest filesystem usage is measured inside one guest filesystem and can differ. Observed VG unallocated space was 14.63 GiB on Mini NVMe, 0.12 GiB on Mini SATA and 16.0 GiB each on Ryzen and Lenovo.

| Guest volume | Physical failure domain |
|---|---|
| All Mini LXC roots and 104 `/music` (4 GiB, backup flag set) | Mini SATA thin pool. Losing the SSD affects all these volumes. |
| 107 root | Ryzen SATA thin pool, same physical device as its root filesystem and local archives. |

The former Research Hub host bind path was outside the managed guest volumes. Its backing datastore was inactive at retirement and its contents remain unverified. See the [retirement record](configuration-drift.md).

Current LVM-thin guest disks lack the ZFS backend required by native local Proxmox storage replication. No dedicated backup storage is active on Mini. Directory availability on Ryzen and Lenovo is shared host space, not a reserved retention budget. Keep thin data and metadata headroom separate from filesystem free space.

**VERIFIED · 14:04 UTC refresh.** Mini had 31 GiB available on its system
filesystem and 199.5 GiB available in mini-sata. Both inactive storage paths
resolve to the system filesystem without their expected devices. Proxmox
reports both inactive and `is_mountpoint 1` protects native jobs. Ryzen had
83 GiB free on the existing archive filesystem and 336 GiB free in local-lvm.
Lenovo had 59 GiB free on its system filesystem and 141 GiB in local-lvm,
both on one SATA SSD. Its USB media remains unmounted and unsuitable for
backup or restore based on current evidence.

**BLOCKED_PHYSICAL_ACCESS · Mini USB.** The kernel logged repeated USB
resets on an enumerated mass-storage port. The 500 GB Hitachi is visible and
unmounted. The configured 1 TB backup filesystem and the three former
archive members have no active mount. Keep the paths inactive until an
on-site operator compares filesystem IDs with the private fstab history,
checks cables and power, and confirms stable enumeration, SMART and expected
contents. Review the mount plan before enabling any scheduled jobs.

**VERIFIED · 2026-11-30 read-only refresh.** Mini still reported both
`backup-hdd` and `cold-archive` inactive because their paths were not
mounted. No device reset or mount change was performed.
