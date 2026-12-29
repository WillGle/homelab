# Read the inventory

Start with the host, then follow a guest to its disk and network.

1. Check [host capacity](hardware.md). Assigned memory includes stopped guests.
2. Find the [guest ID](compute.md) on that host. The same ID can appear on another host.
3. Match its storage pool to a [physical disk](storage.md).
4. Check the [network bridge](network.md), [listening ports](services.md) and [public routes](releases.md).

A listening port alone doesn't tell you who can reach it.

## Update the inventory


Run these commands from the repository root with the tools in the [setup guide](../getting-started/setup.md).

### Run discovery and rebuild the pages

1. Run `just inventory-discover vn /private/connections.yml`. Use `ca` for Canada.
2. Run `just inventory-drift /path/to/logs` with the directory printed by discovery.
3. Review differences against the deployment files. Check disk identity, service ports and dependencies separately. Keep raw logs private.
4. Update `infra/inventory/catalog.yml` after review. Advance the snapshot date only after checking both sites.
5. Run `just inventory-build`, then `just inventory-check` and `just docs`. Commit the catalog and generated pages together.

### What the drift check covers

The drift check reads only the hosts in the supplied directory. It compares guest presence, state, CPU, memory, root size and storage pool. It also checks LXC mounts and known LXC network modes. A difference or an incomplete required section returns a nonzero exit code. The check never changes a host or the catalog.

## Where to edit

- Keep site membership and intended host network settings in `infra/inventory/hosts.yml`.
- Keep reviewed hardware, guest allocations and service links in `catalog.yml`. Use stable keys. A service targets a guest key or a host name. Each guest points to a disk that identifies its host and pool. The current model assumes all guest volumes use one pool.
- Use `apps/<name>/app.yml` for deployment ownership, the pinned image, limits, health checks, routes, secret references and recovery. Keep host allocations in the catalog. The generator checks the two files for differences.
- Keep proposed placements in the [resource plan](../reference/workloads.md#resource-allocation-plan). Exclude them from capacity totals.
- Keep dated measurements in [discovery evidence](../reference/discovery-evidence.md). Check the date before using an older table.
