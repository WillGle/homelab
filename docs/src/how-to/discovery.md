# Read-only infrastructure discovery

## Collect one site at a time

Run discovery from a controller with verified SSH host keys and access
to the existing private management paths. The overlay supplies endpoints by
canonical identity. The discovery play verifies the remote host name and
writes mode-0600 logs under a private temporary directory.

```sh
just discover vn /absolute/path/to/connections.yml
just discover ca /absolute/path/to/connections.yml
```

## Review the results

1. **Run details.** Record UTC time, checkout and Terraform state serial. Keep private logs out
   of Git and review per-section exit statuses. Standalone PVE reports no
   Corosync configuration through a nonzero exit. SMART polling uses
   `-n standby`. A skipped or unsupported device remains unknown.
2. **Redaction.** Review PVE GETs and system output. Redact management addresses, MACs,
   serials, peer details and guest configuration before publishing observations.
   Record provenance and timestamps in the [evidence index](../reference/discovery-evidence.md).
3. **Network paths.** Revalidate overlay paths with three `tailscale ping --c=3 --timeout=3s
   --until-direct=false <peer>` samples per direction. Use eight bounded
   ordinary ICMP samples between the known Vietnam LAN endpoints. Run these
   through Ansible raw against an explicit inventory host. Record first-probe
   outliers separately. Use a known static endpoint and explicit rate and time
   caps for any transfer sample.
4. **Configuration drift.** Compare the recorded guest configurations, status and RRD with Terraform
   state addresses and declared Ansible groups. Review [configuration
   drift](../reference/configuration-drift.md) and [plan actions](terraform-migration.md).
   Only read running guests when confirming application status. Record intended
   backup schedule, observed recovery point and verified restore separately.
5. **GPU host.** Collect specialized-compute facts when the node is already available. Its
   documented CPU and GPU are represented in inventory and it is outside the
   discovery target group.

## Sources to check

| Scope | Main sources |
| --- | --- |
| Physical and network | DMI, CPU and PCI enumeration, disk/controller inventory, SMART, ethtool, IPv4/IPv6 routes, bridge, firewall and Tailscale state |
| PVE and storage | PVE version/kernel, cluster and HA status, LVM/ZFS, mounts, datastore status, backup and replication GETs |
| Guests and ownership | Local PVE guest list, config, current status and day RRD. Compare with the chosen state snapshot and Ansible groups |
