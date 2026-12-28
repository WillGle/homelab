# Network access

Baseline from 2026-12-11. Guest allocations and disk presence checked on 2026-12-23. Edit `infra/inventory/catalog.yml` and run `just inventory-build`.

Host settings come from the Ansible inventory. Each bridge uses nic0. Keep addresses and credentials in private connection files.

| Host | Bridge | Address method | Family |
| --- | --- | --- | --- |
| pve-mini | vmbr0 | dhcp | inet |
| pve-hp-ryzen | vmbr0 | static | inet |
| pve-lenovo-m920q | vmbr0 | static | inet6 |

See [guest address modes](compute.md), [service ports](services.md) and [listeners and routes](../reference/network.md).
