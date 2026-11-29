# Homelab architecture

Baseline checked on **2026-11-29**. Start here for the three-node layout and use the table to find the design for each responsibility.

```mermaid
flowchart LR
    Users["Users"] --> Edge["Public edge"]
    Edge --> Mini["Mini · Vietnam<br/>Primary workloads"]
    Mini -->|"Verified recovery point"| Ryzen["Ryzen · Vietnam<br/>Backup and recovery"]
    Ryzen -.->|"Planned off-site copy"| Lenovo["Lenovo · Canada<br/>Disaster recovery"]
```

Solid arrows show a path that has been used. Dashed arrows show a planned path.

| Question | Document |
|---|---|
| How do the sites fit together? | [Platform architecture](platform-architecture.md) |
| Which workloads belong on each node? | [Node and workload placement](node-and-workload-placement.md) |
| How does traffic enter the platform? | [Network and ingress](network-and-ingress.md) |
| What addresses, interfaces and link paths are in use now? | [Network baseline](network-baseline.md) |
| Which disks hold live data and shared files? | [Storage architecture](storage-architecture.md) |
| How do we recover from a node or site failure? | [Backup and recovery](backup-and-recovery-architecture.md) |
| How do changes get tested and deployed? | [Deployment architecture](deployment-architecture.md) |
| How does an operator find out about a failure? | [Observability architecture](observability-architecture.md) |
| Where are the access and trust boundaries? | [Security architecture](security-architecture.md) |
