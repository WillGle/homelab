# Network inventory

**Purpose and scope.** Owns observed interfaces, addressing, routes, listeners, firewall and path measurements. **OBSERVED** on 2026-11-29 at 05:04–05:06 and 05:15 UTC via SSH, `ip`, `bridge`, `ethtool`, `ss`, Tailscale status/preferences and bounded probes. This refreshes the historical 2026-11-29 baseline in commit `08c098d`. See [network topology](../concepts/networking.md) and [workload network assignments](workloads.md).

| Host | Native addressing and route | DNS source | Ethernet negotiation |
|---|---|---|---|
| Mini | DHCP IPv4, IPv4 default via LAN gateway, IPv6 link-local only on host bridge | Public resolvers | 1 Gb/s full duplex |
| Ryzen | Static IPv4, same IPv4 default, IPv6 link-local only on host bridge | LAN router | 100 Mb/s full duplex despite 1 Gb/s support and advertisement |
| Lenovo | Static global IPv6 /64, IPv6 default via link-local router. No native IPv4 address or default | IPv6 resolver | 1 Gb/s full duplex |
| Specialized node | UNKNOWN | UNKNOWN | UNKNOWN |

**VERIFIED** by Ansible refresh at 12:50 UTC. The three hypervisors also had
tailnet IPv4. Raw management addresses stay in the private connection overlay
and discovery capture.

On the three always-on hosts, `vmbr0` has `nic0` as its physical port, MTU 1500, STP off, VLAN filtering off and default VLAN 1 untagged. Mini also bridges active LXC veths. Spare `nic1` stanzas on Mini/Ryzen have no matching interface. Wi-Fi on those hosts is down. Switch VLAN support, available physical ports, upstream NAT and forwarding are UNKNOWN. Running Vietnam LXCs have global IPv6 on their bridged interfaces even though their host bridge addresses are IPv4 plus link-local IPv6.

Tailscale is running on all three with MTU 1280. None of these nodes advertised subnet routes or enabled accepting advertised routes in the captured preferences. Lenovo's private guest-IP probe did not reach 108. Tailnet-wide route approvals and ACLs were outside the host snapshot. Mini and Ryzen reached an IPv4 Internet probe and Lenovo reached an IPv6 probe.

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

**BLOCKED_PHYSICAL_ACCESS · Ryzen Ethernet.** The NIC again negotiated
100 Mb/s full-duplex. RX and TX errors were zero at the sample, with four
cumulative TX drops. Kernel logs contain earlier link-down events.
Inspect or replace the cable and test another switch port on site. Accept
after stable 1 Gb/s full-duplex with verified error counts and bounded
throughput. Mini and Lenovo remained at 1 Gb/s full-duplex.

## Edge and management exposure

**VERIFIED · 2026-11-29 edge review.** OpenBranch `/blog` and the static
site returned HTTP 200 with valid TLS. Caddy and cloudflared were active.
The Grafana hostname returned HTTP 200 for `/login` and `/api/health`
without credentials, and `/api/user` returned 401. The guest-local health
endpoint on VMID 103 returned 200 through private Proxmox access. A Caddy
route closure is prepared and **BLOCKED_APPROVAL**. Cloudflare account
plans, products and billing remain **BLOCKED_DEPENDENCY** pending authorized
read access. [Ingress decision](../decisions/ADR-005-ingress.md) · [Edge policy](../decisions/ADR-008-edge-free-only.md)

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
