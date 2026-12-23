# Security remediation

Keep audit evidence and credential values outside Git. The changes below
are historical records. Recheck current access before relying on them.

## Access review

Check local secret file permissions, API token scope and expiry, SSH
login methods and MFA enrollment. Verify a second admin session and
console access before changing login rules. Test replacement credentials
before revoking old ones. A clean Git scan cannot rule out disclosure
through logs, local files or external services.

## Verified changes on Mini and Ryzen

| Item | Change | Check |
|---|---|---|
| Public Grafana | CT 100 returns 404 for the former public Grafana hostname. The [Caddy block](https://github.com/WillGle/homelab/blob/main/infra/ingress/grafana-private.caddy) records the desired route | The public health URL returned 404. Production and static HTTPS routes returned 200 |
| Private alert triage | Tailscale Serve reaches Grafana. Mini forwards Grafana requests to Ryzen over Tailscale. Grafana has the two data sources and the triage dashboard. Ryzen Alertmanager uses the private Grafana links | Both Ryzen endpoints were ready from the Grafana container. Alertmanager loaded the new config |
| Mini Prometheus | CT 103 publishes 9090 on loopback. Grafana can still reach Prometheus on the Compose network | LAN access was refused. Local and Docker network readiness checks passed |
| Root SSH | Mini and Ryzen require a key for root SSH. The [Ansible playbook](https://github.com/WillGle/homelab/blob/main/infra/ansible/playbooks/harden-root-ssh.yml) records the policy | SSH config passed validation. A new key-based SSH session succeeded on each host |
| Grafana admin password | Replaced the old password. Compose reads the replacement from a private file | The old password returned 401. The new password opened the dashboard and both data source APIs |

## Password rotation on December 11

| Account | Result |
|---|---|
| Mini and Ryzen Proxmox root | Replaced both passwords and verified each new password through the local Proxmox API. Root SSH uses keys |
| Guest root accounts | Replaced the passwords on Mini CTs 100, 102, 103 and 104. Root password authentication remains locked on Mini CT 108 and Ryzen CT 106 |
| Production and staging databases | Replaced the owner, web and background-job passwords on staging and production. Tested old and new passwords over the Compose network. Both environments served their public route after the restart |
| Production and staging workload administrator | Reset the single administrator account in each environment through the supported account command. Both new passwords reached the required password-change screen. Previous admin sessions were revoked |
| Auxiliary service accounts | Rotated the administrator, API and database passwords for the file-browser, media, registry, source-control, file-storage and identity services. Verified each new login or API credential and confirmed old administrator credentials failed. Exact values and per-service detail remain in the private rotation record |

The private rotation bundle is named in
`plank-private/security/latest-password-rotation`. Grafana has a separate
private password file in the same directory. Never put either file in Git.

## Work still open

1. Replace the Cloudflare Tunnel token and mail app passwords at their
   providers. Install each replacement, verify tunnel health or mail
   delivery, and revoke the previous credential.
   Coordinate password resets for the production and staging workload
   user accounts through the account recovery flow.
2. Limit SSH and Proxmox access to approved admin devices in Tailscale.
   Verify access from an approved device before tightening the policy.
3. Test a Grafana upgrade from a private copy of its data. Set up MFA
   with account recovery and verify access before promotion.
4. Address workload session expiry, admin MFA and the authorization
   items in the remediation guide. Verify fixes on Ryzen staging before
   production deployment.
5. Review DNS, security headers, unused routes and network separation.
   Alert delivery and an isolated production restore passed on December 23.
   Test Grafana recovery separately.
