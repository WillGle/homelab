# Observability

**Purpose and scope.** Owns metrics, logs, probes and alert delivery. **OBSERVED** Prometheus and Grafana on 103 and Prometheus target/API results at 2026-11-29 05:06 UTC. **PROPOSED** independent detection and notification. See [failure scenarios](reliability.md) and [observability ADR](../decisions/ADR-006-protection.md).

## Observability architecture

**Current and proposed · signal paths and monitoring failure domains.** Solid paths are deployed. Dotted paths are proposed.

```mermaid
flowchart LR
    subgraph VN["Vietnam"]
        subgraph M["Mini · shared outage boundary"]
            N["Host metrics exporter"] --> P["103 · Prometheus"]
            P --> G["103 · Grafana"]
            S["SMART scrape · down at sample"] --> P
            W["Workload and backup health"] -.-> P
            P -.-> A["Candidate alert routing"]
        end
    end
    subgraph CA["Canada"]
        L["Lenovo · proposed independent probe"]
    end
    L -.->|"Public HTTPS"| CF["Cloudflare and production"]
    A -.-> O["Operator"]
    L -.->|"Independent notification"| O
```

Prometheus self-scrape and Mini node scrape were up. Mini SMART scrape was down. No active Alertmanager was returned. Persistent independent probing, alert delivery, retention, central logs and coverage of Ryzen/Lenovo are UNKNOWN. The discovery HTTPS request from Lenovo was a one-off test. Target signals are public journey health, resource pressure, mounts, backup age, restore rehearsal age and alert delivery health. Verify both outage and recovery notifications independently of the failed site.
