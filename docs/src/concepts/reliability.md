# Reliability and production SLO

**Purpose and scope.** Owns the availability model, failure scenarios and
RTO/RPO assessment. **PROPOSED** production SLO measurement and recovery
expectations, informed by the 2026-11-29 [live inventory](../overview.md).
See [backup objectives](backup-and-dr.md),
[quorum boundaries](compute.md#ha-and-quorum-topology) and
[recovery steps](../how-to/recovery.md).

| Layer | Current finding | Verification needed |
|---|---|---|
| Site availability | Vietnam serves active production. Canada is independently administered with a separate uplink. Power and UPS boundaries are UNKNOWN | Verify actual power, upstream control and isolated site operation |
| Host availability | The only observed connector, Caddy, the SSH relay and production CT 108 share Mini | Rehearse host loss with a powered and adequately sized survivor |
| Compute availability | No HA service group. The proposed local survivor lacks configured memory headroom | Measure N+1 with ingress, workload, database and recovery overhead and verify fencing under partitions |
| Storage availability | Production persists on a single SATA SSD. There is no native storage replication on current pools | Prove disk failure recovery and bound growth, replica lag and thin-pool pressure |
| Network availability | VN LAN/router, site Internet and overlay/relay are distinct dependencies. Canada native IPv6 reachability was sampled | Measure path availability, edge reachability and dependencies under interruption |
| Service availability | Web, background processing, PostgreSQL and data files share one production guest. Ingress and reverse forwarding are required | Check representative read and write journeys, background progress and deployment downtime |
| End-to-end availability | Canada verified four bounded public reads | Run independent probes continuously and validate authenticated and stateful journeys |
| Data durability | A current 14:08 UTC point and verified Ryzen copy exist | Schedule and monitor fresh capture. Rehearse ingress restoration and independent retention |
| DR readiness | Isolated local rehearsal is documented. Site restoration and failback verification UNKNOWN | Prove Canada restore, independent traffic switch, single writer and return path |

The target is **99.9% end-to-end production availability**. Proposed SLI is good external service minutes divided by eligible minutes over a rolling 30-day window. A good minute requires verified HTTPS and the expected read response, with a separate authenticated data-path/readiness journey before asserting full service availability. Count deployment interruption. Track missing samples independently and require sufficient coverage before reporting achievement. A 30-day period allows **43m12s** of downtime at 99.9%. An eight-hour restore target supports disaster recovery but cannot by itself meet that window's availability budget.

**PARTIAL · 2026-11-29 read series.** Three sampled intervals from 14:13:27 to
14:15:33 UTC were good, with zero bad samples in that series. Latencies were
665, 701 and 323 ms. A preceding probe execution failed before issuing an
HTTP request and represents a measurement gap. Unsampled time remains a
coverage gap. Continuous 30-day coverage, incident duration and authenticated
transactions remain unmeasured.

At 14:48:08 UTC a separate Canada probe returned the expected response
marker with HTTP 200, valid TLS and Cloudflare cache status `DYNAMIC` in
698 ms. The production point's nine artifacts and ten database-to-data
references passed verification at 14:47 UTC. The point was 39 minutes old.

The [Free-only edge policy](../decisions/ADR-008-edge-free-only.md) keeps
edge compute and infrastructure email outside the production request path.
A watchdog failure or quota exhaustion can remove a secondary signal while
Canada remains the primary observer. Production continues to depend on
Cloudflare DNS, TLS and Tunnel. Treat that shared edge as a failure domain
for both sites.

## Ingress failure domains

**VERIFIED** links show the observed request path. **PROPOSED** dotted
links show the free replica and controlled site recovery after prerequisite
checks. Account-wide connector placement is **UNKNOWN**.

```mermaid
flowchart LR
    CF["Cloudflare edge · shared dependency"] --> CT
    subgraph VN["Vietnam · shared LAN and uplink"]
        subgraph M["Mini · common host failure domain"]
            CT["One observed connector<br/>Four active sessions"] --> C["Caddy and SSH relay · 100"]
            C --> P["Single active production origin · 108"]
        end
        subgraph R["Ryzen · PROPOSED"]
            CT2["Same Tunnel replica"] -.-> C2["Caddy with verified private origin path"]
        end
        C2 -.->|"Same writer"| P
    end
    CF -.->|"Same Tunnel replica after isolated tests"| CT2
    CF -.->|"Approved and fenced DNS switch"| CA["Separate Canada Tunnel and restored origin · PROPOSED"]
```

Four edge sessions on one connector protect against some edge transport
failures. A second connector can cover connector process or guest loss
when each configured hostname has a working origin on both replicas.
That path still depends on the shared VN router, uplink and active writer.
Test connector loss and distinguish it from an HTTP origin failure, which
requires its own readiness and recovery checks.

Geographic recovery uses an approved DNS record change after Canada
readiness and single-writer fencing are verified. Count detection, operator
response, fencing, promotion, DNS and edge convergence, and external
validation toward service downtime. The 43m12s monthly error budget can
be consumed by one manual recovery. Measure the full sequence before
crediting it toward the SLO.

## Failure scenario matrix

**Targets and status.** Each row is a proposed response. “Unknown” means expected elapsed recovery or loss is unmeasured. “Backup age” means the latest consistent usable point, whose actual age is UNKNOWN. The workload backup objectives remain those linked above. Automatic perception or restart listed as a candidate requires verification before credit.

| Failure | Production impact | Detection | Recovery / mode | Required dependencies | Expected RTO / RPO | Verification and residual risk |
|---|---|---|---|---|---|---|
| Single physical host | Mini loss removes ingress, monitoring and workloads. Ryzen loss removes local fallback. Lenovo loss removes candidate DR | External HTTPS, PVE and host checks | Restore ingress and workload on sized survivor, manual. Local HA conditional | Survivor, archive or replica, credentials, ingress | Unknown / backup age or measured lag | Local historical isolated restore only. Shared VN infrastructure and Ryzen capacity constrain recovery |
| Physical disk | Mini SATA removes guest roots. NVMe removes host boot and shared data volume | SMART, pool alerts, missing volumes | Replace and restore, manual | Compatible disk, intact archived state, restore space | Unknown / backup age | SMART sampled only, no destructive drill. Ryzen's archive and restore share one SSD |
| Ingress | Public route fails while workload may run | External versus local health | Rebuild connector, Caddy and reverse path, manual. Service restart policy unverified | Credentials, route/DNS, working private origin | Unknown / zero data loss expected if origin intact | Current path checked. Connector redundancy and replacement untested |
| Workload | Request or job failures | Workload readiness and background progress | Restart or roll back an approved artifact, manual initially | Known digest, compatible database/schema, rollback evidence | Unknown / zero expected only if data untouched | HTTP reachability only. Queue replay and restart behavior unknown |
| Database | Read/write outage or corruption | Database health, workload failure and integrity check | Recover same instance or restore consistent database and data, manual | Healthy disk or archive, matching workload/schema | Site RTO unknown / backup age if restore needed | Current point restored on the operator workstation. Rebuilt service served a database-backed page and the isolated database passed a rolled-back write |
| Switch/router | VN node/guest and outbound connection failure | Link, ingress probe and external probe | Repair upstream device or restore in Canada if authorized, manual | Site access or Canada copy/ingress | Unknown / zero if repaired in place, else backup age | Shared LAN observed. Independent switch route unknown |
| Internet outage | Cloudflare cannot reach VN origin | External HTTPS and independent site connectivity checks | Restore upstream, or approve DR traffic switch, manual | Working ISP or alternate origin, edge control | Unknown / zero if same data survives, else backup age | Native paths sampled. Alternate uplink unproven |
| WAN partition | Backup transfer and remote monitoring may stop. Witness risk if placed in Canada | Peer/DERP checks, backup age, quorum status | Keep one writer, suspend remote promotion until fencing known, manual | Local control, independent quorum if adopted, stale-copy policy | Local service target no interruption / off-site staleness grows | Isolated LAN inference. Combined witness and node-loss scenario untested |
| Site power outage | Loss of one or both local hosts and network | Independent probe, site power/UPS alert if available | Restore power or initiate fenced DR, manual | Power capacity, working Canada copy, admin access | Unknown / zero if intact, else backup age | UPS and shared power feeds UNKNOWN |
| Complete Vietnam site loss | Active production unreachable | Canada-side public and site probes | Restore in Canada, verify then switch traffic, manual | Authorized current copy, capacity, key recovery, fence, edge | Unknown / backup age | No geographic restore or cutover result |
| Complete Canada site loss | VN expected to serve. Future off-site copy/probe unavailable | Independent heartbeat and backup age | Keep VN active, recreate independent copy and monitoring, manual | Alternate approved storage or rebuilt Canada host | VN target no downtime / off-site retention gap | Current placement supports that inference. Prospective DR degraded |
| Backup corruption | Restore point unusable, live service may continue | Checksum and isolated restore | Select older verified version, manual | Independent history and package manifest | Unknown / age of older verified point | Current point and Ryzen copy verified. Scheduled retention and geographic independence unverified |
| Monitoring failure | Visibility or notifications lost. Production may remain healthy | Independent monitoring heartbeat and delivery test | Restore collector or probe, manual | Alternate telemetry and notification path | Unknown monitoring gap / no direct workload loss expected | Mini collector shares failure domain. Independent alerting unverified |
| Failed deployment | Public errors, migration incompatibility or data loss | External smoke checks, error rates, migration results | Roll back digest/config or restore data, manual gate | Known-good version, compatibility and usable backup | Unknown / zero for safe rollback, else backup age | Proven production rollback and migration drill UNKNOWN |
