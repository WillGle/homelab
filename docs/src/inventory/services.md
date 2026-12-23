# Service catalog

Baseline from 2026-12-11. Guest allocations and disk presence checked on 2026-12-23. Edit `infra/inventory/catalog.yml` and run `just inventory-build`.

Services on the same guest share its limits. Ports describe listeners. Check firewall rules before assuming access. A dash means no recorded dependency.

| Service | Host and guest | vCPU / RAM / root (GiB) | Pool / disk | Access | Depends on |
| --- | --- | --- | --- | --- | --- |
| excalidraw | pve-mini / draw (111) | 1 / 1 / 8 | mini-sata / corsair | Loopback 8080 via gateway 13111. Public editor at draw.gleworks.io.vn | ingress |
| draw-files | pve-mini / draw (111) | 1 / 1 / 8 | mini-sata / corsair | Loopback 8081 via gateway 13112. Cloudflare Access enabled. Owner test pending | ingress |
| ingress | pve-mini / gateway (100) | 2 / 2 / 16 | mini-sata / corsair | Cloudflare Tunnel to Caddy on 80 for static sites and proxy routes. SSH relay on loopback 13080 | — |
| openbranch | pve-mini / production (108) | 3 / 6 / 128 | mini-sata / corsair | openbranch.link via relay to loopback 3000. PostgreSQL on Docker 5432 | ingress |
| openbranch-stage | pve-hp-ryzen / stage (106) | 2 / 4 / 20 | local-lvm / evo | Loopback 3000 | — |
| runner | pve-mini / runner (102) | 2 / 3 / 20 | mini-sata / corsair | SSH 22. No runner registered for Homelab or OpenBranch | — |
| grafana | pve-mini / metrics (103) | 2 / 2 / 20 | mini-sata / corsair | Guest port 3000. Mini also serves 8443 on Tailscale | prometheus |
| prometheus | pve-mini / metrics (103) | 2 / 2 / 20 | mini-sata / corsair | Loopback 9090 | — |
| navidrome | pve-mini / media (104) | 1 / 1.5 / 10 | mini-sata / corsair | Guest port 4533 | — |
| music-upload | pve-mini / media (104) | 1 / 1.5 / 10 | mini-sata / corsair | Guest port 8080 | — |
| opencloud-stage | pve-hp-ryzen / platform (110) | 2 / 4 / 40 | local-lvm / evo | SSH to loopback 9431 | — |
| opencloud-sso | pve-hp-ryzen / platform (110) | 2 / 4 / 40 | local-lvm / evo | SSH to loopback 9441 | kanidm |
| forgejo | pve-hp-ryzen / platform (110) | 2 / 4 / 40 | local-lvm / evo | SSH to loopback 3300 | kanidm |
| zot | pve-hp-ryzen / platform (110) | 2 / 4 / 40 | local-lvm / evo | SSH to loopback 5050 | — |
| kanidm | pve-hp-ryzen / platform (110) | 2 / 4 / 40 | local-lvm / evo | SSH to loopback 8443 | — |
| watchman | pve-hp-ryzen | Host | See host | Prometheus and Alertmanager on Tailscale 9090 and 9093 | — |
| blackbox | pve-hp-ryzen | Host | See host | Loopback 9115 | — |
| smtp-relay | pve-hp-ryzen | Host | See host | Loopback 1465 | — |

See [guest volumes](compute.md), [network paths](network.md) and [backup coverage](../concepts/backup-and-dr.md).
