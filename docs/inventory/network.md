# Network inventory

**Purpose and scope.** Owns observed interfaces, addressing, routes, listeners, firewall and path measurements. **OBSERVED** on 2026-11-29 at 05:04–05:06 and 05:15 UTC via SSH, `ip`, `bridge`, `ethtool`, `ss`, Tailscale status/preferences and bounded probes. This refreshes the historical 2026-11-29 baseline in commit `08c098d`. See [network topology](../architecture/networking.md) and [workload network assignments](workloads.md).

| Host | Native address and default route | DNS | `nic0` negotiated | Tailnet IPv4 |
|---|---|---|---|---|
| Mini | `192.168.1.222/24`, DHCP, default via `192.168.1.1` plus IPv6 link-local only on host bridge | AdGuard public resolvers `94.140.14.14` and `94.140.15.15`, search `lan` | 1 Gb/s full duplex | `100.71.142.105` |
| Ryzen | `192.168.1.177/24`, static, same IPv4 default plus IPv6 link-local only on host bridge | LAN router, search `home.arpa` | 100 Mb/s full duplex despite 1 Gb/s support and advertisement | `100.64.70.101` |
| Lenovo | Static native global IPv6 /64, IPv6 default via link-local router. No native IPv4 address or default | IPv6 resolver, search `home.arpa` | 1 Gb/s full duplex | `100.100.41.38` |
| Specialized node | UNKNOWN | UNKNOWN | UNKNOWN | UNKNOWN |

On the three always-on hosts, `vmbr0` has `nic0` as its physical port, MTU 1500, STP off, VLAN filtering off and default VLAN 1 untagged. Mini also bridges active LXC veths. Spare `nic1` stanzas on Mini/Ryzen have no matching interface. Wi-Fi on those hosts is down. Switch VLAN support, available physical ports, upstream NAT and forwarding are UNKNOWN. Running Vietnam LXCs have global IPv6 on their bridged interfaces even though their host bridge addresses are IPv4 plus link-local IPv6.

Tailscale is running on all three with MTU 1280. None of these nodes advertised subnet routes or enabled accepting advertised routes in the captured preferences. Lenovo's private guest-IP probe did not reach 108. Tailnet-wide route approvals and ACLs were outside the host snapshot. Mini and Ryzen reached an IPv4 Internet probe and Lenovo reached an IPv6 probe.

| Path, direction of probe | ICMP RTT min/mean/max (ms) | RTT variation mdev (ms) | Tailscale path |
|---|---:|---:|---|
| Mini → Ryzen, LAN | 0.252 / 0.637 / 1.037 | 0.292 | Mini → Ryzen overlay separately tested direct, ~1 ms |
| Ryzen → Mini, LAN | 0.345 / 0.696 / 1.231 | 0.286 | Same L2 |
| Mini → Lenovo | 232.120 / 252.398 / 466.179 | 64.465 | Seattle DERP, 198–199 ms after initial 580 ms |
| Ryzen → Lenovo | 233.755 / 254.568 / 470.844 | 65.213 | Seattle DERP, 202 ms after initial 594 ms |
| Lenovo → Mini | 231.869 / 232.753 / 233.940 | 0.551 | Singapore DERP, 230–233 ms |
| Lenovo → Ryzen | 233.640 / 234.946 / 236.792 | 0.948 | Singapore DERP, 229–313 ms |

ICMP used 8 LAN or 12 cross-site echo requests per direction, zero sample loss. The earlier baseline reported roughly 190–230 ms for Tailscale pings. ICMP mdev represents sample RTT dispersion. Sustained UDP jitter remains UNKNOWN.

A capped HTTPS download of ~2.3 MiB from the existing Proxmox Web UI succeeded in each Mini–Lenovo direction over tailnet IPv4. The Mini received 263,658 B/s and Lenovo received 262,599 B/s (~2.1 Mb/s each), with `curl --limit-rate 256K`, one connection and a 25-second timeout. This establishes a bounded application transfer. WAN ceiling, storage replication throughput and large restore behavior remain UNKNOWN.

| Boundary | Observed listeners and policy |
|---|---|
| All three hosts | TCP 22, 111, 3128, 8006 and UDP 111, 41641 on wildcard or broadly bound addresses. PVE firewall reports `disabled/running`. The nftables unit was active. IPv4 and IPv6 iptables default INPUT and FORWARD policies were ACCEPT, each with a chain rule. Effective end-to-end filtering, router policy and Internet reachability remain UNKNOWN. |
| Mini host | Also TCP 9100 and 9633, UDP 68. Chrony and management helper/mail listeners included loopback bindings. |
| Running guest examples | Grafana/Prometheus 3000/9090 on 103 and MQTT 1883 on 105 bind IPv4/IPv6 wildcards. OpenBranch web binds loopback on 108. Review exposed services against actual IPv6 filtering. |
