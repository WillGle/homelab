# How the lab works

I run each Proxmox host independently. A **guest** is a virtual machine
or Linux container running on a host.

## Network

```mermaid
flowchart TD
    Internet --> Tunnel[Cloudflare Tunnel]
    Tunnel --> Gateway[Gateway on Mini]
    Gateway --> Guests[Live guests on Mini]
    Admin[My workstation] --> Private[Private LAN or Tailscale]
    Private --> Mini
    Private --> Ryzen
    Admin --> VPN[Tailscale]
    VPN --> Lenovo[Lenovo in Canada]
```

Public traffic enters through the gateway container on Mini.
I use a private connection to manage Proxmox. Each host connects its
guests to the physical network through a bridge called `vmbr0`.

## Storage

Each host keeps guest disks on its own SSD. Moving a guest between hosts
means moving its data too. The [disk inventory](inventory/storage.md)
shows which guests share a disk.

## What happens if a machine fails?

| Failure | Impact |
| --- | --- |
| Mini stops | The gateway and live guests go offline together. |
| Ryzen stops | Testing, local backup jobs and backup checks on Ryzen stop. |
| The Vietnam gateway fails | Both hosts can lose internet access. |

Ryzen can run a restore drill. It doesn't take over automatically.
See [backup coverage](concepts/backup-and-dr.md) before relying on a copy.
