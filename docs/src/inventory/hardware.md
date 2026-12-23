# Hardware and capacity

Baseline from 2026-12-11. Guest allocations and disk presence checked on 2026-12-23. Edit `infra/inventory/catalog.yml` and run `just inventory-build`.

Totals include stopped guests. Running RAM adds the limits of running guests. Disk totals count virtual sizes. Check actual use before placing a guest.

| Host | Site | Model | CPU | Installed GB | vCPU / threads | RAM assigned / usable GiB | Running RAM GiB | Guest disks GiB |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pve-mini | vn | HP EliteDesk 800 G3 | i5-6500T | 16 | 14 / 4 | 19.5 / 15.5 | 15.5 | 227 |
| pve-hp-ryzen | vn | HP EliteDesk 705 G4 | Ryzen 5 PRO 2400GE | 24 | 7 / 8 | 12 / 22.4 | 8 | 80 |
| pve-lenovo-m920q | ca | Lenovo M920q | i5-8500T | 16 | 0 / 6 | 0 / 15.46 | 0 | 0 |

See [components and the on-demand GPU machine](../reference/hardware.md) and [disk assignments](storage.md).
