# Platform architecture

Mini serves live traffic. Ryzen runs staging and backup jobs. Both are in
Vietnam. The Canadian host, Lenovo, had no guests at the [23 December
check](../reference/discovery-evidence.md).

## Physical infrastructure topology

```mermaid
flowchart TB
    Net[Internet] --- VN[Vietnam LAN]
    Net --- CA[Canada IPv6 uplink]
    VN --- Mini
    VN --- Ryzen
    VN -.- GPU[5600X / MI50]
    CA --- Lenovo
```

Mini and Ryzen share a gateway. Separate switches and power feeds are
unconfirmed. The dotted line marks the GPU machine's unverified connection.
It runs batch jobs on demand and plays no part in failover.

I manage the Canadian host, its network settings and guests. Control over
the upstream network is unconfirmed. See [host names and hardware](../inventory/hardware.md)
and [network access](networking.md).

## Current platform architecture

### Public requests

```mermaid
flowchart TB
    Browser --> Cloudflare
    Cloudflare -->|Tunnel| Gateway["Mini · Caddy in CT 100"]
    Gateway -->|Reverse SSH| App["OpenBranch · CT 108"]
    Gateway -->|SSH relay| Draw["Draw · CT 111"]
```

Cloudflare handles DNS, proxying and TLS. A public check from Lenovo
reached OpenBranch at `/blog`. The [Free plan policy](../decisions/ADR-008-edge-free-only.md)
still needs an account audit.

### Where the other guests run

| Host | Guests |
|---|---|
| Mini · standalone | Local metrics, runner CT 102 and the stopped rollback copy of CT 106 |
| Ryzen · single-node cluster | Staging CT 106, platform VM 110 and the stopped restore guest |
| Lenovo · standalone | No guests |

The [guest inventory](../inventory/compute.md) lists allocations.
The [December backup](https://github.com/WillGle/homelab/blob/main/infra/rollout/kepler-rollout.md#recovery-point-verified-on-23-december-2026)
went from OpenBranch through the receiver to a checksum-verified copy on Ryzen.

## Target platform architecture

These are proposals. Solid arrows show existing paths. Dashed arrows show
the changes each proposal would add.

### Keep one production origin

```mermaid
flowchart TB
    Tunnel[Vietnam Tunnel] --> Mini[Mini gateway]
    Tunnel -.-> Ryzen[Ryzen gateway]
    Mini --> App[Production on Mini]
    Ryzen -.-> App
```

Verify the private path from Ryzen to the same origin before adding a
second connector. This protects against a connector failure. Losing Mini
would still take production offline.

### Test releases on Ryzen

```mermaid
flowchart TB
    CI[GitHub Actions] -.-> Stage[Test pinned release on Ryzen]
    Stage -.-> Review{Checks pass?}
    Review -.->|No| Stop[Stop release]
    Review -.->|Yes| Approve[Administrator approval]
    Approve -.-> Prod[Deploy on Mini]
```

See the [release procedure](../how-to/deployment.md) for the checks and rollback steps.
I use the Proxmox web interface and Ansible across sites. Terraform currently
manages resources in Vietnam. See [who manages each resource](management.md).

### Recover locally or off site

```mermaid
flowchart TB
    Data[(Mini guest storage)] -.-> Replica[(Ryzen replica)]
    Replica -.-> Local[Local recovery guests]
    Data -.-> Backup[(Canada backup history)]
    Backup -.-> Restore[Isolated restore on Lenovo]
```

- **Vietnam** — Test replication, available capacity and fencing before enabling
  automatic recovery. The location of the [independent quorum vote](compute.md#ha-and-quorum-topology) is undecided.
- **Canada** — Off-site backups require approval. Copy versions asynchronously.
  Verify the restored service and isolate the previous writer before approving
  a DNS switch to the Canada tunnel. Follow the [incident procedure](../how-to/recovery.md#incident-procedure).

### Monitor from outside Vietnam

A proposed monitoring guest on Lenovo would check the public endpoint
and send alerts by SMTP or REST to verified recipients. It still needs approval.
An optional scheduled Cloudflare Worker could send a second check and
limited notifications. Exhausting its quota would only silence that check.

See [monitoring](observability.md), [failure scenarios](reliability.md#failure-scenario-matrix)
and the [roadmap](../roadmap.md).
