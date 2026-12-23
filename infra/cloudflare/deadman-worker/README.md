# Kepler dead-man Worker

External heartbeat watcher for the three always-on hypervisors
(`pve-mini`, `pve-hp-ryzen`, `pve-lenovo-m920q`). Each node POSTs to
`/hb/<node>` every 5 minutes with a per-node bearer token (only its SHA-256
hash is stored in the Worker). A cron trigger every 10 minutes emails the
operator when a node has been silent longer than `ALERT_AFTER_MINUTES`
(default 15), repeating at most hourly per incident.

State is one D1 table (`heartbeats`). Run `node test.mjs` for the offline
handler tests (fake D1, no network).

The email subject, HTML card and plain-text fallback live in
[`src/index.js`](src/index.js), in `sendAlertEmail`. Both email
transports use the same format. Run `node test.mjs` to check the
subject and UTC timestamps without sending mail. To apply a format
change, deploy the Worker to the existing Cloudflare project with its
current D1 binding, cron schedule, private recipient and secrets.

## Deploy (requires a valid Cloudflare API token)

The token in the repo root `.env` is not a valid Bearer API token, so
deployment needs a token with Workers Scripts Edit + D1 Edit on the account
(and, for alert mail, a separate account-scoped Email Sending Edit
credential — keep it separate from the deploy token).

```sh
cd infra/cloudflare/deadman-worker
export CLOUDFLARE_API_TOKEN=...          # valid account token, never commit it
npx wrangler d1 create plank-deadman     # put the returned id into wrangler.toml
npx wrangler d1 execute plank-deadman --remote --file=schema.sql
# optional fallback only: npx wrangler secret put CF_API_TOKEN  # Email Sending Edit credential
# per node: sha256 of the token file content (private), then:
npx wrangler secret put TOKEN_SHA256_PVE_MINI
npx wrangler secret put TOKEN_SHA256_PVE_HP_RYZEN
npx wrangler secret put TOKEN_SHA256_PVE_LENOVO_M920Q
# set CF_ACCOUNT_ID, ALERT_FROM (onboarded sender), ALERT_TO (verified destination)
npx wrangler deploy
```

Mail is sent through the Workers `send_email` binding (`EMAIL`, declared at
the bottom of `wrangler.toml`); calling the REST API from inside a Worker
did not deliver in practice, so the binding is the primary path and REST
remains only as a fallback when no binding is present. `wrangler.toml`
ships with empty `ALERT_TO` (a personal address, passed at deploy time via
`--var ALERT_TO:...`, never committed): the cron logs and skips sending
until it is set, so deploying first and enrolling nodes second produces
no mail spam.

## Enroll nodes

Generate per-node token files under a private directory outside Git, then
apply the node monitoring playbook with a private vars file:

```yaml
deadman_enabled: true
deadman_url: https://plank-deadman.<account-subdomain>.workers.dev
deadman_tokens_dir: /absolute/path/to/private/deadman-tokens
```

Free-plan usage at 5-minute heartbeats is ~1,000 requests/day (limit
100,000/day) plus one cron trigger. Recording heartbeats in KV would hit
the 1,000 writes/day free limit, which is why state lives in D1.

## Rollback

`npx wrangler delete` removes the Worker; nodes keep failing harmlessly
until the heartbeat timer is disabled. No production path depends on it.
