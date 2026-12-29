# Workload inventory

See the [inventory of guest allocations](../inventory/compute.md) for a summary. The checks below have separate dates.

## Guest snapshot on 10 December 2026

**OBSERVED** on 2026-11-29 at 05:04–05:06 UTC via Proxmox API guest list/config/status/day RRD and read-only discovery inside running LXCs; status, allocation, current use and day peaks refreshed 2026-12-10 at 16:05 UTC via the same API GETs (no guest-internal discovery in the refresh). **VERIFIED** ownership scope against checked-out IaC and local Terraform state. See [storage mappings](storage.md#storage-inventory), [service dependencies](../concepts/services.md) and [drift](configuration-drift.md).

| VMID / guest | Physical host / status | Environment and purpose | vCPU / RAM GiB / root GiB | Current CPU% / RAM MiB / root used GiB | Day RRD peak CPU% / RAM MiB | IPv4 assignment |
|---|---|---|---|---|---|---|
| 100 `app-gateway-01` | Mini / running | Shared public ingress | 2 / 2 / 16 | 0.00 / 58 / 0.92 | 0.41 / 60 | static |
| 102 `ci-runner-01` | Mini / running | CI runner host. Runner registration and jobs UNKNOWN | 2 / 3 / 20 | 0.00 / 61 / 1.24 | 0.31 / 62 | DHCP |
| 103 `monitoring-01` | Mini / running | Shared metrics and dashboards | 2 / 2 / 20 | 0.00 / 180 / 2.71 | 0.74 / 258 | DHCP |
| 104 `media-music-01` | Mini / running | Media/Navidrome, DOCUMENTED purpose | 1 / 1.5 / 10 | 0.00 / 142 / 1.64 | 2.15 / 143 | DHCP configured. Live lease UNKNOWN |
| 106 `staging-01` | Mini / stopped | OpenBranch staging | 3 / 4 / 20 | — | — | DHCP |
| 107 `openbranch-restore-check` | Ryzen / stopped | Isolated restore check | 3 / 4 / 20 | — | — | No guest NIC configured |
| 108 `openbranch-prod` | Mini / running | OpenBranch production | 3 / 6 / 128 | 0.00 / 315 / 2.70 | 2.36 / 317 | DHCP |

The table is the 2026-12-10 16:05 UTC snapshot. Against the 2026-11-29 baseline, 104 changed from stopped to running and 106 from running to stopped; allocations (vCPU, RAM, root disk) are unchanged on every guest, as verified from API config. The VMID 101 and 105 retirements are recorded in [configuration drift](configuration-drift.md). Instantaneous CPU samples rounded to 0.00% at this capture, so day RRD peaks carry the sizing signal; the stopped guests 106 and 107 returned no usable day samples on 2026-12-10 (their 2026-11-29 peaks, 17.71% / 329 MiB and 7.40% / 182 MiB, remain in the earlier baseline). Earlier same-day samples on 2026-12-10 saw 104 and 108 at about 2.4% and 2.1%.

CPU is the PVE reported fraction ×100. Day peaks are maxima of retained RRD samples, which may represent interval averages. Stopped guests have no current filesystem measurement. Extra volumes and thin block usage belong to [storage inventory](storage.md). Mini guest interfaces use `eth0` on `vmbr0`, with no VLAN tags in guest configuration. DHCP reservations are UNKNOWN. No guests on Lenovo and no QEMU VMs on the three queried hosts; both were re-verified on 2026-12-10, when every guest was LXC.

**Allocation against host capacity · 2026-12-10.** Mini's six guests allocate 13 vCPU, 18,944 MiB (18.5 GiB) RAM and 218 GiB of `mini-sata` root/`/music` volume (including 104's 4 GiB `/music`) against 4 host threads, 15.50 GiB usable RAM and 218.97 GiB usable `mini-sata`: RAM allocation is 119% of usable RAM and vCPU allocation 325% of threads, while the five running guests alone allocate 14,848 MiB (14.5 GiB, 93% of usable RAM). Actual use is far below allocation (host 2.44 GiB used / 13.05 GiB available at snapshot; day peak memory used 2.47 GiB), and thin `mini-sata` usage was 19.66 GiB against 218 GiB provisioned, so reallocation headroom depends on measured peaks and allocated blocks, not virtual sizes. Gateway plus production (100 + 108) allocate 5 vCPU, 8 GiB RAM and 144 GiB root disk. Ryzen allocates 3 vCPU, 4 GiB RAM and 20 GiB `local-lvm` to the stopped 107 against 6.70 GiB usable RAM (4.71 GiB available at snapshot). Lenovo allocates nothing and had 13.63 GiB available of 15.46 GiB usable. Starting a stopped guest does not change its allocation totals above; it changes only runtime use.

## Ownership and recovery order

| VMID | Terraform config/state | Ansible scope in this repo | Recovery priority (PROPOSED) and evidence |
|---|---|---|---|
| 100 | Both | Baseline | P0 with 108. Gateway backup/restore UNKNOWN |
| 102 | Both | Baseline and Docker | No runner registered for either repo. Rebuild rehearsal pending |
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

## Resource allocation plan

**Live placement · 2026-12-23 Vietnam time.** Mini runs 100, 102, 103,
104, 108 and 111. Ryzen runs the restored CT 106 and VM 110. The original
CT 106 on Mini is stopped and kept for rollback. CT 107 is stopped on
Ryzen. Lenovo has no guests. Ryzen has 22.4 GiB of usable RAM.

CI runs on GitHub-hosted runners. The workflow in this repository uses
`ubuntu-24.04`. CT 102 is still running on Mini in the current snapshot
and is a retirement candidate. On 23 December, CT 102 had no Docker
containers, matching runner units or active runner processes. No .runner
file was found under /opt, /home, /root or /srv. GitHub reported zero self-hosted runners for both Homelab and
OpenBranch. The guest had no Docker volumes or user crontabs. The only
regular unit file directly under /etc/systemd/system was the Proxmox
certificate service. Terraform sets `ci_runner.started = true`. An offline plan with
the Mini public key changed only the started flag. Using the workstation
key instead requested a replacement. Keep the Mini key and the
`prevent_destroy` rule. On 23 December, a targeted plan refreshed over verified TLS
showed no drift and only one update, setting CT 102's started flag to
false. The template was unchanged. The operator discarded the plan
without applying it. Generate a fresh plan before stopping CT 102 and
keep the disk for rollback.

### Service map

See [Mini and Ryzen service ports](network.md#mini-and-ryzen-service-ports)
for the live listeners and SSH tunnel ports.

| Service | Node | vCPU / RAM | Storage and status |
|---|---|---|---|
| Public ingress and static sites · CT 100 | Mini | 2 / 2 GiB | 16 GiB on `mini-sata`. Caddy, Cloudflare Tunnel and static files share this guest |
| OpenBranch production · CT 108 | Mini | 3 / 6 GiB | 128 GiB on `mini-sata` for the web app, worker, PostgreSQL and originals |
| Prometheus and Grafana · CT 103 | Mini | 2 / 2 GiB | 20 GiB on `mini-sata` for the services and their data |
| Music · CT 104 | Mini | 1 / 1.5 GiB | 10 GiB root and 4 GiB `/music` on `mini-sata` |
| OpenBranch staging · CT 106 | Ryzen | 2 / 4 GiB | Running on 20 GiB of `local-lvm`. The staging database is healthy and `/blog` returned HTTP 200 |
| Other staging tests | Ryzen | Share the staging budget | Use the 860 EVO SSD for short-lived test guests and isolated test data |
| OpenCloud, Zot and Forgejo staging · VM 110 | Ryzen | 2 / 4 GiB | Running on 40 GiB of `local-lvm`. See the [platform service map](https://github.com/WillGle/homelab/blob/main/apps/platform-services/README.md#service-map) for storage, CI and production placement |
| Kanidm staging SSO · VM 110 | Ryzen | Shares VM 110 | Kanidm database on SSD. Forgejo and the separate OpenCloud SSO test use OIDC |
| OpenBranch restore check · CT 107 | Ryzen | 3 / 4 GiB | Existing 20 GiB root on `local-lvm`. Run for isolated restore checks |
| Gateway and production recovery | Ryzen | 5 / 8 GiB combined | Keep 160 GiB physically free for the combined 144 GiB guest roots and rehearsal overhead. Pause staging during the first drill |
| Independent monitoring | Lenovo | 1 / 2 GiB | 20 GiB on `local-lvm` if redeployed. Lenovo currently has no guests |
| CI builds and tests | GitHub Actions | GitHub-hosted | No homelab allocation in the target setup |
| OpenCloud production | Mini is the proposed host | Start with 2 / 2 GiB | SSD for the app and metadata. The two 500 GB disks are assigned to RAID 1 for file data |
| Zot and Forgejo production | To be decided | Size after staging tests | Keep registry blobs, Git repositories and Forgejo's database on SSD with enough room for growth and backups |
| GPU jobs | On-demand GPU node | Size after live inventory | Run only when needed. Keep outside the always-on and recovery budgets |

### Capacity limits

Including Draw, Mini's running guests have limits of 15.5 GiB and 11 vCPU.
Stopping CT 102 would reduce the limits to 12.5 GiB and 9 vCPU across
four physical cores. Adding Drive at its starting allocation would raise
the memory limit to 14.5 GiB and leave about 1 GiB for the host.
Check peak RAM and disk use before adding it.

Ryzen has a shared staging budget of 4 vCPU, 8 GiB RAM and 80 GiB of SSD.
VM 110 uses 2 vCPU, 4 GiB RAM and a 40 GiB virtual disk. With CT 106 on
Ryzen, the two guests use the full CPU and RAM budget
and 60 GiB of the 80 GiB disk budget. Track thin pool usage and keep
160 GiB physically free for recovery.

Finish the GitHub Actions CI/CD path, then verify the staging environment
on Ryzen. Promote a release or configuration revision to Mini production
only after it passes the [staging acceptance checks](https://github.com/WillGle/homelab/blob/main/apps/deployment.md).

### Future tasks by node

Start with Mini and Ryzen. Set up Lenovo later for monitoring and off-site backups.
See the [infrastructure roadmap](../roadmap.md). Use the existing staging
and recovery budgets for test runs. Size any new
always-on service after testing it with a representative workload.

| Roadmap step | Future task | Where it runs and what it needs | Before proceeding |
|---|---|---|---|
| 0 | Network and disk baseline | Run Ansible from the operator machine against Mini and Ryzen. Use the private disk identities to match each disk to its role | Review network differences and verify the 1 TB disk identity and health before mounting it |
| 1 | Scheduled OpenBranch backups and gateway recovery | Capture from Mini. Test backup reception and restores on Ryzen. Size backup retention separately from Ryzen's 160 GiB SSD recovery reserve | Verify backup age, retention, gateway credentials and a complete restore. The 1 TB USB disk is a candidate if available |
| 1 | Terraform adoption rehearsal | Run Terraform from the operator machine or hosted CI against disposable state and isolated targets. Use Ryzen's staging budget for test guests | Require a no-change plan before adopting CTs 106 and 108 |
| 2 | CI/CD, staging and rollback | Build and test on GitHub-hosted runners. Run service and infrastructure acceptance tests on Ryzen within the 4 vCPU / 8 GiB / 80 GiB staging budget. Deploy the tested revision to Mini | Verify the release and rollback on Ryzen before production promotion |
| 3 | Local recovery and network tests | Restore Mini's gateway and OpenBranch on Ryzen within the 5 vCPU / 8 GiB / 160 GiB recovery budget. Run LAN and storage tests between Mini and Ryzen | Measure cold start, disk I/O and transfer times. Check switch, power and witness options before choosing a recovery design |
| 4 | Local HA review | Mini is the production host. Ryzen is the local recovery candidate. Choose a quorum witness after testing failure scenarios | Prove N+1 capacity, quorum, fencing and recovery before committing resources to HA |
| Later · Canada | Independent monitoring and alerts | Use Lenovo's proposed 1 vCPU / 2 GiB / 20 GiB guest | Show that an outage alert and a recovery notification reach the operator |
| Later · Canada | Off-site backup | Store copies on Lenovo. Measure capacity for retention alongside monitoring | Verify transfer, retention and a restore from a stored copy to an isolated test target |
| Parallel | Grafana access, Cloudflare review and retired or failed routes | Review Cloudflare from the operator machine. Test route changes on Ryzen, then update Mini's existing gateway and monitoring guests. Test a second connector on Ryzen after the origin paths work | Verify private Grafana access and confirm OpenBranch and static sites still work externally |
| Parallel | Drive, RAID 1 and USB placement | Test Drive on Ryzen within the staging budget. Mini is the proposed production host. The two Mini 500 GB disks are candidates for file storage | Verify copies of both 500 GB filesystems and choose an independent backup location before creating the mirror |
| Parallel | Specialized compute inventory and GPU jobs | Inventory the 5600X/MI50 node when available. Use it for on-demand GPU jobs | Verify disks, GPU, power and workload performance before assigning jobs |
| After operational gates | Bare-metal install and replacement rehearsal | Build installer media and recovery records on the operator machine. Rehearse on an isolated lab system or a spare node | Verify unattended install, repeatable configuration and restore from the independent kit |

Lenovo has about 141 GiB free in `local-lvm`. The proposed monitoring
guest can use up to 20 GiB of that pool. Measure backup size and growth
before choosing a destination or retention period. On Ryzen, keep
160 GiB of SSD free for local recovery after staging and backup use.

### Drive and backup storage

Test OpenCloud on Ryzen with a small set of files. The two 500 GB USB
disks on Mini are assigned to RAID 1 for production file data. The
mirror will provide about 466 GiB before filesystem overhead. Verify
both disk identities and the backups before creating it. Keep OpenCloud
metadata, Zot blobs and Forgejo repositories on SSD. Size the production
guests before choosing their final placement.

Ryzen detected the unmounted 1 TB USB disk on 23 December. Choose between using it for
backup on Ryzen or using it for bulk files on Mini with a separate backup
target. The 160 GB USB disk remains on Mini and can hold temporary data
that is easy to recreate.

Review network and disk identity baselines first. Confirm the GitHub
Actions jobs are covered by hosted runners and review the Terraform plan
for CT 102. Rehearse recovery with separate
test data. Record placement and measured headroom after each change.
