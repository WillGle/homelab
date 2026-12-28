# How it works

Two small computers in Vietnam share the work. **Mini** serves live traffic.
**Ryzen** runs test versions of applications and gives me somewhere to
practice restoring backups.

Both run Proxmox, which lets me divide each machine into virtual machines
and containers. Terraform creates the guests I manage as code. Ansible
configures them.

## Opening OpenBranch

1. Your browser connects to Cloudflare over HTTPS.
2. Cloudflare sends the request through a tunnel to Mini.
3. Caddy, the web server on Mini's gateway, reads the hostname and forwards the request through a relay to OpenBranch.
4. OpenBranch reads its data from PostgreSQL and returns the page.

The gateway and OpenBranch run in separate containers on the same computer.
If Mini goes offline, both go down. Ryzen gives me a place to restore a
backup, but it doesn't take over automatically.

[Where I want to take the lab next](workspace.md)
