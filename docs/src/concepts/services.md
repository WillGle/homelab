# Service architecture

OpenBranch runs in container 108. Its public requests pass through the gateway in container 100.

**VERIFIED** OpenBranch route at 2026-11-29 05:06 UTC via public IPv6 HTTPS from Lenovo (200, TLS validation passed), local HTTP on 108 and gateway relay (both 200), Caddy configuration and the active origin unit. See [workload inventory](../reference/workloads.md) and [network topology](networking.md).

## Service traffic flow

**November 2026 snapshot.** Solid arrows show verified configuration and live processes. The external check covered public HTTP reachability.

```mermaid
flowchart LR
    U["Public user"] -->|"Verified HTTPS"| CF["Cloudflare DNS and proxy<br/>OpenBranch and Gleworks zones"]
    subgraph VN["Vietnam"]
        subgraph M["Mini · common host failure domain"]
            subgraph GW["LXC 100 · app gateway"]
                T["cloudflared · one observed process"] -->|"Seven published hostnames"| C["Caddy · HTTP on :80"]
                C -->|"openbranch.link"| R["Loopback relay 13080"]
                C -->|"gleworks.io.vn and keebs"| S["Static files on 100"]
                C -->|"monitor · public exposure"| G["Grafana on 103"]
                C -->|"music and drive · 502"| M1["Media host · identity unverified"]
                C -->|"ha · removed Caddy route"| H["Empty 200"]
            end
            subgraph P["LXC 108 · OpenBranch production"]
                W["Web · loopback 3000"]
                K["Worker"]
                PG["PostgreSQL 16 · private Docker network"]
                D["PostgreSQL and originals volumes"]
                W --> PG --> D
                K --> PG
                K --> D
                W --> D
            end
            R -->|"SSH reverse forward"| W
        end
    end
    CF --> T
    subgraph CA["Canada"]
        L["Lenovo · one-off external check"]
    end
    L -->|"Native IPv6 HTTPS"| CF
```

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
