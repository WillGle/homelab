# Shared monitoring configuration

One source of truth for Prometheus scrape config, rules, Alertmanager
routing, blackbox modules and Grafana provisioning, rendered per site by
Ansible from the canonical inventory plus the private connection overlay
(hypervisor tailnet endpoints come from `hostvars.ansible_host`).

| Piece | Used by |
|---|---|
| `templates/prometheus.yml.j2` | CA monitoring guest (v2), Ryzen watchman, VN monitoring server |
| `templates/alertmanager.yml.j2` | Same; email receiver only when SMTP vars are provided |
| [`monitoring/templates/plank-email.tmpl`](templates/plank-email.tmpl) | Alertmanager email subject and HTML. Ansible installs it at `/etc/prometheus/plank-email.tmpl` |
| `rules/*.yml` | All Prometheus servers (host, services/burn-rate, watcher, backup) |
| [Blackbox template](../../templates/monitoring/blackbox.yml.j2) | Canada uses IPv6 and Ryzen uses IPv4. Both disable protocol fallback. |
| `pve-textfile-collector.sh` | Every hypervisor via `configure-node-monitoring` |
| `deadman-heartbeat.sh` + systemd units | Every hypervisor when `deadman_enabled` |
| `grafana/` | Provisioning + dashboards, copied to each Grafana host at deploy |

Private values (SMTP password, dead-man tokens) never enter this
repository: copy `private-vars.example.yml` outside Git and pass it as the
optional vars argument to `just configure-nodes`, `just configure-watchman`
or `just configure-ca-monitoring ... <vars>` (with `monitoring_v2: true`
added for the CA guest).

## Reproduce the email format

Keep the Alertmanager template and receiver configuration together in
Git. With the existing private connection inventory and SMTP variables,
`just configure-watchman /private/connections.yml /private/monitoring.yml`
installs the template and configures the Ryzen receiver. The Canada
monitoring playbook does the same when `monitoring_v2` is enabled.
Credentials and recipient addresses stay in the private inputs.

To preview the HTML without sending email, run from this directory on a
machine with Alertmanager's `amtool` installed:

```sh
amtool template render --template.glob='templates/plank-email.tmpl' \
  --template.type=html --template.data=templates/plank-email.example.json \
  --template.text='{{ template "plank.email.html" . }}' > /tmp/plank-alert-preview.html
```

Known limits at this stage:

- The Canada guest is IPv6-only: it scrapes the Lenovo host over vmbr0
  IPv6 and the public endpoints, while the Ryzen watchman covers Vietnam
  hypervisor metrics over the tailnet. Joining the guest to the tailnet
  (userspace mode, `tailscale_authkey` in the private vars) switches its
  scrape scope to all hypervisors over tailnet IPv4.
- Alertmanager 0.28 (Debian) cannot dial implicit TLS directly, hence the
  loopback socat relay (`plank-smtp-relay.service`) in front of
  Cloudflare SMTP submission on both alert paths.

- Peer-Prometheus scraping is optional (`peer_prometheus_targets`). Guest
  monitoring servers are not scrapeable across sites with current tailnet
  routing; hypervisor exporters plus blackbox probes and the dead-man
  Worker cover host/service/watcher health in the meantime.
- The VN monitoring guest (`monitoring-01`) runtime is operator-owned;
  inspect it before applying these templates there. The CA guest uses the
  apt-service pattern of `configure-ca-monitoring.yml`, as does the Ryzen
  watchman on the host.
- Grafana dashboards are versioned here; copying them to a Grafana host is
  a deploy-time step (provisioning path `/var/lib/grafana/dashboards`).

Offline checks: render the templates with
`ansible-playbook --syntax-check` plays, validate rules with
`promtool check rules`, configs with `promtool check config`, and
Alertmanager with `amtool check-config` on a host that has the packages.

On Lenovo, `just configure-nodes ca <private-inventory>` installs both
exporters and enables them at boot. The default listeners use Lenovo's
tailnet IPv4 on TCP 9100 and 9633. Set `node_exporter_ca_ipv6` only when a
local scraper needs an additional IPv6 listener.

`NodeDown` means Prometheus could not scrape Node Exporter for two
minutes. Check the target's last error in Prometheus. A refused connection
calls for checking the listener and service on the target. Compare scrape
duration with the timeout when Prometheus reports a deadline error.
