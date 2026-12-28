# Owner handbook

For an outage, start with the [incident procedure](how-to/recovery.md#incident-procedure).
For a restore drill, use the [OpenBranch backup and isolated restore guide](how-to/recovery.md#openbranch-backup-and-isolated-restore).

## Find a service

Start with the [service catalog](inventory/services.md) to identify the host
and guest. Check [routes](inventory/releases.md) and
[listener ports](reference/network.md#mini-and-ryzen-service-ports) before testing access.

## Make a change

- **New workstation** — Run the [local checks](getting-started/setup.md). Keep the existing `plank` names in paths, service IDs and environment variables.
- **Infrastructure** — [Discover the site](how-to/discovery.md), review [who manages each resource](concepts/management.md) and check the [VN state migration](how-to/terraform-migration.md) before [provisioning](how-to/provisioning.md).
- **Application** — Follow the [release procedure](how-to/deployment.md). For changes that must keep OpenBranch online, use the [phased rollout](kepler-rollout.md).
- **Inventory** — [Update the source catalog and regenerate the tables](inventory/overview.md).

## Review the lab

Use the Proxmox web UI to inspect the hosts. Compare live state with the
[December 2026 baseline](baseline.md) and check [known gaps](reference/gap-analysis.md)
before planning work. The [roadmap](roadmap.md) tracks outstanding tasks.
