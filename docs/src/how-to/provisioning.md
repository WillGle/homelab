# Provisioning and maintenance

```mermaid
flowchart LR
    Inventory["Canonical identity and placement"] --> Review["Review guest, ownership and recovery"]
    Review --> Plan["Scoped plan · private inputs and state"]
    Plan --> Gate{"Expected actions approved?"}
    Gate -->|no| Reconcile["Reconcile and replan"]
    Gate -.->|approved change| PVE["Provision guest using Terraform"]
    PVE -.-> Config["Configure approved guest with Ansible"]
    Config --> Verify["Verify service and backups in Proxmox and externally"]
    Verify --> Record["Record change and recovery evidence"]
```

Solid arrows describe review and verification. Dashed arrows require separately
authorized production changes.

1. Identify the guest, host, purpose and data dependencies in the [workload
   reference](../reference/workloads.md). Verify state ownership and backup
   readiness. Follow the [migration procedure](terraform-migration.md) for
   existing state. Review guest starts and DNS changes before applying a broader plan.
2. Use `just plan vn /absolute/path/to/state /absolute/path/to/variables.tfvars`
   to review provisions or updates. Exit 2 means changes were found. Review
   each action before authorizing execution in the approved root.
3. After separately approving a configuration change, run
   `just configure vn <guest> baseline <private-connections>` or select
   `docker` for a Docker-group guest. These recipes target one declared guest and check its remote hostname before changes.
   Verify the SSH host key and confirm the playbook with `--list-hosts`
   when preparing an equivalent direct invocation.
4. Check the guest and services in the Proxmox Web UI, verify routing and
   health externally and record operator, commit, affected guest, timestamps
   and recovery point. Use a fresh plan or the [recovery runbook](recovery.md)
   for rollback after writes or schema changes.
