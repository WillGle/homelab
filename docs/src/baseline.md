# Infrastructure baseline · 2026-12-23

## `pve-mini` · Vietnam

Core i5-6500T, 4 cores, 16 GB DDR4, NVMe boot and SATA SSD guest storage

- **At the check** — Production and gateway, monitoring, media, Draw in CT 111 and the running CT 102. The original CT 106 is stopped and kept for rollback
- **Planned role** — Production

## `pve-hp-ryzen` · Vietnam

Ryzen 5 PRO 2400GE, 4 cores / 8 threads, 24 GB DDR4, Samsung 860 EVO 500 GB

- **At the check** — CT 106 runs OpenBranch staging. VM 110 runs OpenCloud, Zot, Forgejo and Kanidm. CT 107 is stopped
- **Planned role** — Staging and isolated recovery

## `pve-lenovo-m920q` · Canada

Core i5-8500T, 6 cores, 16 GB DDR4, 256 GB SATA SSD

- **At the check** — Proxmox host with no guests
- **Planned role** — Independent monitoring and off-site backups, planned for later

## `compute-vn-5600x` · Vietnam

Ryzen 5 5600X, 16 GB RAM and Instinct MI50 32 GB, operator-documented

- **At the check** — Live status and disk inventory unverified
- **Planned role** — On-demand GPU workloads

## Disk checks and deployment plans

All three Proxmox hosts responded over SSH. Mini has two 500 GB USB disks
and one 160 GB USB disk attached. Ryzen detected the 1 TB USB disk on 23 December. It remains unmounted. The two 500 GB disks
are assigned to OpenCloud file storage in RAID 1. The array is still
pending.
See [hardware](reference/hardware.md), [storage](reference/storage.md)
and [hypervisors](reference/hypervisors.md).

CI runs on GitHub-hosted runners. The plan is to test application and
infrastructure changes on Ryzen before deploying them to Mini.
See the [resource allocation plan](reference/workloads.md#resource-allocation-plan),
[deployment procedure](https://github.com/WillGle/homelab/blob/main/apps/deployment.md) and [roadmap](roadmap.md).

See [Mini and Ryzen service ports](reference/network.md#mini-and-ryzen-service-ports)
for the running services, their ports and how to reach them.

## What is ready and what is pending

The application tests below date from 11 December. Guest placement and disk presence were checked again on 23 December.

### Network

- **Done** — Ansible defines the Mini and Ryzen network setup. Both passed the dry-run
- **Pending** — Apply file formatting changes during a maintenance window if needed

### Staging

- **Done** — VM 110 runs with 2 vCPU, 4 GiB RAM and a 40 GiB SSD disk. OpenCloud and Forgejo passed basic file and Git tests. Zot passed an OCI push and pull test
- **Pending** — OpenBranch staging now runs on Ryzen. Set up the private CI/CD deployment path and plan production placement for the other services

### Sign-in

- **Done** — Browser sign-in through Kanidm passed for Forgejo and the separate OpenCloud SSO instance. Zot uses its own registry credential
- **Pending** — Choose a production identity hostname and test backup and recovery for Kanidm

### CI

- **Done** — A single Forgejo test branch was synced to GitHub. Its hosted smoke workflow passed. The main branch stayed at the same commit
- **Pending** — Automate branch-scoped sync, set up private deploy access, and enforce administrator approval before production deployment

### CVE alerts

- **Done** — Zot uses Trivy. Prometheus receives scan results. The operator received the stale-scan alert by email
- **Pending** — Verify delivery for a live Critical CVE and confirm Watchman comes back after reboot

### Storage and backup

- **Done** — All 40 files from the two 500 GB disks were copied and checked with SHA-256. The source disks remain unmounted
- **Pending** — Create RAID 1 after confirming disk identities and backup access. The daily Ryzen capture passed an isolated restore. Test gateway recovery and retention

The [platform services guide](https://github.com/WillGle/homelab/blob/main/apps/platform-services/README.md)
records access, test results and the staging setup. The [roadmap](roadmap.md#mini-and-ryzen-setup-checklist)
tracks the remaining work. Lenovo is scheduled for later.
