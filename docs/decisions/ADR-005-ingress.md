# ADR-005 · Proxy and public origin redundancy

**Decision · Caddy retention PROPOSED. Tunnel redundancy and global routing BLOCKED.** Retain the verified route while designing isolated origin recovery and failback.

**Purpose, context and problem.** Remove public ingress single points while preserving a single write-capable origin for production. [Service path](../architecture/services.md)

**Constraints and evidence.** Caddy, one observed connector guest and the reverse SSH origin path share Mini with production. A public request reached that path from Canada. Cloudflare account settings, other connector instances, product tier and origin health routing are UNKNOWN.

| Alternative | Trade-offs and consequences |
|---|---|
| Retain Caddy and recreate its configuration | Preserves a verified path and lowers change cost. Route recovery still depends on the connector and SSH origin session |
| Replace proxy with HAProxy | Can meet a future specific balancing/health requirement. A proxy switch on Mini alone preserves the same physical failure domain |
| Add Tunnel connectors on separate hosts | Removes a connector-host single point only if surviving connector has a healthy, authenticated origin. Verify edge behavior during failed or fenced origin |
| Manual validated origin switch | Explicit control of writer and cutover. Slower and dependent on independent edge credentials |
| Global health-based routing | Can shorten route recovery once data readiness and fencing are established. A healthy HTTP response alone cannot establish safe write authority |

**Reconsideration.** Inspect edge configuration and scope, restore ingress with the primary unavailable, verify external health and exactly one writer, then measure traffic cutover and failback.

**Technical reference.** [Cloudflare Tunnel replicas](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/deployment-guides/replicas/)
