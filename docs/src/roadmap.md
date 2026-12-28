# Infrastructure roadmap

See the [Kepler rollout plan](kepler-rollout.md) for the current sequence, checks and rollback steps.

## Infrastructure priorities

Baseline 2026-11-29. Start with Mini and Ryzen in Vietnam. Set up Lenovo later for independent monitoring and off-site backups. See [unknowns and gaps](reference/gap-analysis.md) for evidence collection and [ADR catalog](decisions/index.md) for unsettled technology.

### 0 · Check the hosts and disks

Establish a reproducible baseline for Mini and Ryzen. Record host specifications, physical disk identities, storage placement and health. Review the versioned host network configuration before starting the remaining roadmap work

**Verify** — Run the network check on Mini and Ryzen and review any reported differences. Match boot and workload volumes to stable disk identifiers and record unresolved findings, including the on-demand host when reachable. [Network reconciliation](how-to/provisioning.md#reconcile-a-proxmox-node-network) · [Hardware](reference/hardware.md) · [Storage](reference/storage.md)

### 1 · Prove backup and recovery

Check automatic captures and retention. The restricted SSH key and email tests passed. Rehearse gateway recovery. Keep guest adoption gated until it passes a no-change rehearsal

**Verify** — Daily checked point with independent retention, measured app+gateway recovery and approved state cutover. The first production capture, Ryzen copy, and a local cold-cache image restore are verified. [Protection](decisions/ADR-006-protection.md) · [State migration](how-to/terraform-migration.md)

### 2 · Test the release process

Complete GitHub-hosted CI/CD and establish Ryzen as the staging environment. Verify application and infrastructure changes there before promoting them to Mini.

**Verify** — Staging acceptance and rollback evidence for the exact artifact or revision before production promotion. [Deployment](how-to/deployment.md)

### 3 · Measure spare capacity

Prepare local recovery capacity and physical/network evidence. Address G05 and G07–G09 before selecting storage or voting

**Verify** — Verified stable LAN and link constraints, measured capacity including restart overhead, current storage topology and isolated local recovery. Combined node/witness/partition failure cases planned. [Compute](decisions/ADR-002-compute.md) · [Storage](decisions/ADR-003-storage.md) · [Networking](decisions/ADR-004-network.md)

### 4 · Reassess high availability

Reassess local HA on Mini and Ryzen

**Verify** — Verify N+1 capacity, fencing, quorum and recovery. Collect end-to-end availability data before making an SLO claim. [Reliability](concepts/reliability.md)

### Later · Set up monitoring and backups in Canada

Set up independent monitoring and off-site backups on Lenovo

**Verify** — Test outage and recovery alerts. Verify backup transfer, retention and a restore from a stored copy. [Observability](concepts/observability.md) · [Protection](decisions/ADR-006-protection.md)

### Parallel · Check the GPU host

Inventory specialized compute when available (G11)

**Verify** — Verified lifecycle, power and workload performance without a quorum dependency. [Compute](decisions/ADR-002-compute.md)

### Parallel · Review Cloudflare access

Public Grafana now returns 404. Complete authenticated Cloudflare inventory and operator billing review. Resolve the retired Home Assistant and failed media routes before testing a replica

**Verify** — Private Grafana access, verified public closure and unchanged OpenBranch/static reachability. Authenticated inventory, sanitized billing evidence and a zero-change edge adoption rehearsal. [Ingress](decisions/ADR-005-ingress.md) · [Free-only policy](decisions/ADR-008-edge-free-only.md)

### After operational gates · Rehearse hardware replacement

Native hardware provisioning, replacement and independent kit

**Verify** — Verify isolated installation and idempotence, then rehearse enrollment, replacement and reconstruction before production use. [Provisioning](how-to/provisioning.md#provision-one-bare-metal-candidate) · [Kit](how-to/recovery.md#independent-bootstrap-kit)

The [resource allocation plan](reference/workloads.md#resource-allocation-plan)
records the target guest placement and recovery headroom after Ryzen's
memory upgrade. See [future tasks by node](reference/workloads.md#future-tasks-by-node)
for where each roadmap task runs and what capacity it needs.

## Mini and Ryzen setup checklist

The checklist began on 11 December 2026 at 19:19 Vietnam time. Individual rows include later updates.

| Area | Current state | Setup still needed |
|---|---|---|
| Host network | SSH, Tailscale and Proxmox are up on both hosts. The Ansible dry-run passed and reported interface file formatting differences | Review those differences and keep the private network inputs with the recovery records |
| Storage | Mini sees two 500 GB USB disks and one 160 GB USB disk, all unmounted. All 40 files from the 500 GB disks were copied and checked with SHA-256. Ryzen detected the unmounted 1 TB disk on 23 December | Set up RAID 1 on the two 500 GB disks for OpenCloud file data. Confirm disk identities and backup access before formatting. Verify the 1 TB disk identity and health before assigning it |
| Local backup | Ryzen captures OpenBranch daily with a systemd timer. The first successful capture passed an isolated restore | Test the gateway restore and independent retention |
| Ryzen monitoring and CVEs | Prometheus and Alertmanager are active. Zot uses Trivy. The operator received Alertmanager and dead-man emails, including the Zot stale-scan alert | Verify startup after reboot. Fix Ryzen's public probes, which currently require IPv6 and fail because Ryzen has no working IPv6 route to the target |
| Staging | Ryzen VM 110 runs OpenCloud, Zot, Forgejo and Kanidm. Forgejo and the separate OpenCloud SSO instance passed browser sign-in. OpenBranch staging CT 106 runs on Ryzen at 2 vCPU, 4 GiB RAM and 20 GiB SSD. Its database is healthy and `/blog` returned HTTP 200 | Set the CI/CD endpoint and verify deployment and rollback. Keep the original Mini CT stopped during the rollback window |
| CI/CD | The Forgejo mirror test passed on a separate branch. OpenBranch has [release and deploy workflows](how-to/deployment.md#current-workflows). Database tests failed before release | Fix integration tests, automate sync to the intended branch, choose a private deploy path and enforce administrator approval for production. Verify rollback on Ryzen and review a Terraform plan to stop CT 102 without deleting its disk |

Keep Mini and Ryzen separate for staging and production. Review Proxmox
version compatibility, fencing and quorum when planning local HA.

See [security remediation](security/remediation.md) for verified changes and open fixes.
