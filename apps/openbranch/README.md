# OpenBranch

The [OpenBranch repository](https://github.com/WillGle/open-branch) owns source, build, migrations and release workflow.
Plank owns placement, runtime configuration and ingress/data-protection
integration. See the [observed workload map](../../docs/src/reference/workloads.md)
and [release procedure](../../docs/src/how-to/deployment.md).

Keep staging and production datasets and credentials separate. Promote the same
staging-validated immutable image after production approval. Record the previous
image and database/originals recovery point before changes. The app checkout's
release guide predates the observed placement, so verify the live revision and
release mechanism before executing that guide. No deployment recipe is
available from this bundle.
