# ADR-005 · Proxy and public origin redundancy

**Decision · Caddy retention PROPOSED. Tunnel redundancy and controlled
geographic switching BLOCKED.** Retain the verified OpenBranch route. Use
the [Cloudflare Free-only edge](ADR-008-edge-free-only.md) for published
applications and keep all management routes private.

**Purpose, context and problem.** Remove public ingress single points while preserving a single write-capable origin for production. [Service path](../concepts/services.md)

**Constraints and evidence.** Caddy, one observed connector guest and the reverse SSH origin path share Mini with production. A public request reached that path from Canada. Cloudflare account settings, other connector instances, product tier and origin health routing are UNKNOWN.

| Alternative | Trade-offs and consequences |
|---|---|
| Retain Caddy and recreate its configuration | Preserves a verified path and lowers change cost. Route recovery still depends on the connector and SSH origin session |
| Replace proxy with HAProxy | Can meet a future specific balancing/health requirement. A proxy switch on Mini alone preserves the same physical failure domain |
| Add Tunnel connectors on separate hosts | Removes a connector-host single point only if surviving connector has a healthy, authenticated origin. Verify edge behavior during failed or fenced origin |
| Approved switch of one proxied DNS record between independent tunnels | Requires a ready origin, verified fencing, independent edge credentials and operator approval. Route convergence and operator response count toward recovery time |

**Reconsideration.** Inspect edge configuration and scope. Restore ingress
with the primary unavailable, verify external health and exactly one writer,
then measure DNS switch and failback. Use Ansible for reviewed origin and
Caddy configuration and the independent Terraform edge scope for a reviewed
DNS change after ownership is established.

**BLOCKED_APPROVAL · Grafana route closure.** Confirm private VMID 103
access, then back up the active Caddy configuration. Replace only the
`monitor.gleworks.io.vn` reverse proxy with HTTP 404 and validate the
candidate before reloading Caddy. A read-only adaptation already showed
that the proposed host route is the only change. Verify public Grafana
login and health are unavailable, private Grafana still responds, and
OpenBranch and static HTTPS routes still pass. Preserve the previous Caddy
configuration for a service-impact rollback and recheck the public Grafana
exposure if rollback is needed. Remove the unused Cloudflare route and
DNS record through a separate reviewed change after the account audit.
[Exposure evidence](../reference/network.md)

**Technical reference.** [Cloudflare Tunnel replicas](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/deployment-guides/replicas/)
