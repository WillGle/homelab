# Network architecture

**Purpose and scope.** Owns network trust boundaries, segmentation, routing and overlay design. **CURRENT** based on [network inventory](../inventory/network.md). [Service traffic](services.md) owns application routing. See [network ADRs](../decisions/ADR-004-network.md).

## Network topology

**Current · routing and access.** Solid links are public ingress or physical/LAN paths. Dotted links are observed Tailscale overlay paths. Native address families refer to host uplinks.

```mermaid
flowchart LR
    User["Public HTTPS client"] --> CF["Cloudflare edge"]
    subgraph VN["Vietnam · shared LAN"]
        VR["IPv4 LAN router"]
        subgraph M["Mini · DHCP IPv4"]
            MG["Gateway 100 · connector boundary"]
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
    CF -->|"Cloudflare Tunnel"| MG
    M -.-|"DERP on tailnet"| L
    R -.-|"DERP on tailnet"| L
```

Use private management reachability for PVE and SSH. A host with a global address or a listener on all interfaces requires verification of effective host and upstream policy. Keep production and staging credentials and storage separate while they share L2. Evaluate stable host addressing, VLANs or a direct link before adding Corosync or bulk storage traffic. Verify the switch, IPv6 guest exposure and tailnet policy before selecting a segmentation change.
