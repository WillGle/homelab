# Service architecture

OpenBranch runs in container 108. Its public requests pass through the gateway in container 100.

**VERIFIED** OpenBranch route at 2026-11-29 05:06 UTC via public IPv6 HTTPS from Lenovo (200, TLS validation passed), local HTTP on 108 and gateway relay (both 200), Caddy configuration and the active origin unit. See [workload inventory](../reference/workloads.md) and [network topology](networking.md).

## Service traffic flow

**November 2026 snapshot.** Solid arrows show verified configuration and live processes. The external check covered public HTTP reachability.

### From the browser to OpenBranch

```mermaid
flowchart TB
    User[Public user] --> Cloudflare
    Lenovo[Canada IPv6 probe] --> Cloudflare
    Cloudflare --> T[cloudflared · CT 100]
    T --> C[Caddy · port 80]
    C --> R[Loopback relay · 13080]
    R -->|Reverse SSH| W[OpenBranch · CT 108 · port 3000]
```

One connector on Mini published seven hostnames across the OpenBranch
and Gleworks zones. Caddy served Gleworks and Keebs from local files.
See [other routes](#other-routes-at-the-november-check) for the remaining hosts.

### Inside the production container

```mermaid
flowchart TB
    Web --> DB[(PostgreSQL 16)]
    Worker --> DB
    Web --> Files[(Original files)]
    Worker --> Files
```

PostgreSQL uses a private Docker network. The database and originals have
their own volumes. Both containers, 100 and 108, depend on Mini.

See the [discovery evidence](../reference/discovery-evidence.md) for the later public HTTPS retest.

## How the relay works

Container 108 opens an SSH session to gateway 100. Request traffic traverses that reverse connection in the opposite direction.

## Release checks

Production and staging run separate web/database deployments. The production web and worker images carry candidate tag `32552e1` with `latest`. The 14:03 UTC inspection resolved the exact running image IDs and recorded them in the private recovery manifest. Staging and production had matching IDs and separate projects and volumes. The application pipeline has no production promotion workflow at the inspected revision.

OpenBranch implements sign-in at `/?signin=1`. The gateway and native IPv6
public `/blog` checks exercise the PostgreSQL-backed view. Authenticated
transactions, job replay and outbound providers remain unverified.

## Other routes at the November check

The connector published the retired Home Assistant hostname. Caddy
has no named Home Assistant route and returns an empty 200 for unmatched
hosts. Both media paths returned 502. Review the live origin identities
before deciding whether to restore or remove those routes. Grafana login
and health were public. The [later security review](../security/remediation.md) confirmed a 404 on the former public route. Account-level Worker bindings are
UNKNOWN. [Hostname inventory](../reference/network.md#edge-and-management-exposure) · [Edge policy](../decisions/ADR-008-edge-free-only.md)
