# Infrastructure gaps and unknowns

This is the original risk register. Check [later findings](discovery-evidence.md) before treating an item as open.

Baseline 2026-11-29. Severity orders risk to present production and recovery. See [roadmap](../roadmap.md), [drift](configuration-drift.md) and [SLO assessment](../concepts/reliability.md).

## P0 · Production risks

| ID | Finding | How to verify |
|---|---|---|
| G01 | Scheduled capture, gateway/secret recovery and independent retention unproven. First production data point and isolated local restore verified | Review the scheduled receiver and notification route. Rehearse gateway restoration and independent retention, then measure full recovery time. [ADR-006](../decisions/ADR-006-protection.md) |
| G02 | 106 and 108 remain operator-owned after the provider planned replacements in a disposable rehearsal | Rehearse with a separately pinned provider candidate and require a no-change plan. [Drift report](configuration-drift.md) · [ADR-001](../decisions/ADR-001-management.md) |
| G03 | Host/guest Internet exposure, nftables effectiveness and upstream firewall UNKNOWN | Read current host/guest rules and inspect router with authorized operator. Verify intended reachability from approved source networks. Check native IPv6 exposure, tailnet ACLs and management scopes. [ADR-004](../decisions/ADR-004-network.md) |

## P1 · Recovery and infrastructure

| ID | Finding | How to verify |
|---|---|---|
| G04 | Alert delivery, availability evidence, retention, SMART scrape error and log coverage | Inspect target errors and retention. Verify outside-in baseline and missing samples. Deliver test outage and recovery signals independently. Map Ryzen/Lenovo exporter and log coverage. [ADR-006](../decisions/ADR-006-protection.md) |
| G05 | Ryzen N+1 and fencing unproven alongside Mini DHCP, version/repository skew (Mini pve-manager 9.2.2 vs 9.3.1 on Ryzen/Lenovo; kernels 7.0.2-6 vs 7.0.14-29) and unverified Ryzen link throughput (1 Gb/s observed 2026-12-10, superseding the 2026-11-29 100 Mb/s sample). The locked provider can misread a migrated guest | Observe real peak usage and cold-start overhead. Verify reservation, switch/cable link diagnostics, update sources and compatibility. Inventory candidate independent witness and simulate failures in a safe environment. Verify placement tracking in an isolated provider test. [ADR-002](../decisions/ADR-002-compute.md) |
| G06 | Canada copy authorization, standby and independent key/edge access UNKNOWN | Approve data boundary. Measure backup/install space and independent restore/failback. Confirm edge credentials independent of VN and fence its writer in a rehearsal. [ADR-006](../decisions/ADR-006-protection.md) |
| G07 | WAN capacity and sustained jitter UNKNOWN. VLAN support, DHCP reservations, switches, routers, ISP/upstream controls unverified | Inspect network equipment and address policy with operator. In a separate supervised window, use representative encrypted backup streams with bandwidth control and rate-bounded UDP samples in both directions. Compare direct and DERP and ensure no production regression. [ADR-004](../decisions/ADR-004-network.md) |
| G08 | Power feeds, UPS, wall draw, physical expansion and validated max memory UNKNOWN | Inspect cabling, power and outlets at each site, measure power under expected load, verify serviceable slots, exact-SKU vendor specs, board revisions and any needed riser. Test maintenance/power recovery in an authorized window. [ADR-002](../decisions/ADR-002-compute.md) |
| G09 | Storage growth, restore workspace, USB contents, spare disk topology and sustained IO UNKNOWN | Map device IDs privately, inspect mounts read-only, validate backup capacity, review SMART/bridge limits and measure workload IO and archive growth. [ADR-003](../decisions/ADR-003-storage.md) |
| G10 | Public Grafana login and health API verified. Cloudflare account billing and full route inventory unverified | Approve the scoped Grafana route closure, audit account billing and edge settings read-only, and rehearse the single-writer DNS cutover and failback. [ADR-005](../decisions/ADR-005-ingress.md) · [ADR-008](../decisions/ADR-008-edge-free-only.md) |

## P2 · Other workloads

| ID | Finding | How to verify |
|---|---|---|
| G11 | Specialized host availability, installed hardware and GPU lifecycle UNKNOWN | Collect host hardware, network, storage, OS, GPU board/VRAM, checkpoint/restart and wall-power measurements when the operator makes it available. Keep outside required quorum. [ADR-002](../decisions/ADR-002-compute.md) |
| G12 | Non-production backup/rebuild readiness, runner rebuild, longer history and per-guest app ownership UNKNOWN | Review source/project/runner settings, historical metrics, DHCP changes and least-privilege access. Verify restores by workload. [Workloads](workloads.md) · [Deployment](https://github.com/WillGle/homelab/blob/main/apps/deployment.md) |
