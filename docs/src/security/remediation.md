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
| Public Grafana | CT 100 returns 404 for the former public Grafana hostname. The [Caddy block](https://github.com/WillGle/homelab/blob/main/infra/ingress/grafana-private.caddy) records the desired route | The public health URL returned 404. OpenBranch and Gleworks returned 200 |
| Private alert triage | Tailscale Serve reaches Grafana. Mini forwards Grafana requests to Ryzen over Tailscale. Grafana has the two data sources and the triage dashboard. Ryzen Alertmanager uses the private Grafana links | Both Ryzen endpoints were ready from the Grafana container. Alertmanager loaded the new config |
| Mini Prometheus | CT 103 publishes 9090 on loopback. Grafana can still reach Prometheus on the Compose network | LAN access was refused. Local and Docker network readiness checks passed |
| Root SSH | Mini and Ryzen require a key for root SSH. The [Ansible playbook](https://github.com/WillGle/homelab/blob/main/infra/ansible/playbooks/harden-root-ssh.yml) records the policy | SSH config passed validation. A new key-based SSH session succeeded on each host |
| Grafana admin password | Replaced the old password. Compose reads the replacement from a private file | The old password returned 401. The new password opened the dashboard and both data source APIs |

## Password rotation on December 11

| Account | Result |
|---|---|
| Mini and Ryzen Proxmox root | Replaced both passwords and verified each new password through the local Proxmox API. Root SSH uses keys |
| Guest root accounts | Replaced the passwords on Mini CTs 100, 102, 103 and 104. Root password authentication remains locked on Mini CT 108 and Ryzen CT 106 |
| OpenBranch PostgreSQL | Replaced the owner, web and worker passwords on staging and production. Tested old and new passwords over the Compose network. Both sites served `/blog` after the restart |
| OpenBranch administrator | Reset the single administrator account in each environment through the supported account command. Both new passwords reached the required password-change screen. Previous admin sessions were revoked |
| File Browser | Replaced the admin password. Verified the new login and confirmed the default password was rejected |
| Navidrome | Replaced the password for the single administrator. The new credential authenticated to the Subsonic API |
| Zot | Replaced the registry password. The API accepted the new password and rejected the old one. The scheduled scanner ran with the new password |
| Forgejo | Replaced both staging local passwords. Both new passwords reached the required password-change screen. Kanidm sign-in uses separate credentials |
| OpenCloud | Reset the embedded admin password on both Ryzen instances. Both web entry points responded after restart. Reset the workstation test instance separately. Its WebDAV endpoint rejected the old password and processed the new password past authentication |
| Kanidm | Recovered the `idm_admin` and `stage-sso` accounts and authenticated to Kanidm with both new passwords |

The private rotation bundle is named in
`plank-private/security/latest-password-rotation`. Grafana has a separate
private password file in the same directory. Never put either file in Git.

## Work still open

1. Replace the Cloudflare Tunnel token and Gmail app passwords at their
   providers. Install each replacement, verify tunnel health or mail
   delivery, and revoke the previous credential.
2. Coordinate password resets for the six production and seven staging
   OpenBranch user accounts through the account recovery flow.
3. Limit SSH and Proxmox access to approved admin devices in Tailscale.
   Verify access from an approved device before tightening the policy.
4. Test a Grafana upgrade from a private copy of its data. Set up MFA
   with account recovery and verify access before promotion.
5. Address OpenBranch session expiry, admin MFA and the authorization
   items in the remediation guide. Verify fixes on Ryzen staging before
   production deployment.
6. Review DNS, security headers, unused routes and network separation.
7. Test Grafana recovery separately. The December 23 checks covered alert delivery and an isolated OpenBranch restore.
