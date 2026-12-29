# Kepler Homelab

**[Overview](docs/src/overview.md) • [Get started](docs/src/getting-started/setup.md) • [Maintenance](docs/src/operations.md)**

I use Proxmox to run a homelab across two sites. Mini runs my live guests
in Vietnam. Ryzen gives me a place to test changes and restore backups.
I plan to keep off-site backups on Lenovo in Canada.

## Repository

| Directory | What's inside |
| --- | --- |
| [infra](infra/) | Host inventory, Terraform and Ansible |
| [docs](docs/src/SUMMARY.md) | Setup, architecture and recovery guides |
| [tests](tests/README.md) | Local checks, live checks and recovery drills |
| [platform](platform/README.md) | Shared tools |
| [apps](apps/README.md) | Workload definitions |

Run `just` to list commands. Run `just docs` to build the handbook at
`docs/book/index.html`.

Before planning changes to existing guests in Vietnam, check the
[Terraform state migration](docs/src/how-to/terraform-migration.md).
