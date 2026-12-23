# Infrastructure inventory

Use [guest allocations](compute.md) to check memory, mounts and placement.
Use [disk assignments](storage.md) to see which guests depend on each disk.
Check [host capacity](hardware.md) before moving a guest. Use the
[network access](network.md) summary for host bridge settings.

## Update the inventory

Run these commands from the repository root with the tools in the [setup guide](../getting-started/setup.md).

1. Run `just inventory-discover vn /private/connections.yml`. Use `ca` for Canada.
2. Run `just inventory-drift /path/to/logs` with the directory printed by discovery.
3. Review differences against the deployment files. Check disk identity, host networking and guest dependencies separately. Keep raw logs private.
4. Update `infra/inventory/catalog.yml` after review. Advance the snapshot date only after checking both sites.
5. Run `just inventory-build`, then `just inventory-check` and `just docs`. Commit the catalog and generated pages together.

The drift check reads only the hosts in the supplied directory. It compares
guest presence, state, CPU, memory, root size and storage pool. It also
checks LXC mounts and known LXC network modes. A difference or an incomplete
required section returns a nonzero exit code. The check never changes a host
or the catalog.

## Where to edit

- Keep site membership and intended host network settings in `infra/inventory/hosts.yml`.
- Keep reviewed hardware, guest allocations and placement in `catalog.yml`. Use stable keys. Each guest points to a host and a disk identifying its host and pool. The current model assumes all guest volumes use one pool.
- Keep deployment ownership and workload requirements in the linked application or platform repositories. Keep host allocations in the catalog. Review differences between local declarations and observed state before applying changes.
- Keep proposed placements in the [resource plan](../reference/workloads.md#resource-allocation-plan). Exclude them from capacity totals.
- Keep dated measurements in [discovery evidence](../reference/discovery-evidence.md). Check the date before using an older table.
