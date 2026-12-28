# Hypervisor inventory

The three hosts run Proxmox independently. Ryzen is the only host with a cluster configured, and it has one vote.

The first check ran on 2026-11-29 at 05:04 UTC with a follow-up on 2026-12-10 at 16:05 UTC over SSH using `pveversion`, `pvecm status`, `ha-manager status`, `ethtool nic0`, `/proc/meminfo` and local Proxmox API GETs via `pvesh`. See [network inventory](network.md) for bridges and firewall and [storage inventory](storage.md) for datastore capacity.

## December host checks

**Latest check · 2026-12-11 at 06:54 Vietnam time.** SSH worked on all
three hosts. The `vmbr0` bridge was up on each host. RAM values come
from `free -m`, rounded to one decimal place.

| Host | PVE / running kernel | Cluster | Logical CPUs | Usable / available RAM (GiB) |
|---|---|---|---:|---:|
| Mini | 9.2.2 / 7.0.2-6-pve | Standalone | 4 | 15.5 / 13.1 |
| Ryzen | 9.3.1 / 7.0.14-32-pve | `glework`, one node, quorate | 8 | 22.4 / 20.4 |
| Lenovo | 9.3.1 / 7.0.14-32-pve | Standalone | 6 | 15.5 / 13.7 |

## Earlier cluster and storage observations

**Historical snapshot · 2026-12-10 at 16:05 UTC.**

| Host | PVE / kernel | Cluster and quorum | CPU / 1-minute load | OS usable RAM / used / available (GiB) |
|---|---|---|---|---|
| Mini | 9.2.2 / 7.0.2-6-pve | Standalone. No Corosync config | 4 logical CPUs / 0.14 | 15.50 / 2.44 / 13.05 |
| Ryzen | 9.3.1 / 7.0.14-29-pve | `glework`, config v1, Knet, secure auth, votequorum, single node on LAN. Quorate 1/1, no witness | 8 / 0.01 | 6.70 / 1.99 / 4.71 |
| Lenovo | 9.3.1 / 7.0.2-6-pve | Standalone. No Corosync config | 6 / 0.08 | 15.46 / 1.83 / 13.63 |

All three responded again at 12:50 UTC on 2026-11-29 via Ansible. PVE versions, kernel, quorum, HA status and empty Proxmox backup and replication job lists were corroborated then. The table now carries the 2026-12-10 16:05 UTC snapshot; the 2026-11-29 day-RRD CPU maxima were 28.48% on Mini, 22.71% on Ryzen and 1.80% on Lenovo, against 14.07%, 2.41% and 1.90% in the 2026-12-10 day series (1,440 samples each; day peak memory used 2.47, 1.99 and 1.86 GiB, day minimum available 13.03, 4.72 and 13.60 GiB). Swap use was zero on all three at the snapshot. Use longer workload-specific measurements to size a production survivor. HA manager reported watchdog standby on each host and no HA services, and each local API reported empty backup, replication and pool lists. That scope covers Proxmox scheduling. See [backup and DR](../concepts/backup-and-dr.md) for application backups.

## Package sources and maintenance

Package cache showed Debian trixie and Tailscale stable on all three, with PVE no-subscription package indexes available on Ryzen and Lenovo. Source files explicitly disable enterprise PVE and enterprise Ceph on all three. No enabled PVE repository was found on Mini. Package-update readiness is tracked in [gaps](gap-analysis.md). The specialized hypervisor is UNKNOWN.

**VERIFIED · 2026-11-30 read-only SSH.** Mini and Lenovo remain standalone.
Ryzen remains the sole member of `glework` and is quorate with one vote
and no QDevice. The three manager versions recorded in the 2026-11-29
baseline were unchanged. Lenovo
had no monitoring guest 100 or recovery receiver directory. Ryzen's
`nic0` still reported 100 Mb/s full-duplex and only `local` and `local-lvm`
were active. See [provisioning gates](../how-to/provisioning.md#enroll-or-replace-a-node).

**VERIFIED · 2026-12-10 16:05 UTC refresh.** Ryzen and Lenovo now run
pve-manager 9.3.1; their kernels are unchanged (Ryzen 7.0.14-29-pve,
Lenovo 7.0.2-6-pve), so Lenovo's running kernel predates its manager
package. Mini remains 9.2.2 / 7.0.2-6-pve. Host uptimes were 5d10h on
Mini, 3w4d on Ryzen and 3w2d on Lenovo. Mini and Lenovo still have no
`/etc/pve/corosync.conf` (standalone); Ryzen remains `glework` config v1,
secure auth, 1/1 votes and quorate. Ryzen's `nic0` now negotiates
1 Gb/s full-duplex (see [network refresh](network.md)). The official
`check-access` playbook passed on both sites (SSH identity, API, storage,
`vmbr0` and Tailscale). Package sources were not rechecked in this
collection, so repository readiness remains as recorded on 2026-11-29.
Guest allocation totals against these capacities are in the
[workload refresh](workloads.md).

**Role decision · 2026-12-11.** Lenovo is the monitoring and
disaster-recovery node: it will run the independent monitoring stack for
the Vietnam services and receive the periodic off-site backups. The
operator will rebuild this node from scratch — fresh package installation
and network configuration — before the monitoring guest and backup
receiver are created on it. Components installed during the monitoring
rollout must be re-applied from the playbooks after the rebuild; nothing
on this node is to be treated as hand-maintained. The rebuild (network
configuration from template with an automatic rollback timer, missing
packages installed) was completed on 2026-12-11 from playbook
`configure-lenovo-network`. A `monitoring-ca-01` guest was created the
same day, then destroyed again at the operator's request together with
the host-level monitoring components and the backup receiver: the node
is now an empty PVE host with no guests and no monitoring or backup
services. The playbooks and Terraform stack remain in the repo, so any
of these components can be recreated from code.
