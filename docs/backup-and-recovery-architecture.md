# Backup and recovery architecture

## Quick check

| Level | Where | State |
|---|---|---|
| Local recovery | Ryzen SSD in Vietnam | A pre-launch recovery point was restored in a test guest. |
| Scheduled local backup | Mini to Ryzen | Planned. The rehearsal establishes a restore path for one backup. |
| Site disaster recovery | Lenovo in Canada | Planned. Confirm off-site data scope, storage capacity and transfer time. |
| Offline recovery point | Removable USB | Planned for the most important data that fits. |

```mermaid
flowchart LR
    Source["Primary SSD<br/>Database, files and configuration"] --> Match["Consistent recovery point"]
    Match --> Local["Ryzen · versioned backup"]
    Local --> Test["Test restoration on Ryzen"]
    Local -.->|"Off-site copy"| Remote["Lenovo · versioned backup"]
    Remote -.->|"Restore when Vietnam is unavailable"| DR["Recovered workloads and ingress"]
    Local -.-> Offline["Selected offline point"]
```

## Restore contract

1. Capture the database and uploaded files at a consistent point. Include the workload version, deployment configuration and the recovery path for credentials and ingress.
2. Restore on the destination without exposing it to users. Test application access, file reads and writes, and the public route when it is safe to do so.
3. Measure **RPO** as the age of the recovered data and **RTO** as elapsed time until service is available. Set targets and retention by workload. Test the local failure path independently of the site failure path.
4. For cross-site recovery, verify that the old origin cannot accept writes. Move new data back before returning traffic to the primary site.

Guest backups may omit files on host bind mounts. Include those datasets separately when they are required for restore. Backup copies should remain available after a guest or node failure. [Storage](storage-architecture.md) · [Observability](observability-architecture.md)
