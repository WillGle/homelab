# Guest allocations

Baseline from 2026-12-11. Guest allocations and disk presence checked on 2026-12-23. Edit `infra/inventory/catalog.yml` and run `just inventory-build`.

Sizes are in GiB. Mini keeps the original CT 106 stopped as a rollback copy. Ryzen runs the current staging guest.

| Guest | Host | Type | ID | State | Role | vCPU | RAM | Root | Extra mounts | Disk | IPv4 mode |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ingress | pve-mini | lxc | 100 | running | Shared ingress | 2 | 2 | 16 | — | corsair | static |
| runner | pve-mini | lxc | 102 | running | CI runner | 2 | 3 | 20 | — | corsair | dhcp |
| monitoring | pve-mini | lxc | 103 | running | Shared metrics and dashboards | 2 | 2 | 20 | — | corsair | dhcp |
| auxiliary | pve-mini | lxc | 104 | running | Auxiliary workload | 1 | 1.5 | 10 | data volume 4 | corsair | dhcp |
| rollback | pve-mini | lxc | 106 | stopped | Rollback copy | 3 | 4 | 20 | — | corsair | dhcp |
| production | pve-mini | lxc | 108 | running | Production workload | 3 | 6 | 128 | — | corsair | dhcp |
| service | pve-mini | lxc | 111 | running | Auxiliary service | 1 | 1 | 8 | data volume 1 | corsair | dhcp |
| staging | pve-hp-ryzen | lxc | 106 | running | Staging workload | 2 | 4 | 20 | — | evo | dhcp |
| restore | pve-hp-ryzen | lxc | 107 | stopped | Isolated restore check | 3 | 4 | 20 | — | evo | isolated |
| platform | pve-hp-ryzen | qemu | 110 | running | Platform staging | 2 | 4 | 40 | — | evo | unknown |

See [disks](storage.md) and [ownership and placement history](../reference/workloads.md).
