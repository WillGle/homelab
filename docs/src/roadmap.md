# Roadmap

My first priority is to recover the lab if a disk or host fails.
The [December 2026 baseline](baseline.md) records what I tested.

## Next

- [ ] Review the [network differences](how-to/provisioning.md#reconcile-a-proxmox-node-network) on Mini and Ryzen.
- [ ] Check the identity and health of Ryzen's 1 TB disk. Verify the [USB disk copies](reference/storage.md) before formatting anything.
- [ ] Restore the gateway and a live guest together. Measure how long recovery takes.
- [ ] Check backup retention and [alerts](concepts/observability.md) after a reboot.
- [ ] Rehearse the [Terraform migration](how-to/terraform-migration.md) and confirm the plan makes no changes.

## Later

- [ ] Measure [spare capacity](reference/workloads.md#resource-allocation-plan) with a restored guest running.
- [ ] Test how to [replace a host](how-to/provisioning.md#enroll-or-replace-a-node) using the [recovery kit](how-to/recovery.md#independent-bootstrap-kit).
- [ ] Test monitoring from Canada and restore an off-site backup on Lenovo.
- [ ] Before enabling automatic failover, test [quorum and fencing](concepts/compute.md) during a network outage.

See [open questions](reference/gap-analysis.md) and [security fixes](security/remediation.md)
for the checks behind this list.
