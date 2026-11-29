# Workload inventory

**Purpose and scope.** Owns guest identity, runtime allocation, observed use, environment, placement and operational ownership. **OBSERVED** on 2026-11-29 at 05:04–05:06 UTC via Proxmox API guest list/config/status/day RRD and read-only discovery inside running LXCs. **VERIFIED** ownership scope against checked-out IaC and local Terraform state. See [storage mappings](storage.md#storage-inventory), [service dependencies](../concepts/services.md) and [drift](configuration-drift.md).

| VMID / guest | Physical host / status | Environment and purpose | vCPU / RAM GiB / root GiB | Current CPU% / RAM MiB / root used GiB | Day RRD peak CPU% / RAM MiB | IPv4 assignment |
|---|---|---|---|---|---|---|
| 100 `app-gateway-01` | Mini / running | Shared public ingress | 2 / 2 / 16 | 0.12 / 60 / 0.92 | 0.47 / 69 | static |
| 102 `ci-runner-01` | Mini / running | CI runner host. Runner registration and jobs UNKNOWN | 2 / 3 / 20 | 0.04 / 62 / 1.24 | 0.29 / 62 | DHCP |
| 103 `monitoring-01` | Mini / running | Shared metrics and dashboards | 2 / 2 / 20 | 0.12 / 184 / 2.84 | 0.59 / 266 | DHCP |
| 104 `media-music-01` | Mini / stopped | Media/Navidrome, DOCUMENTED purpose | 1 / 1.5 / 10 | — | — | DHCP configured. Live lease UNKNOWN |
| 106 `staging-01` | Mini / running | OpenBranch staging | 3 / 4 / 20 | 2.45 / 235 / 2.68 | 17.71 / 329 | DHCP |
| 107 `openbranch-restore-check` | Ryzen / stopped | Isolated restore check | 3 / 4 / 20 | — | 7.40 / 182 | No guest NIC configured |
| 108 `openbranch-prod` | Mini / running | OpenBranch production | 3 / 6 / 128 | 2.11 / 365 / 2.68 | 14.17 / 371 | DHCP |

Guest counts and running/stopped status were reobserved at 12:50 UTC through Ansible. The VMID 101 and 105 retirements are recorded in [configuration drift](configuration-drift.md). The table retains the 05:04–05:06 UTC utilization sample for comparison.

CPU is the PVE reported fraction ×100. Day peaks are maxima of retained RRD samples, which may represent interval averages. Stopped guests have no current filesystem measurement. Extra volumes and thin block usage belong to [storage inventory](storage.md). Mini guest interfaces use `eth0` on `vmbr0`, with no VLAN tags in guest configuration. DHCP reservations are UNKNOWN. No guests on Lenovo and no QEMU VMs on the three queried hosts.

| VMID | Terraform config/state | Ansible scope in this repo | Recovery priority (PROPOSED) and evidence |
|---|---|---|---|
| 100 | Both | Baseline | P0 with 108. Gateway backup/restore UNKNOWN |
| 102 | Both | Baseline and Docker | P2, runner registration/rebuild rehearsal UNKNOWN |
| 103 | Both | Baseline and Docker | P1, local monitoring and retention/restore UNKNOWN |
| 104 | Both | Baseline and Docker | P2, media-volume restore UNKNOWN |
| 106 | Operator-owned, adoption rehearsal failed | Operator runtime with OpenBranch release ownership | P2, historical staging archive checksum verified on Ryzen |
| 107 | Neither | Absent | Recovery evidence, no live service. See [backup history](../concepts/backup-and-dr.md) |
| 108 | Operator-owned, adoption rehearsal failed | Read-only production backup play. Operator runtime with OpenBranch release ownership | P0 with 100. Current PostgreSQL, originals and ingress configuration captured and checked |

The 14:03 UTC inspection confirmed both 106 and 108 are unprivileged Debian
containers with 3 vCPU, 512 MiB swap, nesting, keyctl, one DHCP NIC on vmbr0
and no additional PVE mounts. Each runs a separate Docker Compose project
with web, worker, a healthy PostgreSQL 16 container and separate database and
originals volumes. The running image identities matched across environments.
See the [application boundary](https://github.com/WillGle/homelab/blob/main/apps/openbranch/README.md)
and [adoption rehearsal](../how-to/terraform-migration.md#openbranch-adoption-rehearsal).

No guest has active Proxmox HA. Individual HA eligibility is UNKNOWN pending the [compute gates](../concepts/compute.md#ha-and-quorum-topology). Specialized-node guest and workload inventory are UNKNOWN.
