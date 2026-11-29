# Research Hub

Research Hub has a dedicated guest and separate data mounts. Terraform owns the
declared guest lifecycle and Ansible owns the guest's base OS and Docker
installation. See the [workload map](../../docs/src/reference/workloads.md) and
[storage reference](../../docs/src/reference/storage.md). Recover the research
dataset independently of current OpenBranch production. The application deploy
specification and backup readiness remain unknown.
