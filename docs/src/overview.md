# Kepler — Private Cloud

For the latest OpenBranch backup and the [phased rollout](kepler-rollout.md), see the December recovery record.

Kepler uses Proxmox hosts in Vietnam and Canada.
Vietnam runs production. The Canadian host had no guests at the last check.

## Planned workspace

The servers will run development tools and store your files. A laptop, tablet or
desktop will act as a thin client. Connect over SSH or a remote desktop to
resume work from another device. Keep host administration separate from
workspace access.

See the [proposed design](concepts/diagrams/personal-cloud.svg),
[physical network](concepts/diagrams/personal-cloud-network-physical.svg)
and [planned traffic flows](concepts/diagrams/personal-cloud-network-flows.svg).

## Operations

Use the [service catalog](inventory/services.md) to find a workload.
Existing paths, service IDs and environment variables still use `plank`.
Keep those names when running commands.

Use the Proxmox web UI to inspect and operate the hosts. Terraform creates
managed guests. Ansible configures guests and checks hosts.
See [platform diagrams](concepts/platform.md) and
[ownership and automation](concepts/management.md).

## Infrastructure baseline · 2026-12-23

| Node | Hardware | Current use | Planned role |
|---|---|---|---|
| `pve-mini` · Vietnam | Core i5-6500T, 4 cores, 16 GB DDR4, NVMe boot and SATA SSD guest storage | Production and gateway, monitoring, media, Draw in CT 111 and the running CT 102. The original CT 106 is stopped and kept for rollback | Production |
| `pve-hp-ryzen` · Vietnam | Ryzen 5 PRO 2400GE, 4 cores / 8 threads, 24 GB DDR4, Samsung 860 EVO 500 GB | CT 106 runs OpenBranch staging. VM 110 runs OpenCloud, Zot, Forgejo and Kanidm. CT 107 is stopped | Staging and isolated recovery |
| `pve-lenovo-m920q` · Canada | Core i5-8500T, 6 cores, 16 GB DDR4, 256 GB SATA SSD | Proxmox host with no guests | Independent monitoring and off-site backups, planned for later |
| `compute-vn-5600x` · Vietnam | Ryzen 5 5600X, 16 GB RAM and Instinct MI50 32 GB, operator-documented | Live status and disk inventory unverified | On-demand GPU workloads |

All three Proxmox hosts responded over SSH. Mini has two 500 GB USB disks
and one 160 GB USB disk attached. Ryzen detected the 1 TB USB disk on 23 December. It remains unmounted. The two 500 GB disks
are assigned to OpenCloud file storage in RAID 1. The array is still
pending.
See [hardware](reference/hardware.md), [storage](reference/storage.md)
and [hypervisors](reference/hypervisors.md).

CI runs on GitHub-hosted runners. The plan is to test application and
infrastructure changes on Ryzen before deploying them to Mini.
See the [resource allocation plan](reference/workloads.md#resource-allocation-plan),
[deployment procedure](how-to/deployment.md) and [roadmap](roadmap.md).

See [Mini and Ryzen service ports](reference/network.md#mini-and-ryzen-service-ports)
for the running services, their ports and how to reach them.

## What is ready and what is pending

The application tests below date from 11 December. Guest placement and disk presence were checked again on 23 December.

| Area | Done | Pending |
|---|---|---|
| Network | Ansible defines the Mini and Ryzen network setup. Both passed the dry-run | Apply file formatting changes during a maintenance window if needed |
| Staging | VM 110 runs with 2 vCPU, 4 GiB RAM and a 40 GiB SSD disk. OpenCloud and Forgejo passed basic file and Git tests. Zot passed an OCI push and pull test | OpenBranch staging now runs on Ryzen. Set up the private CI/CD deployment path and plan production placement for the other services |
| Sign-in | Browser sign-in through Kanidm passed for Forgejo and the separate OpenCloud SSO instance. Zot uses its own registry credential | Choose a production identity hostname and test backup and recovery for Kanidm |
| CI | A single Forgejo test branch was synced to GitHub. Its hosted smoke workflow passed. The main branch stayed at the same commit | Automate branch-scoped sync, set up private deploy access, and enforce administrator approval before production deployment |
| CVE alerts | Zot uses Trivy. Prometheus receives scan results. The operator received the stale-scan alert by email | Verify delivery for a live Critical CVE and confirm Watchman comes back after reboot |
| Storage and backup | All 40 files from the two 500 GB disks were copied and checked with SHA-256. The source disks remain unmounted | Create RAID 1 after confirming disk identities and backup access. The daily Ryzen capture passed an isolated restore. Test gateway recovery and retention |

The [platform services guide](https://github.com/WillGle/homelab/blob/main/apps/platform-services/README.md)
records access, test results and the staging setup. The [roadmap](roadmap.md#mini-and-ryzen-setup-checklist)
tracks the remaining work. Lenovo is scheduled for later.

- [First local checks](getting-started/setup.md)
- [Discover a site](how-to/discovery.md)
- [Reconcile Terraform state and configuration](how-to/terraform-migration.md)
- [Release or recover an application](how-to/deployment.md)
- [Architecture decisions](decisions/index.md)
