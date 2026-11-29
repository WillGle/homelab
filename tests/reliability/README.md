# Reliability exercises

Each rehearsal needs an approved target and window, a validated recovery point,
measurement start/end timestamps and an abort/return procedure. Start with an
isolated restore and measure the recovered data timestamp and service recovery
time against the workload's RPO and RTO. See the [failure scenario
matrix](../../docs/src/concepts/reliability.md#failure-scenario-matrix) and
[recovery procedure](../../docs/src/how-to/recovery.md).

Schedule host failure, ingress failure, quorum loss, WAN partition, application
rollback and geographic recovery separately. For stateful tests, verify the
original writer is fenced before allowing the recovery writer. Keep the
fixture, result, infrastructure revision and incident timeline with the test
record. Use protected storage for operational logs.

Run the [disposable OpenBranch restore](../../docs/src/how-to/recovery.md#openbranch-backup-and-isolated-restore)
with `bash tests/reliability/restore-openbranch.sh POINT IMAGE_DIRECTORY`
on a local Docker engine. It checks the restored role/data
archive, database/originals correspondence, a database write and a DB-backed
web request using only the isolated containers.

## LXC provider relocation

Use a dedicated Terraform root and credentials for an expendable cluster.
Provision one LXC with a VMID between 9000 and 9999 and record the initial
state ID. In an authorized lab window, move the LXC through each migration,
native failover, original-node unavailable and failback case. Use a
reachable cluster endpoint that survives failure of the original node.
At each stage compare with the native API, then run a fresh plan and assert
its JSON without applying it:

```sh
terraform plan -out=isolated.tfplan
terraform show -json isolated.tfplan > isolated-plan.json
python3 /path/to/homelab/tests/reliability/check-lxc-relocation.py isolated-plan.json 9001 ACTUAL_NODE
```

Repeat after importing the moved guest into a fresh disposable state. API
errors, missing resources, identity changes, updates and replacements
fail the exercise. Keep the private plans outside Git.
