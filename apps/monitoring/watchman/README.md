# View Watchman alerts in Grafana

Use Grafana on Mini CT 103 for alert triage. Prometheus on Ryzen stores
metrics and evaluates rules. Alertmanager on Ryzen groups alerts and sends
email. Grafana queries these services for charts, active alerts and silences.

## Connect the data sources

CT 103 could not reach the Ryzen monitoring listeners in the live check.
Set up a private route from the Grafana container to Ryzen before
installing the data sources. The public Grafana hostname still responds.
Verify private access and permissions before adding Watchman data.

1. Set `PLANK_WATCHMAN_PROMETHEUS_URL` and
   `PLANK_WATCHMAN_ALERTMANAGER_URL` in the Grafana container environment
   to the private endpoints. Check `/-/ready` for each endpoint from
   inside the Grafana container.
2. Copy `datasources.example.yml` into Grafana's datasource provisioning
   directory as `watchman.yml`. Restart Grafana and check both data sources.
   Leave the existing local Prometheus as the default.
3. Import `alert-triage.json` or install it through the file dashboard
   provider. In Grafana Alerting, select **Ryzen Alertmanager** to see
   alerts and silences. Limit silence permissions to operators.
4. Add `dashboard_url` and `alerts_url` to the relevant Prometheus rule
   annotations using the verified private Grafana URLs. The email
   template displays these links when present. Use dashboard UID
   `plank-alert-triage` for the dashboard link.

Probe HTTP status `0` means the probe received no HTTP response. Check
the probe logs and the network path. A missing CVE or backup series
leaves the panel empty. Check the stale-scan and missing-backup alerts
before treating empty panels as healthy.

## Mini transport

Mini forwards CT 103 requests to the Ryzen Tailscale addresses using
[the systemd proxy unit](systemd/plank-grafana-proxy@.service). Use
`/etc/plank/grafana-prometheus.env` and `/etc/plank/grafana-alertmanager.env`
on Mini. Each file sets `LISTENER` and `UPSTREAM`. Bind to the Mini LAN
address using socat's `range` option to accept connections from the CT
103 address only. The deployed ports are 19090 and 19093. The upstream
ports on Ryzen are 9090 and 9093 over Tailscale.

Use a separate instance of the same unit for the Grafana web proxy.
Bind it to Mini loopback on port 13030 and point it to CT 103 port 3000.
Tailscale Serve forwards tailnet HTTP port 8443 to this loopback port.
HTTPS Serve requires an extra setting in the Tailscale admin console.

The live Grafana container already mounts `/etc/grafana/provisioning`.
Use `dashboard-provider.yml` in its `dashboards/` subdirectory and
`alert-triage.json` under `plank-watchman-dashboards/` to add the dashboard
without changing the container mounts. Set `alert_grafana_url` in the
private Watchman Ansible variables to put its private links in email.
