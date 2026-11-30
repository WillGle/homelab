# Hypervisor inventory

**Purpose and scope.** Owns observed Proxmox versions, cluster state, host resources, package sources, configured jobs and pools. **OBSERVED** on 2026-11-29 at 05:04 UTC over SSH using `pveversion`, `pvecm status`, `ha-manager status` and local Proxmox API GETs via `pvesh`. See [network inventory](network.md) for bridges and firewall and [storage inventory](storage.md) for datastore capacity.

| Host | PVE / kernel | Cluster and quorum | CPU / 1-minute load | OS usable RAM / used / available (GiB) |
|---|---|---|---|---|
| Mini | 9.2.2 / 7.0.2-6-pve | Standalone. No Corosync config | 4 logical CPUs / 0.31 | 15.50 / 3.14 / 12.36 |
| Ryzen | 9.2.27 / 7.0.14-29-pve | `glework`, config v1, Knet, secure auth, votequorum, single node on LAN. Quorate 1/1, no witness | 8 / 0.08 | 6.70 / 2.07 / 4.63 |
| Lenovo | 9.2.28 / 7.0.2-6-pve | Standalone. No Corosync config | 6 / 0.08 | 15.46 / 2.78 / 12.68 |

All three responded again at 12:50 UTC via Ansible. PVE versions, kernel, quorum, HA status and empty Proxmox backup and replication job lists were corroborated. Utilization in the table is from the earlier capture. The instantaneous node API CPU samples rounded to zero and swap use was zero. The highest day-RRD sampled CPU values were 28.48% on Mini, 22.71% on Ryzen and 1.80% on Lenovo. Use longer workload-specific measurements to size a production survivor. HA manager reported watchdog standby on each host and no HA services. Each local API also reported an empty resource pool list in the original capture. That scope covers Proxmox scheduling. See [backup and DR](../concepts/backup-and-dr.md) for application backups.

Package cache showed Debian trixie and Tailscale stable on all three, with PVE no-subscription package indexes available on Ryzen and Lenovo. Source files explicitly disable enterprise PVE and enterprise Ceph on all three. No enabled PVE repository was found on Mini. Package-update readiness is tracked in [gaps](gap-analysis.md). The specialized hypervisor is UNKNOWN.

**VERIFIED · 2026-11-30 read-only SSH.** Mini and Lenovo remain standalone.
Ryzen remains the sole member of `glework` and is quorate with one vote
and no QDevice. The three manager versions above were unchanged. Lenovo
had no monitoring guest 100 or recovery receiver directory. Ryzen's
`nic0` still reported 100 Mb/s full-duplex and only `local` and `local-lvm`
were active. See [provisioning gates](../how-to/provisioning.md#enroll-or-replace-a-node).
