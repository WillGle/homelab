# ADR-005 · Proxy and public origin redundancy

**Caddy retention PROPOSED. Tunnel redundancy and controlled
geographic switching BLOCKED.** Retain the verified OpenBranch route. Use
the [Cloudflare Free-only edge](ADR-008-edge-free-only.md) for published
applications and keep all management routes private.

## Why this matters

Remove public ingress single points while preserving a single write-capable origin for production. [Service path](../concepts/services.md)

## Evidence

Caddy, one observed connector process and the
reverse SSH origin path share Mini with production. Four active edge
sessions share that process. Canada reached the OpenBranch path over
public native IPv6. Other connector instances and account tier are
UNKNOWN. The [live route inventory](../reference/network.md#edge-and-management-exposure)
records the stale Home Assistant route, public Grafana and failed
media endpoints.

## Options

| Alternative | Trade-offs and consequences |
|---|---|
| Retain Caddy and recreate its configuration | Preserves a verified path and lowers change cost. Route recovery still depends on the connector and SSH origin session |
| Replace proxy with HAProxy | Can meet a future specific balancing/health requirement. A proxy switch on Mini alone preserves the same physical failure domain |
| Add Tunnel replicas on separate hosts | Existing remote config sends seven names to each replica's loopback port 80. Prepare an equivalent Caddy origin and working private backend paths on Ryzen before attaching it. Cloudflare can retry connector connection failures. Test origin failures separately |
| Approved switch of one proxied DNS record between independent tunnels | Both tunnel and zone must be in the same Cloudflare account for the proxied tunnel target. Requires a ready origin, verified fencing, independent credential custody and operator approval. Include route convergence and operator response in recovery time |

## When to review this choice

Inspect edge configuration and scope. Restore ingress
with the primary unavailable, verify external health and exactly one writer,
then measure DNS switch and failback. Use Ansible for reviewed origin and
Caddy configuration and the independent Terraform edge scope for a reviewed
DNS change after ownership is established.

Rehearse on a disposable hostname and approved isolated origin. Compare
responses through each connector path, then stop one test connector and
check external DNS, TLS, expected content and recovery timing. Exercise a
failed origin separately. Before attaching a production replica, resolve
public Grafana, stale routes, Caddy fallback behavior and backend reachability.
Rollback is to remove the added connector while the original path is
healthy. The production Tunnel and DNS should remain outside that test.

## Grafana route closure

The [security record](../security/remediation.md) confirms the former public route now returns 404. The original change procedure follows.

Confirm private VMID 103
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

## Further reading

[Cloudflare Tunnel replicas](https://developers.cloudflare.com/tunnel/configuration/) ·
[Tunnel DNS routing](https://developers.cloudflare.com/tunnel/concepts/routing/)
