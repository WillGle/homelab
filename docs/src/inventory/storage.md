# Disk assignments

Baseline from 2026-12-11. Guest allocations and disk presence checked on 2026-12-23. Edit `infra/inventory/catalog.yml` and run `just inventory-build`.

The last column lists services with guest volumes on each disk. A host boot disk failure can also stop every guest on that host.

| Disk ID | Host last seen | Model | Raw GiB | Pool or status | Direct guest services |
| --- | --- | --- | --- | --- | --- |
| corsair | pve-mini | Corsair Force LS | 223.57 | mini-sata | excalidraw, draw-files, ingress, openbranch, runner, grafana, prometheus, navidrome, music-upload |
| samsung128 | pve-mini | Samsung MZVPW128 | 119.24 | local-lvm | — |
| wd160 | pve-mini | WD1600BEVS | 149.1 | archive-160 unmounted | — |
| wd500 | pve-mini | WD5000LPCX | 465.76 | archive-500a unmounted | — |
| hitachi | pve-mini | HTS545050A7E380 | 465.76 | archive-500b unmounted | — |
| evo | pve-hp-ryzen | Samsung 860 EVO | 465.76 | local-lvm | openbranch-stage, opencloud-stage, opencloud-sso, forgejo, zot, kanidm |
| seagate | pve-hp-ryzen | ST1000LM024 | 931.5 | backup-1tb present and unmounted | — |
| samsung256 | pve-lenovo-m920q | Samsung MZ7LH256 | 238.47 | local-lvm | — |

See [volume sizes](compute.md) and [disk health and backup storage](../reference/storage.md).
