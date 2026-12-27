# Discovery evidence

## 23 December 2026

Read-only Ansible discovery passed on all three hosts. The catalog matched all ten guest allocations. The two CT 106 instances are on different hosts. Mini and Ryzen passed the network identity check. Ryzen detected its unmounted 1 TB USB disk. Keep raw logs private.

## Earlier checks

The 2026-11-29 baseline was collected at 05:04–05:15 UTC. A second Ansible
collection began at 12:50:13–12:50:15 UTC on all three always-on nodes.
A final run through the repository entrypoint collected both sites again at
12:58:47–12:59:32 UTC. The [discovery runbook](../how-to/discovery.md) records commands and source
boundaries. Raw observations stay in the operator's private capture directory.
A read-only refresh on 2026-12-10 at 16:02–16:06 UTC (`check-access` on both
sites, API GETs, `pvesm`/`lsblk`/`blkid`/`findmnt`/`/etc/fstab`, host day
RRD, `ethtool nic0` and the Canada public probe) supersedes the version,
status, link-speed and capacity cells in the linked inventories for
reallocation planning; dated 2026-11-29 statements below remain as the
baseline record.

On 2026-12-11 at 06:54 Vietnam time, read-only SSH checks recorded
Proxmox versions, RAM, guest status, bridge state, disks and datastores.
Ryzen now has 24 GB installed and runs kernel 7.0.14-32-pve. Lenovo runs
the same kernel and has no guests. Mini still has the stopped CT 106
staging guest. The checks found no 1 TB USB disk on any host.
See the [current overview](../overview.md)
and the detailed inventories below.

## How to read the status labels

| Label | Meaning |
| --- | --- |
| **OBSERVED** | A timestamped command, API response or probe recorded the value |
| **VERIFIED** | Independent sources or a repeat observation corroborate the scoped claim |
| **DOCUMENTED** | An operator statement or prior document records the claim |
| **INFERRED** | An interpretation with incomplete corroboration |
| **PROPOSED** | A candidate or future state, pending approval and deployment |
| **UNKNOWN** | Evidence is missing, inaccessible or inconclusive |

## Evidence by topic

| Evidence | Authority and result |
| --- | --- |
| Host identity, CPU, DIMM and PCI | [Hardware](hardware.md). Ansible collected DMI, CPU and PCI enumeration on all three |
| PVE version, cluster, HA, jobs and consumption | [Hypervisors](hypervisors.md). SSH and local API corroborated the baseline topology and empty job lists. 2026-12-10: Ryzen and Lenovo run pve-manager 9.3.1, Mini remains 9.2.2; standalone/standalone/`glework` topology, watchdog standby and empty job/pool lists re-verified |
| Disk layout, health and datastore | [Storage](storage.md). SMART passes were reobserved for recognized disks. The Lenovo USB bridge rejected SMART. 2026-12-10: three former archive members enumerated unmounted on Mini with fstab UUIDs matching; Mini's former `backup-1tb` filesystem (UUID `973e496b…`) observed unmounted on Ryzen; Lenovo USB media not enumerated; capacities refreshed |
| Link speed, routes, bridge, firewall and overlay | [Network](network.md). Site routes and speeds were reobserved with six Tailscale and two LAN direction checks. 2026-12-10: Ryzen `nic0` negotiates 1 Gb/s full-duplex, superseding the 2026-11-29 100 Mb/s sample; sustained throughput unverified |
| Guest list, config, allocation, status and day RRD | [Workloads](workloads.md). Ansible's local API GETs returned eight Mini guests, one Ryzen guest and none on Lenovo at 05:04 UTC on 2026-11-29 (101 and 105 were retired later that day). 2026-12-10: six Mini guests (100, 102, 103, 104, 106, 108), one Ryzen guest (107) and none on Lenovo, all LXC; 104 running and 106 stopped (swapped against baseline); allocations unchanged |
| External OpenBranch | The controller resolved the public name and verified TLS. The homepage returned HTTP 200 and `/api/health` returned 404. This establishes public reachability only. Authenticated journeys, database/originals health and release digest remain unverified. The 2026-12-10 Canada probe again returned HTTP 200 with TLS verified (`good=true`, DYNAMIC, 0.70 s) |
| Lifecycle and configuration ownership | [Drift report](configuration-drift.md) and [Terraform comparison](../how-to/terraform-migration.md). Managed VMIDs and plan behavior verified with state serial 46 |
| On-demand compute | [Canonical inventory](https://github.com/WillGle/homelab/blob/main/infra/inventory/hosts.yml) carries operator-documented CPU (Ryzen 5 5600X), RAM (16 GB) and GPU (AMD Radeon Instinct MI50 32 GB; inventory updated 2026-12-10, replacing the earlier RTX 2060 documentation). Live hardware, placement details and availability remain **UNKNOWN** |

These captures establish point-in-time state. Sustained headroom, upstream
filtering, off-site recovery, application release revisions and service SLO
results require additional evidence. See [remaining gaps](gap-analysis.md).
