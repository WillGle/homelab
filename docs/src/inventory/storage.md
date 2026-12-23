# Disk assignments

Baseline from 2026-12-11. Guest allocations and disk presence checked on 2026-12-23. Edit `infra/inventory/catalog.yml` and run `just inventory-build`.

A host boot disk failure can stop every guest on that host, including guests whose data is on another pool.

| Disk ID | Host last seen | Model | Raw GiB | Pool or status | Guest volumes |
| --- | --- | --- | --- | --- | --- |
| corsair | pve-mini | Corsair Force LS | 223.57 | mini-sata | CT 100, 102, 103, 104, 106, 108, 111 |
| samsung128 | pve-mini | Samsung MZVPW128 | 119.24 | local-lvm | — |
| wd160 | pve-mini | WD1600BEVS | 149.1 | archive-160 unmounted | — |
| wd500 | pve-mini | WD5000LPCX | 465.76 | archive-500a unmounted | — |
| hitachi | pve-mini | HTS545050A7E380 | 465.76 | archive-500b unmounted | — |
| evo | pve-hp-ryzen | Samsung 860 EVO | 465.76 | local-lvm | CT 106, CT 107, VM 110 |
| seagate | pve-hp-ryzen | ST1000LM024 | 931.5 | backup-1tb present and unmounted | — |
| samsung256 | pve-lenovo-m920q | Samsung MZ7LH256 | 238.47 | local-lvm | — |

See [volume sizes](compute.md) and [disk health and backup storage](../reference/storage.md).
