# ADR-008 · Cloudflare Free-only edge

**Decision · ACCEPTED.** Keep every Kepler zone and the Workers subscription on
Free. Cloudflare provides supplementary edge services. Incremental recurring
cost, usage-based billing, paid add-ons and automatic paid upgrades are
prohibited. Domain registration and renewal fees are excluded. A metered
product with an included allowance is ineligible. Prefer a hard quota to
billable overage.

## Allowed capabilities and billing evidence

Published terms reviewed 2026-11-29. Account-specific plans, enabled products
and billing settings still need an authenticated audit. Enable a capability
only when both its published terms and the account configuration satisfy this
decision.

| Capability | Permitted Free use |
| --- | --- |
| DNS, Universal SSL, CDN, standard caching and DDoS protection | Free zone features and unmetered DDoS mitigation. [Zone plan](https://www.cloudflare.com/plans/) |
| Tunnel | Outbound-only connectors and proxied DNS records for published applications. A separate tunnel may serve the Canada recovery origin. [Published applications](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/routing-to-tunnel/) |
| WAF and rate limiting | Free Managed Ruleset, Free custom rules and one available Free rate limiting rule per zone. Review actual traffic and test affected clients before enforcement. [WAF plan availability](https://developers.cloudflare.com/waf/) |
| Turnstile | Free widgets where justified. Current allowance is 20 widgets with unlimited challenges. [Turnstile plans](https://developers.cloudflare.com/turnstile/plans/) |
| Static hosting | Static assets only, served without invoking Functions or Worker scripts. [Static asset pricing](https://developers.cloudflare.com/pages/functions/pricing/#static-asset-requests) |
| Email Routing and Email Sending | Free inbound routing. Verified-destination sends are free and exempt from sending quotas under current terms. Send infrastructure alerts, backup reports and incident or recovery notices only to verified operator destinations. Prefer authenticated SMTP or REST from the existing monitoring service. Keep credentials and recipients private. [Email pricing](https://developers.cloudflare.com/email-service/platform/pricing/) · [Workers Free change](https://developers.cloudflare.com/changelog/post/2026-11-24-email-sending-workers-free/) |
| Workers Free | Optional, non-critical automation. The published Free account limit is 100,000 requests per day, with 10 ms CPU per invocation, 50 subrequests per invocation and five Cron Triggers per account. The daily request quota resets at midnight UTC and exhaustion can return error 1027. [Workers limits](https://developers.cloudflare.com/workers/platform/limits/) · [Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/) |

Workers Paid, Cloudflare Load Balancing, Argo Smart Routing, R2, paid WAF
and bot management, paid analytics and image processing, Stream, paid
support and other billable products are outside this decision. Cloudflare
documents usage-based charges on products with included usage such as R2,
Argo and Load Balancing. [Usage-based billing](https://developers.cloudflare.com/billing/understand/usage-based-billing/)

## Workload and recovery boundaries

Production workloads use DNS and Tunnel to reach Caddy in Vietnam. Keep Workers out
of the production request path and keep critical state and infrastructure
control in Kepler. Canada is the primary independent observer and recovery
site. Any optional watchdog is scheduled-only, with Worker public routes,
`workers.dev` and preview URLs disabled. Use a fixed schedule, explicit
request deadline and bounded retries. Demonstrate deduplication and a cooldown
before enabling notifications. Failure or exhaustion affects only the
supplementary signal. Keep the watchdog deferred until these checks pass.

Restrict infrastructure email to a fixed private list of verified destinations.
Use existing services for direct delivery. Arbitrary-recipient send, a public
relay and a self-hosted SMTP service dedicated to notifications are outside
scope. Verify recipient restrictions and failure behavior before use.

Use separate tunnel identities for VN and an approved Canada origin. Same-site
replicas must reach the same ready origin. After verifying Canada readiness,
fencing the old writer and approving promotion, switch only the reviewed
proxied DNS record to the Canada tunnel. Verify DNS, TLS and application
behavior from outside the sites. Keep the prior record and ingress configuration
for rollback. After new writes, use the single-writer failback procedure.
Recovery timing includes operator response and routing convergence.
[Ingress decision](ADR-005-ingress.md) · [Recovery procedure](../how-to/recovery.md)

## Account audit and IaC boundary

1. Separately inspect every zone plan, Workers subscription, active products,
   add-ons, renewal settings, invoices, billable usage and billing settings.
   Inspect DNS, Tunnel routes, Worker and Pages bindings, WAF and rate limiting
   rules, and verified sender/recipient settings as applicable. Record only
   sanitized evidence. [Cloudflare billing dashboard](https://developers.cloudflare.com/billing/)
2. Use an independent root and protected state under the ownership boundary
   `infra/terraform/stacks/edge` once account access confirms the existing
   production DNS record and its tunnel target. Start with the single primary
   published proxied hostname record so the recovery switch has a reproducible
   owner.
   Pin the provider, match the observed name, type, target, proxy flag and
   TTL, and keep IDs, tokens and state private. Rehearse adoption with
   separate state after import approval and require a zero-change follow-up
   plan before assuming ownership. Record the previous target for rollback.
   Add the Canada Tunnel and its configuration only after account
   eligibility, an isolated origin and the recovery plan are verified. For
   connector operating configuration and credentials, use Ansible and the
   private secret store. Leave unrelated records and account products
   outside the scope.
3. Static validation allows only `cloudflare_dns_record`,
   `cloudflare_zero_trust_tunnel_cloudflared` and
   `cloudflare_zero_trust_tunnel_cloudflared_config` in that edge root.
   It rejects Cloudflare resources in other roots, non-allowlisted resources
   in the edge root, and edge modules, actions and provisioners. Review
   additional Free feature types and their settings before extending the
   allowlist. The check covers repository declarations. The separate account
   audit covers billing, active products and settings.

| Operation | Minimum scope or operator action |
| --- | --- |
| Current discovery | Existing token with Zone Read, DNS Read and Zone Settings Read for the two zones, and Cloudflare Tunnel Read on the account hosting their tunnels. Use it for the zone, DNS record, settings, tunnel, connection and remotely managed ingress inventory. If a tunnel is locally managed, inspect its operator-provided configuration |
| WAF and Worker/Pages audit, if still needed | Zone WAF Read for WAF and rate rules. Workers Routes Read for the affected zones, plus account Workers Scripts Read or Pages Read only to resolve script or Pages bindings. Prefer sanitized dashboard evidence when sufficient |
| Approved DNS switch or stale record removal | Separate short-lived DNS Edit token scoped to the affected zone. The plan must identify the single affected record and record the prior value for rollback |
| Approved same-Tunnel replica | Operator supplies the existing tunnel's run credential privately. DNS or Tunnel API edit scope is unnecessary to run a replica with unchanged routes |
| Approved Tunnel configuration or Canada Tunnel creation | Account Cloudflare One Connector: cloudflared Edit or Cloudflare Tunnel Edit as supported by the specific API/provider operation. Scope to the affected account and use only the permission needed |
| Approved Canada notifications | Account Email Sending: Edit for the SMTP or REST sender. Verify the sender and private operator destinations in the dashboard and confirm Workers Free before enabling delivery |

Use the [permission reference](https://developers.cloudflare.com/fundamentals/api/reference/permissions/)
and [Tunnel permission matrix](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/remote-tunnel-permissions/)
before issuing a credential. Review both zone Overview plans, the Workers
subscription and active routes or Pages Functions. In Manage Account →
Billing, review Subscriptions, Billable Usage, Invoices and documents,
payment and spend settings, and add-ons or renewal settings. Zero billable
usage alone does not verify fixed charges. Sanitized operator evidence
covers these checks without granting billing access to automation.
[Billing details](https://developers.cloudflare.com/billing/understand/how-billing-works/) ·
[Billable usage](https://developers.cloudflare.com/billing/manage/billable-usage/)

**PARTIAL · discovery.** Public DNS, TLS and the observed gateway mapping
are verified. The discovery credential is unavailable to the execution
session. Account plans, subscriptions, active products, add-ons, usage,
and billing remain **UNKNOWN**. The edge root is still **PROPOSED**
pending authenticated resource ownership and a scoped import review.
[Network evidence](../reference/network.md#edge-and-management-exposure)
