# Kepler — Private Cloud

Kepler is a small private cloud built on Proxmox VE hosts in Vietnam and
Canada. Vietnam runs the always-on production and shared infrastructure.
Canada is an independently administered site intended for monitoring and
off-site recovery. The Canadian host has no guests at the last check.

## Planned workspace

The hosts provide compute, storage and private network access for
development workspaces and long-running workloads. A laptop, tablet or
desktop acts as a thin client. Connect over SSH or a remote desktop to
resume work from another device. Keep host administration separate from
workspace access.

See the [proposed design](concepts/diagrams/personal-cloud.svg),
[physical network](concepts/diagrams/personal-cloud-network-physical.svg)
and [planned traffic flows](concepts/diagrams/personal-cloud-network-flows.svg).

## Operations

Use the [guest inventory](inventory/compute.md) to find a workload.
Existing paths, service IDs and environment variables still use `plank`.
Keep those names when running commands.

Use the Proxmox web UI to inspect and operate the hosts. Terraform creates
managed guests. Ansible configures guests and checks hosts.
See [platform diagrams](concepts/platform.md) and
[ownership and automation](concepts/management.md).

## Infrastructure baseline · 2026-12-23

| Node | Hardware | Current use | Planned role |
|---|---|---|---|
| `pve-mini` · Vietnam | Core i5-6500T, 4 cores, 16 GB DDR4, NVMe boot and SATA SSD guest storage | Shared ingress, CI runner, monitoring, auxiliary workloads and production. A rollback guest is retained stopped | Production and shared ingress |
| `pve-hp-ryzen` · Vietnam | Ryzen 5 PRO 2400GE, 4 cores / 8 threads, 24 GB DDR4, Samsung 860 EVO 500 GB | Staging workload, platform staging VM and a stopped isolated restore guest | Staging and isolated recovery |
| `pve-lenovo-m920q` · Canada | Core i5-8500T, 6 cores, 16 GB DDR4, 256 GB SATA SSD | Proxmox host with no guests | Independent monitoring and off-site backups, planned for later |
| `compute-vn-5600x` · Vietnam | Ryzen 5 5600X, 16 GB RAM and Instinct MI50 32 GB, operator-documented | Live status and disk inventory unverified | On-demand GPU workloads |

All three Proxmox hosts responded over SSH. Mini has two 500 GB USB disks
and one 160 GB USB disk attached. Ryzen detected the 1 TB USB disk on
23 December. It remains unmounted. The two 500 GB disks on Mini are
assigned to a planned RAID 1 file-storage array. The array is still
pending. See [hardware](reference/hardware.md), [storage](reference/storage.md)
and [hypervisors](reference/hypervisors.md).

CI runs on GitHub-hosted runners. The plan is to test workload and
infrastructure changes on Ryzen before deploying them to Mini.
See the [resource allocation plan](reference/workloads.md#resource-allocation-plan)
and [roadmap](roadmap.md).

See [Mini and Ryzen service ports](reference/network.md#mini-and-ryzen-service-ports)
for observed infrastructure listeners and how to reach them.

## What is ready and what is pending

Guest placement and disk presence were checked again on 23 December.

| Area | Done | Pending |
|---|---|---|
| Network | Ansible defines the Mini and Ryzen network setup. Both nodes passed the dry-run | Apply reported file-format differences during a maintenance window if needed |
| Staging | Ryzen runs a staging guest and a platform staging VM. Shared storage and guest tests passed on Ryzen | Keep staging and production separate, verify the CI/CD path and plan production placement for additional workloads |
| Monitoring | Prometheus and Alertmanager run on Ryzen; Mini runs shared monitoring services. Alert email delivery has been observed | Close public monitoring exposure, fix public probe routing and verify independent monitoring on Lenovo |
| CI | Hosted CI workflows run offline checks. A separate branch sync and smoke workflow passed | Finish private deployment access and require administrator approval before production changes |
| Storage and backup | Existing USB files have verified copies. Ryzen captures production data daily and has passed an isolated local restore | Verify disk identities and backup access before creating RAID 1. Test gateway recovery, off-site retention and an encrypted copy in Canada |
| Edge | Public DNS, TLS and ingress paths are documented. Private management paths exist over Tailscale | Complete Cloudflare account inventory, verify private-only management access and resolve stale routes |

The [roadmap](roadmap.md#mini-and-ryzen-setup-checklist) tracks the
remaining work. Lenovo is scheduled for later.

- [First local checks](getting-started/setup.md)
- [Discover a site](how-to/discovery.md)
- [Reconcile Terraform state and configuration](how-to/terraform-migration.md)
- [Recover production](how-to/recovery.md)
- [Architecture decisions](decisions/index.md)
