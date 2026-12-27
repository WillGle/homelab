# Reliability and production SLO

Mini hosts both the gateway and OpenBranch. Losing Mini takes the service offline.
The **99.9% availability target is proposed**. The [November checks](../reference/discovery-evidence.md)
covered only a few minutes.

See [backup objectives](backup-and-dr.md), [quorum](compute.md#ha-and-quorum-topology)
and [incident response](../how-to/recovery.md#incident-procedure).

## Where service can fail

| Layer | Current finding | Verification needed |
|---|---|---|
| Site availability | Vietnam serves active production. Canada is independently administered with a separate uplink. Power and UPS boundaries are UNKNOWN | Verify actual power, upstream control and isolated site operation |
| Host availability | The only observed connector, Caddy, the SSH relay and OpenBranch 108 share Mini | Rehearse host loss with a powered and adequately sized survivor |
| Compute availability | No HA service group. Capacity under recovery load still needs testing after the Ryzen upgrade | Measure N+1 with gateway, app, database and recovery overhead and verify fencing under partitions |
| Storage availability | Production persists on a single SATA SSD. There is no native storage replication on current pools | Prove disk failure recovery and bound growth, replica lag and thin-pool pressure |
| Network availability | VN LAN/router, site Internet and overlay/relay are distinct dependencies. Canada native IPv6 reachability was sampled | Measure path availability, edge reachability and dependencies under interruption |
| Service availability | Web, worker, PostgreSQL and originals share one production guest. Gateway and reverse forward are required | Check representative read and write journeys, worker progress and deployment downtime |
| End-to-end availability | Canada verified four bounded public PostgreSQL-backed read samples | Run independent probes continuously and validate authenticated and stateful journeys |
| Data durability | A November 14:08 UTC point and verified Ryzen copy exist | Schedule and monitor fresh capture. Rehearse gateway restoration and independent retention |
| DR readiness | Isolated local rehearsal is documented. Site restoration and failback verification UNKNOWN | Prove Canada restore, independent traffic switch, single writer and return path |

## Measuring availability

Over 30 days, 99.9% availability allows **43 minutes and 12 seconds** of downtime.
One eight-hour recovery could exceed the entire budget.

- Divide good minutes by eligible minutes in the last 30 days. Include deployment outages.
- Count a minute as good when external HTTPS and the expected read response both pass.
- Track missing samples separately. Require sufficient coverage and a separate authenticated data check before claiming full availability.

**PARTIAL · 2026-11-29 read series.** Three sampled intervals from 14:13:27 to
14:15:33 UTC were good, with zero bad samples in that series. Latencies were
665, 701 and 323 ms. A preceding probe execution failed before issuing an
HTTP request and represents a measurement gap. Unsampled time remains a
coverage gap. Continuous 30-day coverage, incident duration and authenticated
transactions remain unmeasured.

At 14:48:08 UTC a separate Canada probe returned the expected `/blog`
marker with HTTP 200, valid TLS and Cloudflare cache status `DYNAMIC` in
698 ms. The production point's nine artifacts and ten database-to-originals
references passed verification at 14:47 UTC. The point was 39 minutes old.

The [Free-only edge policy](../decisions/ADR-008-edge-free-only.md) keeps
Workers and infrastructure email outside the production request path. A
watchdog failure or quota exhaustion can remove a secondary signal while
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
            C --> P["Single active OpenBranch origin · 108"]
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

These responses are proposals. **RTO** is the time to restore service.
**RPO** is the amount of recent data you could lose, measured in time.
“Backup age” depends on the newest usable, consistent backup.
Unknown values have yet to be measured. Test automatic detection and restart before relying on either.

### Single physical host

- **Impact** — Mini loss removes gateway/app/metrics. Ryzen loss removes local fallback. Lenovo loss removes candidate DR
- **Detection** — External HTTPS, PVE and host checks
- **Recovery** — Restore gateway + app on sized survivor, manual. Local HA conditional
- **Requires** — Survivor, archive or replica, credentials, ingress
- **RTO / RPO** — Unknown / backup age or measured lag
- **Remaining risk** — Local historical isolated restore only. Shared VN infrastructure and Ryzen capacity constrain recovery

### Physical disk

- **Impact** — Mini SATA removes guest roots. NVMe removes host boot and research volume
- **Detection** — SMART, pool alerts, missing volumes
- **Recovery** — Replace and restore, manual
- **Requires** — Compatible disk, intact archived state, restore space
- **RTO / RPO** — Unknown / backup age
- **Remaining risk** — SMART sampled only, no destructive drill. Ryzen's archive and restore share one SSD

### Gateway

- **Impact** — Public route fails while app may run
- **Detection** — External versus local app health
- **Recovery** — Rebuild connector, Caddy and reverse path, manual. Service restart policy unverified
- **Requires** — Credentials, route/DNS, working private origin
- **RTO / RPO** — Unknown / zero app-data loss expected if origin intact
- **Remaining risk** — Current path checked. Connector redundancy and replacement untested

### Application

- **Impact** — Request or job failures
- **Detection** — App readiness and worker progress
- **Recovery** — Restart or roll back an approved artifact, manual initially
- **Requires** — Known digest, compatible DB/schema, rollback evidence
- **RTO / RPO** — Unknown / zero expected only if data untouched
- **Remaining risk** — HTTP reachability only. Queue replay and restart behavior unknown

### Database

- **Impact** — Read/write outage or corruption
- **Detection** — DB health, application failure and integrity check
- **Recovery** — Recover same instance or restore consistent DB+originals, manual
- **Requires** — Healthy disk or archive, matching app/schema
- **RTO / RPO** — Site RTO unknown / backup age if restore needed
- **Remaining risk** — Current point restored on the operator workstation. Rebuilt web served a DB-backed page and the isolated database passed a rolled-back write

### Switch/router

- **Impact** — VN node/guest and outbound connection failure
- **Detection** — Link, gateway probe and external probe
- **Recovery** — Repair upstream device or restore in Canada if authorized, manual
- **Requires** — Site access or Canada copy/ingress
- **RTO / RPO** — Unknown / zero if repaired in place, else backup age
- **Remaining risk** — Shared LAN observed. Independent switch route unknown

### Internet outage

- **Impact** — Cloudflare cannot reach VN origin
- **Detection** — External HTTPS and independent site connectivity checks
- **Recovery** — Restore upstream, or approve DR traffic switch, manual
- **Requires** — Working ISP or alternate origin, edge control
- **RTO / RPO** — Unknown / zero if same data survives, else backup age
- **Remaining risk** — Native paths sampled. Alternate uplink unproven

### WAN partition

- **Impact** — Backup transfer and remote monitoring may stop. Witness risk if placed in Canada
- **Detection** — Peer/DERP checks, backup age, quorum status
- **Recovery** — Keep one writer, suspend remote promotion until fencing known, manual
- **Requires** — Local control, independent quorum if adopted, stale-copy policy
- **RTO / RPO** — Local service target no interruption / off-site staleness grows
- **Remaining risk** — Isolated LAN inference. Combined witness and node-loss scenario untested

### Site power outage

- **Impact** — Loss of one or both local hosts and network
- **Detection** — Independent probe, site power/UPS alert if available
- **Recovery** — Restore power or initiate fenced DR, manual
- **Requires** — Power capacity, working Canada copy, admin access
- **RTO / RPO** — Unknown / zero if intact, else backup age
- **Remaining risk** — UPS and shared power feeds UNKNOWN

### Complete Vietnam site loss

- **Impact** — Active production unreachable
- **Detection** — Canada-side public and site probes
- **Recovery** — Restore in Canada, verify then switch traffic, manual
- **Requires** — Authorized current copy, capacity, key recovery, fence, edge
- **RTO / RPO** — Unknown / backup age
- **Remaining risk** — No geographic restore or cutover result

### Complete Canada site loss

- **Impact** — VN expected to serve. Future off-site copy/probe unavailable
- **Detection** — Independent heartbeat and backup age
- **Recovery** — Keep VN active, recreate independent copy and monitoring, manual
- **Requires** — Alternate approved storage or rebuilt Canada host
- **RTO / RPO** — VN target no downtime / off-site retention gap
- **Remaining risk** — Current placement supports that inference. Prospective DR degraded

### Backup corruption

- **Impact** — Restore point unusable, live service may continue
- **Detection** — Checksum and isolated restore
- **Recovery** — Select older verified version, manual
- **Requires** — Independent history and package manifest
- **RTO / RPO** — Unknown / age of older verified point
- **Remaining risk** — Current point and Ryzen copy verified. Scheduled retention and geographic independence unverified

### Monitoring failure

- **Impact** — Visibility or notifications lost. Production may remain healthy
- **Detection** — Independent monitoring heartbeat and delivery test
- **Recovery** — Restore collector or probe, manual
- **Requires** — Alternate telemetry and notification path
- **RTO / RPO** — Unknown monitoring gap / no direct application loss expected
- **Remaining risk** — Mini collector shares failure domain. Independent alerting unverified

### Failed deployment

- **Impact** — Public errors, migration incompatibility or data loss
- **Detection** — External smoke checks, error rates, migration results
- **Recovery** — Roll back digest/config or restore data, manual gate
- **Requires** — Known-good version, compatibility and usable backup
- **RTO / RPO** — Unknown / zero for safe rollback, else backup age
- **Remaining risk** — Proven production rollback and migration drill UNKNOWN
