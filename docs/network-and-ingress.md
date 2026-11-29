# Network and ingress

## Quick check

| Path | Design |
|---|---|
| Public traffic | Cloudflare Tunnel terminates HTTPS at the edge. Caddy routes by hostname inside the gateway guest. |
| Gateway to application | The current origin path uses an SSH reverse forward bound to loopback. The application listener is private to its guest. |
| Vietnam node traffic | Mini and Ryzen share a LAN. Corosync and storage replication are planned on stable local addresses. |
| Canada access | Use Tailscale for management and the planned backup transfer. Lenovo is outside the Vietnam cluster. |

The observed addresses and link measurements are recorded in [Network baseline](network-baseline.md).

```mermaid
flowchart LR
    User["Internet"] -->|"HTTPS"| CF["Cloudflare edge"]
    CF --> Tunnel["Tunnel connector<br/>Gateway guest"]
    Tunnel --> Caddy["Caddy · HTTP origin"]
    Caddy --> Relay["Gateway loopback"]
    Relay -->|"SSH reverse forward"| App["Application loopback"]

    subgraph VN["Vietnam LAN"]
        Mini["Mini"]
        Ryzen["Ryzen"]
        Mini -.->|"Planned cluster traffic"| Ryzen
    end
    Ryzen -.->|"Tailscale backup transfer"| Lenovo["Lenovo · Canada"]
```

## Recovery path

Keep the existing gateway and origin connection together in the recovery plan. When a new origin is ready, verify its local proxy path, then test the public hostname over HTTPS from outside the affected site. Only one recovered origin should accept writes. [Platform architecture](platform-architecture.md) · [Security](security-architecture.md)
