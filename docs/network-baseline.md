# Network baseline

- **Observed:** 2026-11-29
- **Scope:** Proxmox host networking for `pve-mini`, `pve-hp-ryzen` and `pve-lenovo-m920q`.
- **Method:** SSH to each node over Tailscale; read live interface, route, bridge, cluster, firewall and Tailscale state. No configuration was changed.

This is an as-built snapshot, not the target design. Re-check it before changing addressing, cluster membership, firewall rules or backup paths. For the intended traffic flows, see [Network and ingress](network-and-ingress.md). For workload placement, see [Node and workload placement](node-and-workload-placement.md).

## Quick check

| Node | Site | Primary address | Tailscale IPv4 | NIC link | Cluster |
|---|---|---|---|---|---|
| `pve-mini` | Vietnam | `192.168.1.222/24` (DHCP) | `100.71.142.105` | 1 GbE | Standalone |
| `pve-hp-ryzen` | Vietnam | `192.168.1.177/24` (static) | `100.64.70.101` | 100 Mb/s | `glework`, 1 node |
| `pve-lenovo-m920q` | Canada | IPv6-only, `2001:569:ba9a:d200::/64` | `100.100.41.38` | 1 GbE | Standalone |

All nodes use `vmbr0` with `nic0` as the only bridge port. The bridge MTU is 1500, STP is off, VLAN filtering is off, and all bridge ports are VLAN 1 untagged. `tailscale0` uses MTU 1280.

## Topology

```mermaid
flowchart LR
    Internet["Internet"] -->|"HTTPS"| Edge["Cloudflare edge"]
    Edge -->|"Tunnel"| Gateway["LXC 100 app-gateway-01<br/>192.168.1.63"]

    subgraph VN["Vietnam LAN · 192.168.1.0/24"]
        Router["Gateway<br/>192.168.1.1"]
        Mini["pve-mini<br/>192.168.1.222 · DHCP"]
        Ryzen["pve-hp-ryzen<br/>192.168.1.177 · static"]
        Router --- Mini
        Router --- Ryzen
    end

    subgraph CA["Canada · IPv6 only"]
        Lenovo["pve-lenovo-m920q<br/>2001:569:ba9a:d200::/64"]
    end

    Gateway --- Mini
    Mini ---|"Tailscale direct · ~1 ms"| Ryzen
    Mini -.->|"Tailscale DERP · ~190 ms"| Lenovo
    Ryzen -.->|"Tailscale DERP · ~195 ms"| Lenovo
```

## Node details

### `pve-mini`

| Item | Observed |
|---|---|
| Proxmox | PVE 9.2.2, kernel `7.0.2-6-pve` |
| Bridge | `vmbr0` with `nic0`; `inet dhcp` |
| Address | `192.168.1.222/24` (current lease) |
| Default gateway | `192.168.1.1` |
| MAC / MTU | `ac:e2:d3:0f:8b:2a` / 1500 |
| DNS | `94.140.14.14`, `94.140.15.15`; search domain `lan` |
| Hostname | `/etc/hosts` maps `pve-mini.home` to `192.168.1.222` |
| Tailscale | `100.71.142.105`, MTU 1280 |
| NIC | `nic0` 1 GbE full duplex; `wlp1s0` down |
| Firewall | Disabled (`disabled/running`) |
| Cluster | Standalone |
| Notes | Stale `iface nic1` stanza; no `nic1` device exists |

**Guests:**

| VMID | Host | Address | State | Terraform |
|---|---|---|---|---|
| 100 | `app-gateway-01` | `192.168.1.63/24`, static | running | Managed |
| 101 | `research-hub-01` | `192.168.1.252/24`, static | stopped | Managed |
| 102 | `ci-runner-01` | `192.168.1.50/24`, observed via DHCP | running | Managed; reservation not verified |
| 103 | `monitoring-01` | `192.168.1.20/24`, observed via DHCP | running | Managed; reservation not verified |
| 104 | `media-music-01` | DHCP; inventory says `.13` | stopped | Managed; address not verified |
| 105 | `home-automation-01` | `192.168.1.49/24`, observed via DHCP | running | Removed from config; still in state |
| 106 | `staging-01` | `192.168.1.224/24`, observed via DHCP | running | Not in config or state |
| 108 | `openbranch-prod` | `192.168.1.198/24`, observed via DHCP | running | Not in config or state |

All guests use `eth0` on `vmbr0`, VLAN 1 untagged. Containers 102–106 and 108 use DHCP; 100 and 101 are static.

### `pve-hp-ryzen`

| Item | Observed |
|---|---|
| Proxmox | PVE 9.2.27, kernel `7.0.14-29-pve` |
| Bridge | `vmbr0` with `nic0`; static |
| Address | `192.168.1.177/24` |
| Default gateway | `192.168.1.1` |
| MAC / MTU | `80:e8:2c:0e:31:b8` / 1500 |
| DNS | `192.168.1.1`; search domain `home.arpa` |
| Hostname | `/etc/hosts` maps `pve-hp-ryzen.home.arpa` to `192.168.1.177` |
| Tailscale | `100.64.70.101`, MTU 1280 |
| NIC | `nic0` link 100 Mb/s full duplex; supports and advertises 1 GbE; `wlp6s0` down |
| Firewall | Disabled |
| Cluster | `glework`, 1 node, quorate 1/1; Corosync on `192.168.1.177`; no external witness |
| Guests | No running guests observed |
| Notes | Stale `iface nic1` stanza |

### `pve-lenovo-m920q`

| Item | Observed |
|---|---|
| Proxmox | PVE 9.2.28, kernel `7.0.2-6-pve` |
| Bridge | `vmbr0` with `nic0`; IPv6 static |
| Address | `2001:569:ba9a:d200:ea6a:64ff:fe5f:7eef/64` |
| Default gateway | `fe80::6295:f8ff:fee2:41e5` |
| MAC / MTU | `e8:6a:64:5f:7e:ef` / 1500 |
| DNS | `2001:568:ff09:10c::67`; search domain `home.arpa` |
| Hostname | `/etc/hosts` maps `pve-lenovo-m920q.home.arpa` to the IPv6 address |
| Tailscale | `100.100.41.38`, MTU 1280 |
| NIC | `nic0` 1 GbE full duplex |
| Firewall | Disabled |
| Cluster | Standalone |
| Guests | None observed |
| Notes | No IPv4 address or IPv4 default route; IPv6 Internet works |

## Measured paths

LAN latency was measured with `ping`; Tailscale paths with `tailscale ping`.

| Path | Result | RTT | Notes |
|---|---|---|---|
| Mini ↔ Ryzen, LAN | reachable | 0.25–0.7 ms | Same L2 network; direct |
| Mini ↔ Ryzen, Tailscale | reachable | ~1 ms | Direct over LAN UDP 41641 |
| Mini → Lenovo, Tailscale | reachable | ~190 ms | DERP Seattle |
| Ryzen → Lenovo, Tailscale | reachable | ~195 ms | DERP Seattle |
| Lenovo → Mini/Ryzen, Tailscale | reachable | ~230 ms | DERP Singapore |
| Lenovo → IPv6 Internet | reachable | ~9.5 ms | Native IPv6 works |
| Mini/Ryzen → Lenovo native IPv6 | unreachable | — | No global IPv6 on the Vietnam nodes |

Tailscale advertises no subnet routes. From Lenovo, only the node Tailscale addresses are reachable; `192.168.1.0/24` guest addresses are not routed across the tailnet.

## Known gaps

| Priority | Gap | Next step |
|---|---|---|
| High | `pve-mini` uses DHCP | Set a static address or a DHCP reservation; update `/etc/hosts` and DNS before Corosync. |
| High | Ryzen negotiates 100 Mb/s | Check the cable, switch port and autonegotiation; the NIC supports 1 GbE. |
| High | Cross-site Tailscale uses DERP | Measure `iperf3` throughput; consider IPv6 on the Vietnam nodes or NAT traversal for a direct path. |
| High | Proxmox firewall is disabled | Restrict `22`, `8006` and `3128` to LAN/Tailscale; enable the firewall; confirm the router does not forward these ports. |
| High | Terraform and runtime have drifted | Decide whether to keep or remove 105 (running, removed from config, still in state); 106 and 108 are unmanaged. Reconcile before the next `terraform apply`. |
| Medium | Flat L2 with no VLAN separation | Plan a Corosync/replication VLAN or direct link before HA; separate guest traffic if required. |
| Medium | DNS and hostname domains differ | Standardize on `home.arpa` or the chosen internal domain; add A/AAAA/PTR records for all nodes. |
| Medium | Container DHCP reservations are unverified | Create reservations for 102–106 and 108 or switch to static addresses; keep the Ansible inventory in sync. |
| Medium | Proxmox versions differ | Align on the same 9.2.x release before joining nodes to a cluster. |
| Medium | Lenovo is IPv6-only | Document that IPv4-only tools must use Tailscale; add IPv4 only if a dependency requires it. |
| Low | Stale `nic1` stanzas and unused Wi-Fi | Remove them during the next interface change. |

## Re-check

```bash
ssh root@pve-mini 'ip -br addr; ip route; cat /etc/network/interfaces; pve-firewall status'
ssh root@pve-hp-ryzen 'ip -br addr; ip route; pvecm status; ethtool nic0 | grep -E "Speed|Link detected"'
ssh root@pve-lenovo-m920q 'ip -6 addr; ip -6 route; cat /etc/network/interfaces'
tailscale ping pve-lenovo-m920q
```

Update this page when addresses, bridge settings, Tailscale paths or firewall state change.

## Related

- [Network and ingress](network-and-ingress.md)
- [Platform architecture](platform-architecture.md)
- [Node and workload placement](node-and-workload-placement.md)
- [Backup and recovery](backup-and-recovery-architecture.md)
