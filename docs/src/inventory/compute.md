# Guest allocations

Baseline from 2026-12-11. Guest allocations and disk presence checked on 2026-12-23. Edit `infra/inventory/catalog.yml` and run `just inventory-build`.

Sizes are in GiB. Mini keeps a stopped rollback copy of CT 106. Ryzen runs staging.

| Guest key | Host | Type | ID | State | vCPU | RAM | Root | Extra mounts | Disk | IPv4 mode |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| draw | pve-mini | lxc | 111 | running | 1 | 1 | 8 | /srv/draw 1 | corsair | dhcp |
| gateway | pve-mini | lxc | 100 | running | 2 | 2 | 16 | — | corsair | static |
| runner | pve-mini | lxc | 102 | running | 2 | 3 | 20 | — | corsair | dhcp |
| metrics | pve-mini | lxc | 103 | running | 2 | 2 | 20 | — | corsair | dhcp |
| media | pve-mini | lxc | 104 | running | 1 | 1.5 | 10 | /music 4 | corsair | dhcp |
| rollback | pve-mini | lxc | 106 | stopped | 3 | 4 | 20 | — | corsair | dhcp |
| stage | pve-hp-ryzen | lxc | 106 | running | 2 | 4 | 20 | — | evo | dhcp |
| restore | pve-hp-ryzen | lxc | 107 | stopped | 3 | 4 | 20 | — | evo | isolated |
| production | pve-mini | lxc | 108 | running | 3 | 6 | 128 | — | corsair | dhcp |
| platform | pve-hp-ryzen | qemu | 110 | running | 2 | 4 | 40 | — | evo | unknown |

See [services](services.md), [disks](storage.md) and [ownership and placement history](../reference/workloads.md).
