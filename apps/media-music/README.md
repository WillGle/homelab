# Media and music

The media guest and its observed storage are recorded in the [workload
map](../../docs/src/reference/workloads.md) and
[storage reference](../../docs/src/reference/storage.md). Terraform owns the
declared guest lifecycle and Ansible covers its base OS and Docker. Resolve the
media-volume and stopped-state discrepancies before changing deployment.
