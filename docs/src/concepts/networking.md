# Network architecture

**Purpose and scope.** Owns network trust boundaries, segmentation, routing
and overlay design. **CURRENT** based on [network inventory](../reference/network.md).
Live ingress paths are recorded in [edge access](../reference/network.md#edge-and-management-exposure).
See [network ADRs](../decisions/ADR-004-network.md).

## Network topology

**Current · routing and access.** Solid links are public ingress or physical/LAN paths. Dotted links are observed Tailscale overlay paths. Native address families refer to host uplinks.

```mermaid
flowchart LR
    User["Public HTTPS client"] --> DNS["Cloudflare DNS and public TLS · verified<br/>Published homelab hostnames"]
    DNS --> CF["Cloudflare proxy · sampled<br/>Account tier UNKNOWN"]
    subgraph VN["Vietnam · shared LAN"]
        VR["IPv4 LAN router"]
        subgraph M["Mini · DHCP IPv4"]
            MG["Ingress 100 · one observed Tunnel connector<br/>Four sessions to Cloudflare"]
        end
        R["Ryzen · static IPv4"]
        VR --- M
        VR --- R
        M -.-|"Tailscale direct"| R
    end
    subgraph CA["Canada · IPv6 uplink"]
        CR["IPv6 router"]
        L["Lenovo · static IPv6"]
        CR --- L
    end
    CF -->|"Tunnel path verified from live ingress"| MG
    M -.-|"DERP on tailnet"| L
    R -.-|"DERP on tailnet"| L
```

Use private management reachability for PVE and SSH. A host with a global address or a listener on all interfaces requires verification of effective host and upstream policy. Keep production and staging credentials and storage separate while they share L2. Evaluate stable host addressing, VLANs or a direct link before adding Corosync or bulk storage traffic. Verify the switch, IPv6 guest exposure and tailnet policy before selecting a segmentation change.

Keep PVE, SSH and monitoring administration on the private management
network. Lenovo's native IPv6 address has management listeners. A bounded
probe from one external IPv6 network timed out on the sampled ports.
Repeat from independent vantage points and review effective filters before
claiming private-only reachability. The existing public monitoring route is
an open gap under the policy. See [current evidence](../reference/network.md).

Ingress 100 and monitoring 103 have global IPv6 as well as LAN
connectivity. The sampled service ports on 100, 103 and 108 refused direct
TCP connections from Lenovo. Verify effective filtering before adding a
connector or changing a production route. The
[hostname inventory](../reference/network.md#edge-and-management-exposure)
records the separate Cloudflare exposure and retired routes.

Layer Free DDoS protection, WAF Free and the available rate limiting rule
over private Tunnel ingress. Use Turnstile only where observed abuse
justifies it. Inspect existing policies and representative legitimate
traffic before choosing thresholds. Validate login, API, staging, health
checks and legitimate clients before enforcement. Preserve application
authentication throttling, upload and request limits, database connection
limits, background concurrency limits and resource isolation. Review
current production limits before changing them. [Edge policy](../decisions/ADR-008-edge-free-only.md)
