# Monitoring stack (monitoring-01)

Prometheus + Grafana for the Vietnam site, running as Docker containers in
LXC 103 (`monitoring-01`) on pve-mini. This directory is the reproducible
source for that stack: the running deployment in `/opt/monitoring` on
the guest was captured into Git on 2026-12-11 with secrets externalized
and the host LAN address replaced by the `pve-mini` name
(`extra_hosts: host-gateway` in the compose file).

| Piece | Source |
|---|---|
| `docker-compose.yml` | Pinned images exactly as running (prometheus v2.51.0, grafana 10.4.1) |
| `prometheus/prometheus.yml` | Running scrape config (self + pve-mini node/smartctl) |
| `grafana/provisioning/` | Datasource + file dashboard provisioning |
| `grafana/dashboards/` | Exported from the running Grafana database (Node Exporter Full, SMARTctl Exporter Dashboard) |
| `.env` (guest only) | `GF_SECURITY_ADMIN_PASSWORD` — never committed |

Deploy or refresh on the guest:

```sh
# from a checkout of this repo, on monitoring-01:
cp -r apps/monitoring/* /opt/monitoring/
# keep the existing guest .env (admin password) and data dirs untouched:
#   /opt/monitoring/.env            (0600)
#   /opt/monitoring/prometheus/data/
#   /opt/monitoring/grafana/data/  (kept for history; see note below)
cd /opt/monitoring && docker compose up -d
```

Notes:

- The running Grafana stores its two dashboards in its database. The JSON
  files here are exports of the same dashboards. On first deploy of this
  layout, file-provisioned copies (same UIDs) take over from the database
  copies; delete the database copies afterwards if duplicates appear.
- This stack predates the shared monitoring templates in
  `infra/ansible/playbooks/files/monitoring/`. Migrating this guest to
  the templated configuration is a separate, deliberate step; until then
  both definitions exist and this directory describes what is actually
  running.
- Prometheus port 9090 is available on guest loopback and inside the
  Compose network. Grafana uses its existing LAN port behind Mini's
  Tailscale Serve proxy. The public Caddy route returns 404.

See [Watchman alerts in Grafana](watchman/README.md) for the alert dashboard and private data source setup.
