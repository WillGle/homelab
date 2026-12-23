# Kepler — Private Cloud

Find [services and hardware](docs/src/inventory/overview.md) or [look up a service](docs/src/inventory/services.md).

Kepler runs on Proxmox hosts in Vietnam and Canada. The goal is to keep workspaces and data on the servers so you can work from any approved device.
Start with the [platform diagrams](docs/src/concepts/platform.md) or the
[documentation index](docs/src/SUMMARY.md).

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
