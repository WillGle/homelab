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

## Disposable host installation

Use the [native bundle procedure](../../docs/src/how-to/provisioning.md#provision-one-bare-metal-candidate)
with a synthetic canonical lab candidate. Configure UUID
`4d36e96e-e325-11ce-bfc1-08002be10318`, NIC MAC
`02:00:00:00:00:01`, disk selector `ID_SERIAL_SHORT=PLANKLAB0001`,
transport `sata`, address `10.0.2.15/24`, gateway `10.0.2.2` and DNS
`10.0.2.3`. Use dedicated disposable credentials.

```sh
bash tests/reliability/boot-proxmox-lab.sh /private/bundle normal
```

The harness starts QEMU with new disposable disk files, read-only bundle
inputs and restricted user networking. At the console run the runbook's
debug handoff using the read-only USB image. After installation, unmount
the bundle source in the post-install debug shell and select the installed
SATA disk from the VM's boot menu if required. Keep the guest running to
check first boot. Repeat in new VMs with `missing-disk`,
`ambiguous-disk`, `wrong-dmi` and `wrong-nic`. The answer must remain
unavailable on each negative run. Record the console output and measure
installation and first-boot readiness individually. To exercise controller
SSH and time synchronization, use a separately authorized isolated lab
LAN and trusted local time source with test-only credentials. Repeat
the Ansible play, interrupt and resume first boot, and test unreachable
management, wrong host key and incomplete network configuration.

For a disposable cluster rehearsal use independent guests with unique
hardware profiles, a dedicated isolated Corosync network, and no route
to production. Follow [enrollment](../../docs/src/how-to/provisioning.md#enroll-or-replace-a-node)
and the LXC relocation checks above. Record health and votes before and
after join, native migration and removal. Test a failed join with the
candidate held out of placement and a separate restore when the original
guest is unavailable. The single-host QEMU harness covers the installation
inputs for this exercise.

For cold-cache OpenBranch evidence, append `--cold-cache` to the restore
command and point `DOCKER_HOST` to a dedicated, initially empty Unix
socket engine on an isolated recovery host. The script verifies the
archive checksums and loads all three archives before creating containers.
Retain the proof that the engine was empty, capture load and restore
durations, and discard the lab engine after the test.
