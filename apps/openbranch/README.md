# OpenBranch

The [OpenBranch repository](https://github.com/WillGle/open-branch) owns source, build, migrations and release workflow.
Kepler owns placement, runtime configuration and ingress/data-protection
integration. The operator owns the current Proxmox lifecycle of 106 and 108.
Terraform adoption is held at the failed replacement check. Ansible owns the
private production capture and has no live reconcile play for either guest.
See the [observed workload map](../../docs/src/reference/workloads.md) and
[release procedure](../../docs/src/how-to/deployment.md).

Keep staging and production datasets and credentials separate. Promote the same
staging-validated immutable image after production approval. Record the previous
image and database/originals recovery point before changes. The app checkout's
release guide predates the observed placement. Its authoritative CI builds
and runs tests. A staging-to-production promotion integration still needs
an approved app release workflow.

For the deployed candidate, the capture records exact running image IDs,
the Compose inputs, required private settings and the data point. Use
`just backup`, `just verify-backup` and the executable
[isolated restore](../../docs/src/how-to/recovery.md#openbranch-backup-and-isolated-restore)
to rehearse rebuilding the runtime without fetching a mutable tag or
reusing production credentials on the rehearsal target.
