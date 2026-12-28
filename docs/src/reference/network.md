# Network inventory

See the [inventory of network access](../inventory/network.md) for a summary. The checks below have separate dates.

## Host addresses and links

**OBSERVED** on 2026-11-29 at 05:04–05:06 and 05:15 UTC via SSH, `ip`, `bridge`, `ethtool`, `ss`, Tailscale status/preferences and bounded probes. This refreshes the historical 2026-11-29 baseline in commit `08c098d`. See [network topology](../concepts/networking.md) and [workload network assignments](workloads.md).

| Host | Native addressing and route | DNS source | Ethernet negotiation |
|---|---|---|---|
| Mini | DHCP IPv4, IPv4 default via LAN gateway, IPv6 link-local only on host bridge | Public resolvers | 1 Gb/s full duplex |
| Ryzen | Static IPv4, same IPv4 default, IPv6 link-local only on host bridge | LAN router | 1 Gb/s full duplex at the 2026-12-10 sample (100 Mb/s on 2026-11-29) |
| Lenovo | Static global IPv6 /64, IPv6 default via link-local router. No native IPv4 address or default | IPv6 resolver | 1 Gb/s full duplex |
| Specialized node | UNKNOWN | UNKNOWN | UNKNOWN |

**VERIFIED** by Ansible refresh at 12:50 UTC. The three hypervisors also had
tailnet IPv4. Raw management addresses stay in the private connection overlay
and discovery capture.

## Bridges and private access

On the three always-on hosts, `vmbr0` has `nic0` as its physical port, MTU 1500, STP off, VLAN filtering off and default VLAN 1 untagged. Mini also bridges active LXC veths. Spare `nic1` stanzas on Mini/Ryzen have no matching interface. Wi-Fi on those hosts is down. Switch VLAN support, available physical ports, upstream NAT and forwarding are UNKNOWN. Running Vietnam LXCs have global IPv6 on their bridged interfaces even though their host bridge addresses are IPv4 plus link-local IPv6.

Tailscale is running on all three with MTU 1280. None of these nodes advertised subnet routes or enabled accepting advertised routes in the captured preferences. Lenovo's private guest-IP probe did not reach 108. Tailnet-wide route approvals and ACLs were outside the host snapshot. Mini and Ryzen reached an IPv4 Internet probe and Lenovo reached an IPv6 probe.

**Observed 2026-12-11 Vietnam time.** All three deployed nodes responded
over Tailscale SSH with `vmbr0` up, the expected native default route and
`nic0` at 1 Gb/s full duplex. Mini's active DHCP lease provides both its
IPv4 link settings and its DNS servers and search domain. The host-side
network configuration can be checked and reproduced with the
[network reconciliation playbook](../how-to/provisioning.md#reconcile-a-proxmox-node-network).
The latest dry-run passed on all three nodes. Lenovo matched the
template. Mini and Ryzen showed formatting differences in
`/etc/network/interfaces`.

## Mini and Ryzen service ports

Checked live on 2026-12-11 Vietnam time. Ports are TCP unless marked
UDP. A listener on all interfaces still depends on firewall and
routing rules for reachability.

| Node / guest | Port | Service and listener |
|---|---|---|
| Mini and Ryzen hosts | 22, 8006, 3128 | SSH, Proxmox HTTPS/API and SPICE proxy. Listen on all interfaces |
| Mini and Ryzen hosts | 9100, 9633 | Node Exporter and SMART exporter. Listen on all interfaces |
| Mini and Ryzen hosts | 111 TCP/UDP, 41641 UDP | RPC binder and Tailscale transport |
| Mini and Ryzen hosts | 25, 85, 323 UDP | Local mail, internal Proxmox API and Chrony control. Loopback |
| Mini host | 68 UDP | IPv4 DHCP client |
| Mini CT 100 | 80 | Caddy ingress and static sites. Cloudflare Tunnel sends traffic here |
| Mini CT 100 | 13080, 2019, 20241 | OpenBranch reverse SSH relay, Caddy admin API and Cloudflared metrics. Loopback |
| Mini CT 103 | 3000, 9090 | Grafana on the guest network behind the Mini proxy. Prometheus on guest loopback |
| Mini CT 104 | 4533, 8080 | Navidrome and music uploader. Published on all guest interfaces |
| Mini CT 108 | 3000, 5432 | OpenBranch web on guest loopback. PostgreSQL on the Docker network. The worker has no published port |
| Mini CT 100, 102, 103, 104 and 108 | 22, 25 | Guest SSH and loopback mail. CT 102 has no other TCP listener |
| Ryzen host | 9115, 1465 | Blackbox Exporter and SMTP relay. Loopback |
| Ryzen host | 9090, 9093 | Prometheus and Alertmanager on Tailscale. Both passed readiness checks after the startup fix |
| Mini host | 8443 | Grafana via Tailscale Serve. The HTTP endpoint is reachable within the tailnet |
| Mini host | 19090, 19093 | Forward CT 103 requests to Ryzen Prometheus and Alertmanager over Tailscale. The listeners accept CT 103's LAN source address |
| Ryzen VM 110 | 22 | Staging VM SSH. Use it to forward the service ports below |
| Ryzen VM 110 | 9431 → 9431 | OpenCloud HTTPS. VM loopback to container |
| Ryzen VM 110 | 5050 → 5000 | Zot registry HTTP. VM loopback to container |
| Ryzen VM 110 | 3300 → 3000 | Forgejo web and Git over HTTP. VM loopback to container |
| Ryzen VM 110 | 8443 → 8443 | Kanidm HTTPS and OIDC on VM loopback |
| Ryzen VM 110 | 9441 → 9441 | Separate OpenCloud SSO test on VM loopback |

Ryzen CT 106 runs OpenBranch staging on guest loopback port 3000. SSH
is on port 22. The original CT 106 on Mini and CT 107 on Ryzen are stopped.
GitHub-hosted CI has no
listener on either node. VM 110's service ports are available on the
operator machine through its SSH tunnel. See [staging access](https://github.com/WillGle/homelab/blob/main/apps/platform-services/README.md)
and the [service map](workloads.md#service-map).

## Latency and throughput samples

| Path | 12:50 UTC refresh |
|---|---|
| Mini → Ryzen LAN | 0.165 / 0.674 / 1.007 ms (min/mean/max), 8/8 replies |
| Ryzen → Mini LAN | 0.193 / 0.466 / 1.120 ms, 8/8 replies |
| Mini ↔ Ryzen Tailscale | Direct, 1 ms, 3/3 per direction |
| Mini → Lenovo Tailscale | Seattle DERP, 200–201 ms after initial 589 ms |
| Ryzen → Lenovo Tailscale | Seattle DERP, 196 ms after initial 577 ms |
| Lenovo → Mini Tailscale | Singapore DERP, 227–229 ms |
| Lenovo → Ryzen Tailscale | Singapore DERP, 227 ms |

Tailscale probes used three samples in each direction. The original baseline
reported roughly 190–230 ms. Sustained UDP jitter and WAN ceiling remain unknown.

At 05:04–05:15 UTC a capped HTTPS download of ~2.3 MiB from the existing Proxmox Web UI succeeded in each Mini–Lenovo direction over tailnet IPv4. The Mini received 263,658 B/s and Lenovo received 262,599 B/s (~2.1 Mb/s each), with `curl --limit-rate 256K`, one connection and a 25-second timeout. This establishes a bounded application transfer. WAN ceiling, storage replication throughput and large restore behavior remain UNKNOWN.

**VERIFIED · 14:00–14:15 UTC refresh.** Ansible reached all three hosts.
Lenovo's SSH identity verified on both tailnet address families. VN-to-Canada
tests used Seattle DERP and Canada-to-Mini used Singapore DERP. Warm RTT
was 189–214 ms with 3/3 replies per tested path, and the first VN samples
were 552–619 ms. A separate operator-to-Lenovo probe selected direct IPv6
at 261 ms. Each of Mini→Lenovo, Ryzen→Lenovo and Lenovo→Mini completed one
2.25–2.33 MiB HTTPS transfer at the 256 KiB/s cap in about 9.0–9.3 seconds.
Three success samples establish the tested rate. Transfer failure rates,
incremental volume and a daily backup completion window require longer
measurement.

## Ryzen Ethernet history

**BLOCKED_PHYSICAL_ACCESS · Ryzen Ethernet.** The NIC again negotiated
100 Mb/s full-duplex. RX and TX errors were zero at the sample, with four
cumulative TX drops. Kernel logs contain earlier link-down events.
Inspect or replace the cable and test another switch port on site. Accept
after stable 1 Gb/s full-duplex with verified error counts and bounded
throughput. Mini and Lenovo remained at 1 Gb/s full-duplex.

**Superseded · 2026-12-10 16:05 UTC.** Ryzen `nic0` negotiated 1 Gb/s
full-duplex, link detected, with small cumulative counters (RX errors 2,
TX errors 1, alignment errors 1; Mini and Lenovo RX/TX errors and drops
were zero). No bounded throughput test was run in this collection, and
whether a cable or port change caused the renegotiation was not recorded,
so 1 Gb/s is observed at the sample but sustained throughput and error
growth remain unverified. Keep the acceptance checks above open.

## Edge and management exposure

**2026-11-29 14:48–14:50 UTC · VERIFIED public DNS, HTTPS and gateway
runtime.** Both zones are delegated to Cloudflare. The table shows
public answers for the sampled names and the live origin configuration.
Cloudflare edge IPs and responses with a `CF-Ray` header verify edge
handling for these requests. Proxied DNS answers hide the record type and
target. A complete zone inventory, configured proxy flags and the
account-wide connector count require the authenticated API.

| Zone | Authoritative nameservers | Public mail and certificate records | Ownership evidence |
|---|---|---|---|
| `gleworks.io.vn` | `yadiel.ns.cloudflare.com`, `zita.ns.cloudflare.com` | Cloudflare Email Routing MX and one apex TXT. No DS or CAA observed | Kepler VN gateway serves static and service routes. Cloudflare account and registrar ownership UNKNOWN |
| `openbranch.link` | `connie.ns.cloudflare.com`, `hayes.ns.cloudflare.com` | No apex MX, TXT, DS or CAA observed | OpenBranch owns the application. Kepler VN gateway serves its production route. Cloudflare account and registrar ownership UNKNOWN |

### Public hostnames

| Hostname | Public DNS and HTTPS | Connector and Caddy on Mini / 100 | Workload or result |
|---|---|---|---|
| `openbranch.link` | Cloudflare IPv4/IPv6, `/blog` and `/?signin=1` 200 | Published hostname to loopback Caddy :80, then reverse proxy to SSH relay :13080 | 108 OpenBranch web :3000 on loopback, backed by PostgreSQL and originals |
| `gleworks.io.vn` | Cloudflare IPv4/IPv6, 200 | Published hostname to loopback Caddy :80 | Static files on 100 |
| `keebs.gleworks.io.vn` | Cloudflare IPv4/IPv6, 200 | Published hostname to loopback Caddy :80 | Static files on 100 |
| `monitor.gleworks.io.vn` | Cloudflare forwards to Caddy, which returns 404 | Grafana uses private Tailscale Serve on Mini | Public route closed |
| `music.gleworks.io.vn` | Cloudflare IPv4/IPv6, 502 | Published hostname to loopback Caddy :80, then private :4533 | 104 is the documented media guest and was stopped. Live address match UNKNOWN |
| `drive.gleworks.io.vn` | Cloudflare IPv4/IPv6, 502 | Published hostname to loopback Caddy :80, then private :8080 | Same configured upstream host as music. Workload identity UNKNOWN |
| `ha.gleworks.io.vn` | Cloudflare IPv4/IPv6, empty 200 | Published hostname survives Caddy route removal. Caddy returns an empty 200 for unmatched hostnames | Stale route, no Home Assistant service verified |
| `www.gleworks.io.vn` | Cloudflare IPv4/IPv6, empty 404 | Absent from the observed named connector and Caddy routes. Exact edge origin UNKNOWN | No service verified |
| `wt.gleworks.io.vn` | NXDOMAIN | Caddy retains HTTP 410 | Retired route |
| `www.openbranch.link` | NXDOMAIN | Absent from the observed named connector and Caddy routes | No service verified |

Valid public TLS was verified for every responding name in the table.
Gateway 100 was running one token-managed cloudflared process with four
active edge sessions. Its logged remote configuration (version 10) lists
seven named routes to the same loopback HTTP listener. These sessions
share one connector guest and Mini. Other connectors, tunnel IDs,
private routes and remote configuration beyond this snapshot are UNKNOWN.
Staging 106 was running with no route in the observed gateway configuration.

### Account access and Grafana

**BLOCKED_DEPENDENCY · account inventory.** The discovery token was absent
from the execution environment and the local credential locations checked.
The API endpoint was reachable. Authenticated zone/tunnel access, record
TTL and targets, zone SSL mode, minimum TLS, HTTPS redirects, HSTS,
DNSSEC settings, WAF and rate limits, Worker/Pages bindings, and actual
plans, products and billing are UNKNOWN. Public TLS samples apply to the
client-to-edge hop. The observed tunnel-to-Caddy hop uses HTTP on
loopback. See the [account audit scope](../decisions/ADR-008-edge-free-only.md).

On 30 November 2026, the public Grafana login and OpenBranch Blog both returned 200.
The private Grafana health check on guest 103 also returned 200.
The [later Caddy change](../security/remediation.md) closed public Grafana access with a 404.
DNS and Tunnel cleanup remain separate changes. [Ingress decision](../decisions/ADR-005-ingress.md)

### Management listeners

Lenovo's global IPv6 bridge address was present and IPv6 or wildcard
listeners covered SSH, rpcbind, Proxmox proxy and Web UI. The native
external IPv6 probe timed out on TCP 22, 111, 3128, 8006, 3000 and 9090
from one network. PVE reported its firewall as `disabled/running` and
the `proxmox-firewall` unit was active. This is an external sample from a
single network. Effective upstream and host filtering still need a review.

| Boundary | Observed listeners and policy |
|---|---|
| All three hosts | TCP 22, 111, 3128, 8006 and UDP 111, 41641 on wildcard or broadly bound addresses. PVE firewall reports `disabled/running`. The nftables unit was active. IPv4 and IPv6 iptables default INPUT and FORWARD policies were ACCEPT, each with a chain rule. Effective end-to-end filtering, router policy and Internet reachability remain UNKNOWN. |
| Mini host | Also TCP 9100 and 9633, UDP 68. Chrony and management helper/mail listeners included loopback bindings. |
| Running guest examples | Grafana/Prometheus 3000/9090 on 103 bind IPv4/IPv6 wildcards. OpenBranch web binds loopback on 108. Review exposed services against actual IPv6 filtering. |

**VERIFIED · one external IPv6 vantage point.** Lenovo received TCP
connection refused from the sampled global guest addresses on 100
(80, 2019, 13080), 103 (3000, 9090) and 108 (3000). This is a bounded
test of known ports. IPv4 NAT/forwarding, other IPv6 addresses or listeners
and effective upstream filtering remain UNKNOWN. Grafana was publicly reachable through the edge at the time of this test.
