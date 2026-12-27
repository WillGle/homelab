# Kepler — Private Cloud

Kepler is my Proxmox homelab. I host applications in Vietnam and plan to use a third machine in Canada for off-site backups.

[Tour the lab](docs/src/overview.md) · [Owner handbook](docs/src/operations.md) · [Service catalog](docs/src/inventory/services.md)

| Domain | Responsibility |
| --- | --- |
| [`infra/`](infra/) | Stable inventory, Proxmox guest provisioning, OS configuration and discovery |
| [`platform/`](platform/README.md) | Shared identity, secrets, logging, dashboard and backup candidates |
| [`apps/`](apps/README.md) | Application deployment boundaries and integration |
| [`docs/`](docs/src/overview.md) | Architecture, operation, evidence and decisions |
| [`tests/`](tests/README.md) | Offline verification, live checks and reliability exercises |

Run `just` for available commands. For tools, local credentials and first
checks, see [Getting started](docs/src/getting-started/setup.md). Review the
[Terraform migration report](docs/src/how-to/terraform-migration.md) before
using existing production state with the relocated VN root.
