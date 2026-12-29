# Check a site

Discovery reads the hosts without changing them. It checks each host name
and saves private logs on your workstation. Only your account can read them.

Use the [private connection file](../getting-started/setup.md#check-a-live-site)
you tested earlier. Pick one site, Vietnam (`vn`) or Canada (`ca`).

```sh
just discover vn /absolute/path/to/connections.yml
just discover ca /absolute/path/to/connections.yml
```

## Review the results

1. Record the UTC time, Git revision and Terraform state serial.
2. Check each command's exit status. A standalone host may report missing
   Corosync configuration. SMART skips sleeping disks. Mark skipped or
   unsupported disks as unknown.
3. Compare running guests, resource use and disks with the [inventory](../inventory/overview.md),
   Terraform state and Ansible groups. Record [differences](../reference/configuration-drift.md).
4. Record the backup schedule, latest successful copy and last tested restore separately.

Keep raw logs outside Git. Remove private addresses, MACs, serial numbers,
peer details and guest configuration before adding dated results to the
[evidence index](../reference/discovery-evidence.md).

## Check network paths

Use Ansible's raw module with an explicit host. Test both directions.

- For Tailscale, run `tailscale ping --c=3 --timeout=3s --until-direct=false <peer>`.
- On the Vietnam LAN, send eight ICMP pings between known hosts.
- Record any first-probe delay separately. For transfer tests, use a known
  static endpoint and limit the rate and duration.

The GPU host is outside the discovery group. Check it separately when it's online.

## Sources to check

| Scope | Main sources |
| --- | --- |
| Physical and network | DMI, CPU and PCI enumeration, disk/controller inventory, SMART, ethtool, IPv4/IPv6 routes, bridge, firewall and Tailscale state |
| PVE and storage | PVE version/kernel, cluster and HA status, LVM/ZFS, mounts, datastore status, backup and replication GETs |
| Guests and ownership | Local PVE guest list, config, current status and day RRD. Compare with the chosen state snapshot and Ansible groups |
