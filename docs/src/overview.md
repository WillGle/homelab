# Kepler Homelab

**[Hardware](#hardware) • [Get started](#get-started) • [Roadmap](roadmap.md)**

I run Kepler on two small PCs at home in Vietnam. I use one for daily work
and the other to try changes and practice restoring backups.

## Hardware

| Host | Model | RAM | Role |
| --- | --- | --- | --- |
| Mini | HP EliteDesk 800 G3 | 16 GB | Live guests and public gateway |
| Ryzen | HP EliteDesk 705 G4 | 24 GB | Testing, monitoring and local backups |
| Lenovo | ThinkCentre M920q | 16 GB | Planned off-site backups in Canada |

All three run Proxmox. Mini and Ryzen share a network gateway.
If Mini fails, I have to restore its guests manually. If the whole site
goes offline, I lose access to both machines.

## How I manage the lab

- **Proxmox** runs virtual machines and Linux containers.
- **Terraform** creates the guests I manage as code in Vietnam.
- **Ansible** checks the hosts and configures guests.
- **Tailscale** gives me private access when I'm away from home.

## Get started

1. [Set up a workstation](getting-started/setup.md) and run the local checks.
2. [Check a site](how-to/discovery.md) without changing it.
3. [Compare the results with the inventory](inventory/overview.md).

For a tour, start with [how the machines connect](architecture.md).
For an outage, go straight to [recovery](how-to/recovery.md#incident-procedure).
