# Read-only integration checks

`just test-live vn /absolute/path/to/connections.yml` checks each always-on host in
VN. Run the same command with `ca` for Canada. The play verifies SSH identity,
a local Proxmox API read, datastore listing, the management bridge and Tailscale
status. This proves controller access and basic operational visibility.
Use the [discovery runbook](../../docs/src/how-to/discovery.md) to inspect leases,
routes, SMART, backup and replication jobs and to sample overlay paths.

External HTTPS, DNS and backup freshness need an approved endpoint and freshness
specification before becoming automated assertions. No PR job contacts a site.
