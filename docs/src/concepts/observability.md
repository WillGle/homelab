# Observability

**Purpose and scope.** Owns metrics, logs, probes and alert delivery. Mini
hosts Prometheus and Grafana on 103. The native IPv6 Canada public read
probe is **VERIFIED** for bounded samples. The dedicated guest and alerts
remain **BLOCKED_APPROVAL**. See [failure scenarios](reliability.md) and
[observability ADR](../decisions/ADR-006-protection.md).

## Observability architecture

**Current and proposed · signal paths and monitoring failure domains.** Solid
paths are deployed or sampled as labeled. Dotted paths require approval and
verification.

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
        L["Lenovo · verified on-demand IPv6 probe"]
        P2["Independent collector · BLOCKED_APPROVAL"]
    end
    L -->|"Public /blog sample"| CF["Cloudflare and production"]
    A -.-> O["Operator"]
    P2 -.->|"SMTP or REST"| MAIL["Email Sending · verified operators"]
    MAIL -.-> O
    W["Optional scheduled Worker"] -.->|"Supplementary probe"| CF
```

At the 14:26 UTC refresh, Prometheus readiness and Grafana health returned
200. Prometheus showed two targets up, one down and zero active
Alertmanagers. The earlier discovery identified the SMART scrape as down.
`just probe-openbranch /private/connections.ini` measures the public
DB-backed `/blog` response, TLS validation, Cloudflare cache status and
latency from Canada without logging page contents. A missing sample is
recorded as a gap in SLI coverage. The probe covers anonymous reads.
Authenticated reads, writes, originals, worker progress and notification
delivery need separate checks.

Lenovo reached Debian and the Docker Hub registry over native IPv6.
Package and registry access from the future guest remain to be tested.
The initial review scope is one unprivileged Debian LXC, 1 vCPU, 1 GiB RAM,
8 GiB on `local-lvm`, and IPv6 limited to the existing Canada bridge.
Run Prometheus, Blackbox Exporter and Alertmanager with bounded retention.
Require an independently reachable alert receiver to be chosen and tested.
Verify guest IPv6/DNS and external probe first, then send failure and recovery
alerts using a disposable failing target. Remove only the new guest and its
collector data to roll back. Leave VMID 103 in service throughout.
Cloudflare Email Sending is a candidate only for verified operator
destinations, with direct SMTP or REST preferred. Sending remains gated on
the account audit and delivery test. Publish dashboards through the private
management path. [Free-only policy](../decisions/ADR-008-edge-free-only.md)
