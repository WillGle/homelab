# Maintain the lab

> **Outage?** Follow the [incident procedure](how-to/recovery.md#incident-procedure).
> Keep the old guest isolated before starting another copy that can write data.

## Before a change

1. [Check the site](how-to/discovery.md). Match the host, guest ID and disk to the [inventory](inventory/overview.md).
2. Check [which tool manages the resource](concepts/management.md).
3. Find a recent backup and confirm you can restore it.

## Common tasks

| Task | Guide |
| --- | --- |
| Update host records | [Refresh the inventory](inventory/overview.md#update-the-inventory) |
| Change a guest | [Review the plan and configure the guest](how-to/provisioning.md#review-and-configure-a-guest) |
| Change a bridge | [Check the host network](how-to/provisioning.md#reconcile-a-proxmox-node-network) |
| Replace hardware | [Install](how-to/provisioning.md#provision-one-bare-metal-candidate) and [enroll a node](how-to/provisioning.md#enroll-or-replace-a-node) |
| Practice recovery | [Restore a backup in isolation](how-to/recovery.md#test-a-restore-in-isolation) |

## After a change

Check the guest in Proxmox, test access from another machine and confirm
the next backup is scheduled. Record what changed and how to undo it.
