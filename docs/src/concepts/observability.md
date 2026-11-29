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
    P2 -.->|"Direct SMTP 465 or HTTPS REST"| MAIL["Cloudflare Email Sending · PROPOSED"]
    L -->|"Native IPv6 and TLS verified<br/>No mail sent"| MAIL
    MAIL -.->|"Verified destinations only · delivery UNKNOWN"| O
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
**PARTIAL · Canada email transport.** From the Lenovo host, native IPv6
and certificate validation passed for `smtp.mx.cloudflare.net:465`
(TLS 1.2) and `api.cloudflare.com:443` (TLS 1.3). Verify those paths from
the proposed monitoring guest. Actual send capability, entitlement and
delivery remain UNKNOWN.

Use Alertmanager's native email receiver with SMTP on 465 and implicit TLS
if the chosen version supports it and the sending domain is already onboarded.
SMTP onboarding may add bounce MX/SPF and DKIM records and requires a
separate DNS review. The REST API can reuse an existing Email Routing-only
domain for verified-destination sends. Prefer REST if SMTP onboarding
would require extra DNS records or if the chosen receiver cannot use TLS
on 465. Verify the sender domain in the dashboard and have each privately
configured operator confirm their destination address. Keep a separate
account-scoped `Email Sending: Edit` credential in the Canada secret
store. Restrict the receiver's destinations, configure Alertmanager
grouping and repeat interval, and test both failure and recovery messages
before relying on delivery. Publish dashboards through private management.
[SMTP](https://developers.cloudflare.com/email-service/api/send-emails/smtp/) ·
[Sender domains](https://developers.cloudflare.com/email-service/configuration/domains/) ·
[Verified destinations](https://developers.cloudflare.com/email-service/configuration/destination-addresses/) ·
[Free-only policy](../decisions/ADR-008-edge-free-only.md)
