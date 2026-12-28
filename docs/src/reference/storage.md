# Storage inventory

On 23 December, Mini reported five disks, Ryzen two and Lenovo one. Ryzen detected the 1 TB Seagate with an unmounted ext4 partition. Backups still use its internal SSD. USB device names changed on Mini. Match each disk by its stable identity before any write.

See the [inventory of disk assignments](../inventory/storage.md) for a summary. The checks below have separate dates.

## Disk checks by date

**Observed 2026-12-11 at 06:19 Vietnam time.** SSH checks covered the
three deployed nodes. `lsblk`, `pvesm`, LVM, guest configs and SMART
showed eight physical disks. Use the protected disk identity capture
for full serials, WWNs, filesystem UUIDs and `/dev/disk/by-id` paths.
Linux device names in the table are from this sample and can change
after a reboot or a USB reconnect. See [storage design](../concepts/storage.md).

**Follow-up · 2026-12-11 at 06:54 Vietnam time.** The three hosts
detected seven disks. Mini has five disks, including three unmounted USB
disks. Ryzen and Lenovo each detected one internal SSD. The 1 TB USB disk
was last seen on Ryzen. Mini's `backup-hdd` and `cold-archive` datastores
are inactive because their mount points are empty.

## Physical disks

| Node / device | Physical disk | Raw GiB | Role and filesystem | SMART at sample |
|---|---|---:|---|---|
| Mini `nvme0n1` | Samsung MZVPW128HEGM-00000 NVMe SSD | 119.24 | UEFI partition 2. Partition 3 holds `pve` root (ext4), swap and `local-lvm` | PASS, 34 °C, 10% used, 100% spare, zero critical warnings and media/data integrity errors. Recent error-log entries report invalid commands or namespaces |
| Mini `sda` | Corsair Force LS SATA SSD | 223.57 | Whole-disk LVM PV. `mini-sata` backs all Mini guest volumes | PASS, 30 °C, 23,710 hours |
| Mini `sdb` | WDC WD1600BEVS-75RST0 USB HDD | 149.1 | `sdb1` ext4 `archive-160`, unmounted | Attributes available. USB bridge limits SMART status. Zero reallocated, pending and offline-uncorrectable sectors. 5,332 hours |
| Mini `sdc` | Hitachi HTS545050A7E380 USB HDD | 465.76 | `sdc1` ext4 `archive-500b`, unmounted | PASS with explicit SAT transport. Zero reallocated, pending and offline-uncorrectable sectors. 3,428 hours |
| Mini `sdd` | WDC WD5000LPCX-22VHAT0 USB HDD | 465.76 | `sdd1` ext4 `archive-500a`, unmounted | Attributes available. USB bridge limits SMART status. Zero reallocated, pending and offline-uncorrectable sectors. 4,898 hours |
| Ryzen `sda` | Samsung 860 EVO 500 GB SATA SSD | 465.76 | UEFI partition 2. Partition 3 holds `pve` root (ext4), swap and `local-lvm` | PASS, zero reallocated sectors, 3,326 hours |
| Ryzen `sdb` | Seagate ST1000LM024 HN-M101MBB USB HDD | 931.5 | `sdb1` ext4 `backup-1tb`, unmounted. Filesystem formerly configured on Mini | Attributes available. USB bridge limits SMART status. Zero reallocated, pending and offline-uncorrectable sectors. 29,759 hours |
| Lenovo `sda` | Samsung MZ7LH256HAJD-000L7 SATA SSD | 238.47 | UEFI boot from partition 2. Partition 3 holds `pve` root (ext4), swap and `local-lvm` | PASS, 19 °C, zero reallocated sectors, 12,839 hours |

The former Lenovo USB boot media was absent from enumeration. Disk
hardware on the specialized compute node remains unverified. The
collection used existing SMART attributes and error logs. It did not
start drive self-tests or mount external filesystems. The three nodes
reported no imported ZFS pools. The available sample showed no active
software RAID.

## USB disks and the proposed mirror

**USB checks · 2026-12-11.** Both 500 GB partitions, the 160 GB partition
and the previously attached 1 TB partition passed read-only `e2fsck -fn`.
Both 500 GB partitions and the 1 TB partition contain existing data.
The Hitachi logged 55 historical ATA errors, with the latest captured
entries at 970 power-on hours and a successful short self-test at
3,043 hours. No new drive self-test was started.

A RAID 1 mirror of the two 500 GB disks would provide about 466 GiB
before filesystem overhead. Both disks share Mini's USB controller.
The mirror, backup location and use of the 160 GB and 1 TB disks are
open decisions. Verify a copy of the existing data before reusing a disk.

## Files on the two 500 GB disks

**File inventory · 2026-12-11 at 08:34 Vietnam time.** A read-only
directory scan of the two unmounted 500 GB partitions found:

| Partition | Files | File data | Contents |
|---|---:|---:|---|
| `archive-500a` | 23 | 972 MB | 14 files under `media` and 9 under `data` |
| `archive-500b` | 17 | 1.11 GB | 17 files under `media`. The other directories contain no regular files |

Both partitions store tracks under the same album directory. No regular
file has the same relative path on both disks. All 40 files were later
copied to the operator's private storage. Every copy matched the original
SHA-256, including after download from the local OpenCloud test. The
original partitions were still unmounted in the 19:19 check. The RAID 1
array is pending.

## Proxmox storage capacity

| Host / PVE storage | Type and backing | Usable GiB | Provisioned guest GiB | Used GiB | Available GiB |
|---|---|---:|---:|---:|---:|
| Mini `local` | Directory on NVMe ext4 root | 38.58 | — | 6.50 | 30.09 |
| Mini `local-lvm` | NVMe LVM-thin | 53.87 | 0 | 0 | 53.87 |
| Mini `mini-sata` | SATA LVM-thin | 218.97 | 218 | 19.69 | 199.29 |
| Mini `backup-hdd`, `cold-archive` | Mount-gated directories, both inactive | — | — | — | — |
| Ryzen `local` | Directory on SATA ext4 root, also backs local application archive space | 93.93 | — | 7.95 | 81.17 |
| Ryzen `local-lvm` | SATA LVM-thin | 339.14 | 20 | 3.12 | 336.02 |
| Lenovo `local` | Directory on SATA ext4 root | 67.73 | — | 6.78 | 57.47 |
| Lenovo `local-lvm` | SATA LVM-thin | 141.23 | 0 | 0 | 141.23 |

Proxmox capacity is in GiB converted from its KiB output. Directory availability excludes filesystem reserves. Thin provisioning sums virtual LV sizes. Thin usage counts allocated blocks, while guest filesystem usage is measured inside one guest filesystem and can differ. Observed VG unallocated space was 14.63 GiB on Mini NVMe, 0.12 GiB on Mini SATA and 16.0 GiB each on Ryzen and Lenovo.

## Which guests share a disk?

| Guest volume | Physical failure domain |
|---|---|
| Mini CTs 100, 102, 103, 104 and 108 running. CT 106 stopped. Root sizes are 16, 20, 20, 10, 128 and 20 GiB respectively. CT 104 has a 4 GiB `/music` volume with backup enabled | Mini `mini-sata`. All these volumes depend on that single SATA SSD. |
| Ryzen CT 107 stopped, 20 GiB root | Ryzen `local-lvm`, on the same physical SATA SSD as its host root and local archives. |
| Lenovo had no guests | Its SATA SSD backs the host and the empty `local-lvm`. |

The former Research Hub host bind path was outside the managed guest volumes. Its backing datastore was inactive at retirement and its contents remain unverified. See the [retirement record](configuration-drift.md).

Current LVM-thin guest disks lack the ZFS backend required by native local Proxmox storage replication. No dedicated backup storage is active on Mini. Directory availability on Ryzen and Lenovo is shared host space, not a reserved retention budget. Keep thin data and metadata headroom separate from filesystem free space.

## Earlier capacity and USB checks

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

**VERIFIED · 2026-12-10 16:05 UTC refresh.** Mini enumerates its NVMe and
SATA disks plus three former archive members (`archive-160`, `archive-500a`,
`archive-500b`); their partition UUIDs match the commented `/etc/fstab`
lines 8–10 exactly, and all five relevant paths (`/mnt/disks/archive-500a`,
`archive-500b`, `archive-160`, `/mnt/disks/backup-1tb` and the mergerfs pool
at `/mnt/archive`) were not mounted, with every fstab line still commented.
`pvesm status` still reports `backup-hdd` and `cold-archive` inactive, and
that snapshot recorded these capacities (Mini `mini-sata`: 218 GiB
provisioned virtual size by guest config against 19.66 GiB allocated). The filesystem configured as Mini's `backup-hdd` (UUID
`973e496b…`, label `backup-1tb`) is **not on Mini**: the same UUID and label
were observed on Ryzen `sdb1` (Seagate ST1000LM024, 931.5 GiB), unmounted,
with no Ryzen PVE storage or fstab entry, and its contents were not
inspected. Lenovo's USB media was not enumerated; only its SATA SSD
appeared. Mini's disks enumerated consistently in both 2026-12-10 samples.
`backup-hdd` therefore cannot be reactivated on Mini until a filesystem is
attached and mounted at its path or the storage is repointed with operator
approval; the Nov29 physical-access precautions on contents and SMART
remain open. See [gaps](gap-analysis.md).
