# Discovery evidence

The 2026-11-29 baseline was collected at 05:04–05:15 UTC. A second Ansible
collection began at 12:50:13–12:50:15 UTC on all three always-on nodes.
A final run through the repository entrypoint collected both sites again at
12:58:47–12:59:32 UTC. The [discovery runbook](../how-to/discovery.md) records commands and source
boundaries. Raw observations stay in the operator's private capture directory.

| Label | Meaning |
| --- | --- |
| **OBSERVED** | A timestamped command, API response or probe recorded the value |
| **VERIFIED** | Independent sources or a repeat observation corroborate the scoped claim |
| **DOCUMENTED** | An operator statement or prior document records the claim |
| **INFERRED** | An interpretation with incomplete corroboration |
| **PROPOSED** | A candidate or future state, pending approval and deployment |
| **UNKNOWN** | Evidence is missing, inaccessible or inconclusive |

| Evidence | Authority and result |
| --- | --- |
| Host identity, CPU, DIMM and PCI | [Hardware](hardware.md). Ansible collected DMI, CPU and PCI enumeration on all three |
| PVE version, cluster, HA, jobs and consumption | [Hypervisors](hypervisors.md). SSH and local API corroborated the baseline topology and empty job lists |
| Disk layout, health and datastore | [Storage](storage.md). SMART passes were reobserved for recognized disks. The Lenovo USB bridge rejected SMART |
| Link speed, routes, bridge, firewall and overlay | [Network](network.md). Site routes and speeds were reobserved with six Tailscale and two LAN direction checks |
| Guest list, config, allocation, status and day RRD | [Workloads](workloads.md). Ansible's local API GETs returned eight Mini guests, one Ryzen guest and none on Lenovo |
| External OpenBranch | The controller resolved the public name and verified TLS. The homepage returned HTTP 200 and `/api/health` returned 404. This establishes public reachability only. Authenticated journeys, database/originals health and release digest remain unverified |
| Lifecycle and configuration ownership | [Drift report](configuration-drift.md) and [Terraform comparison](../how-to/terraform-migration.md). Managed VMIDs and plan behavior verified with state serial 46 |
| On-demand compute | [Canonical inventory](https://github.com/WillGle/homelab/blob/main/infra/inventory/hosts.yml) carries operator-documented CPU and GPU. Live hardware, placement details and availability remain **UNKNOWN** |

These captures establish point-in-time state. Sustained headroom, upstream
filtering, off-site recovery, application release revisions and service SLO
results require additional evidence. See [remaining gaps](gap-analysis.md).
