# Observability architecture

## Quick check

Local Prometheus and Grafana provide collection and dashboards. The target adds central alert routing and an independent probe in Canada. The probe and its alert delivery need to work when the Vietnam site is unavailable.

```mermaid
flowchart LR
    Nodes["Node and storage metrics"] --> Prom["Prometheus · Vietnam"]
    Prom --> Grafana["Grafana"]
    Apps["Workload health"] -.-> Prom
    Backup["Backup freshness and restore checks"] -.-> Prom
    Prom -.-> Alert["Alertmanager"]
    Alert -.-> Ops["Operator"]
    Probe["Independent probe · Canada"] -.->|"Public HTTPS"| Edge["Public edge"]
    Probe -.->|"Independent notification"| Ops
```

| Signal | What to verify |
|---|---|
| Public reachability | TLS and the expected response from outside the local site. |
| Host and storage capacity | Node health, SSD and thin-pool usage, and availability of required mounts. |
| Workload health | Readiness, restarts and the main background processes where applicable. |
| Recovery readiness | Age of the latest successful backup at each destination and date of the last successful restore rehearsal. |

Test alert delivery with a controlled failure and check that recovery also clears the condition. Use workload-specific thresholds. [Backup and recovery](backup-and-recovery-architecture.md)
