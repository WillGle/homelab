# Public access

I use one gateway for public web traffic. The Proxmox consoles stay on
the private network.

## Service traffic flow

```mermaid
flowchart LR
    Browser -->|HTTPS| Cloudflare
    Cloudflare -->|Tunnel| Gateway[Gateway on Mini]
    Gateway -->|Caddy| Files[Static files]
    Gateway -->|SSH relay| Guest[Guest on Mini]
```

1. Cloudflare accepts the HTTPS request.
2. The tunnel carries it to the gateway in container 100.
3. Caddy reads the hostname and serves a file or forwards the request.

## How the relay works

Container 108 opens an SSH connection to the gateway. The gateway can
then send requests back through that connection. In this example, port
`13080` on the gateway forwards to port `3000` inside the guest.

Both containers run on Mini. A second tunnel alone can't keep the site
online if Mini fails.

## Check a route

Check the [hostname and port](../reference/network.md#edge-and-management-exposure)
before testing. Compare the response inside the guest, at the gateway and
from another network. Check the content as well as the status code.
At the November check, Caddy returned an empty HTTP 200 for unknown hosts.

See the [network diagram](networking.md) and [public access review](../security/remediation.md).
