# Network isolation

Ryzen is the first deployment target. The initial change adds an internal
bridge called `vmbr20` with no physical uplink or configured management
address. Keep Proxmox management, Tailscale and Mini production on their
existing paths. Use the Proxmox console to configure OPNsense initially.

## Connection policy

These are target rules. Check the live routes and origin ports before
moving a workload.

| Source | Destination | Allowed traffic |
|---|---|---|
| Test guest | OPNsense staging interface | DHCP and DNS |
| Test guest | Internet | HTTPS for approved operational needs |
| Staging | Mini production, Proxmox management, backup and monitoring networks | Block |
| Approved admin device | Proxmox and Grafana | Existing private Tailscale paths |
| Grafana | Ryzen Prometheus and Alertmanager | TCP 9090 and 9093 via the existing private path |
| Mini ingress | OpenBranch production origin | Existing web path only. Confirm the reverse SSH relay before changing rules |
| OpenBranch web and worker | PostgreSQL in the same environment | TCP 5432 with separate database roles |
| GitHub-hosted Actions | Deployment endpoint | Separate staging credentials. Require administrator approval and credentials for production |

Apply default deny to traffic between zones. Put internal destination
blocks before broad internet rules. Include LAN, management, tailnet and
other routed prefixes. Keep IPv6 blocked in the test zone until equivalent
rules are verified. Guests on the same bridge can communicate directly,
so use separate bridges or guest firewall rules where isolation is needed.

## Deployment and checks

1. Confirm Ryzen is reachable through verified SSH and that the Proxmox
   console is available. Check the OPNsense VM, its NIC assignments, and
   live routes before choosing a staging subnet. The bridge playbook
   stops if a bridge with the same name already belongs to another setup.
2. Run the playbook from the repository root with the private inventory.

   ```sh
   ansible-playbook -i infra/inventory/hosts.yml \
     -i plank-private/node-connections.json \
     infra/ansible/playbooks/configure-ryzen-isolation.yml --check
   ```

   Repeat without `--check` to create the bridge. The playbook brings up
   only the test bridge.
3. Attach OPNsense LAN and a disposable guest to the test bridge. Apply
   the policy before attaching any existing workload. Check DHCP, DNS
   and approved HTTPS from the guest. Check that the same guest cannot
   reach known Proxmox, production, monitoring or backup endpoints.
4. Stop OPNsense and check that Mini production and Ryzen management
   are still reachable. Start it again and confirm test guest recovery.
5. Record CT 106's original NIC settings and move it only after these
   checks pass. Verify OpenBranch, CI/CD, mail and monitoring. Restore
   those original settings via the Proxmox console if a check fails.
   Production changes require administrator approval.

### Remove the test bridge

To remove the test bridge, detach its guests, run `ifdown vmbr20`, then
remove `/etc/network/interfaces.d/plank-isolation`.

## Deployment status

On December 12, both nodes appeared offline in Tailscale. SSH to both
tailnet addresses timed out. Ryzen's recorded LAN address was also
unreachable. The bridge playbook and rule matrix are prepared. The live
bridge, OPNsense rules and staging cutover are pending.

## Verify addresses after a rack move

Run `just network-reconcile` from the repository root. The command uses
the private JSON inventory by default. It tries MagicDNS, tailnet IPs,
known LAN addresses and LAN neighbors already present in the local
neighbor table. It checks the existing SSH key, node name and uplink MAC
before reporting an address. It also checks the public OpenBranch blog.

Review the printed inventory proposal before applying it. Keep the SSH
host key alias and associated Ansible SSH option when moving to MagicDNS.
Use the reported last-seen LAN address as a fallback. The desired static
address remains a separate setting. If the node is unreachable, check its
console or find its IP in the router's DHCP leases using the recorded MAC.
Use DHCP reservations for stable LAN addresses where the router supports
them.
