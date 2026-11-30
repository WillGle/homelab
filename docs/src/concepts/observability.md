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
**IMPLEMENTED · configuration. BLOCKED_APPROVAL · deployment.**
The [Canada Terraform root](../../../infra/terraform/stacks/ca/) plans a
checksum-pinned Debian 13 template and unprivileged `monitoring-ca-01`
(Lenovo VMID 100, 1 vCPU, 1 GiB RAM and 8 GiB `local-lvm`). An isolated
plan contains two creates. Read-only Lenovo checks found the ID available,
13 GiB of available RAM and approximately 141 GiB of thin storage free.
Guest IPv6 router advertisements, DNS and package access require live
verification after creation. Read-only inspection on 2026-11-30 confirmed
VMID 100 was still absent on Lenovo.

**VERIFIED · local Debian package rehearsal.** Prometheus ingested good
and bad samples from an IPv6 TLS fixture and discovered the local
Alertmanager. A cached 200 and a 200 missing the application marker both
failed the probe. Restoring the fresh response and marker recovered it.
Live Lenovo deployment and external alert delivery remain pending.

`just configure-ca-monitoring /private/connections.ini` uses the Lenovo
management connection and Proxmox console. It installs the three services
with loopback listeners and removes guest SSH. The controller needs the
pinned Ansible collections, Paramiko and a verified SSH host key for the
private Lenovo endpoint in the overlay. Prometheus retains up to 32 days
or 1 GB of time-series blocks. Alertmanager receives and groups alerts
locally pending a verified external receiver. The play waits for a recorded
successful OpenBranch read. VN monitoring 103 is outside the play scope.

The external job samples once per minute with IPv6, verified TLS, status
200, a database-backed response marker and a cache result of `DYNAMIC`,
`BYPASS` or `MISS`. Ingested `probe_success` samples distinguish good
and failed reads. Count missing intervals separately using the expected
minute count and actual samples. At least 30 days of coverage plus
authenticated checks are needed to assess the end-to-end target. Test
failure and recovery delivery later using an isolated failing target.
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
