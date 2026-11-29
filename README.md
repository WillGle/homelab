# Plank Platform

Plank is a Proxmox infrastructure platform spanning Vietnam and Canada.
Start with the [platform diagrams](docs/src/concepts/platform.md) or the
[documentation index](docs/src/SUMMARY.md).

| Domain | Responsibility |
| --- | --- |
| [`infra/`](infra/) | Stable inventory, Proxmox guest provisioning, OS configuration and discovery |
| [`apps/`](apps/README.md) | Application deployment boundaries and integration |
| [`docs/`](docs/src/overview.md) | Architecture, operation, evidence and decisions |
| [`tests/`](tests/README.md) | Offline verification, live checks and reliability exercises |

Run `just` for available commands. For tools, local credentials and first
checks, see [Getting started](docs/src/getting-started/setup.md). Review the
[Terraform migration report](docs/src/how-to/terraform-migration.md) before
using existing production state with the relocated VN root.
