# Read-only integration checks

`just test-live vn /absolute/path/to/connections.yml` checks each always-on host in
VN. Run the same command with `ca` for Canada. The play verifies SSH identity,
a local Proxmox API read, datastore listing, the management bridge and Tailscale
status. This proves controller access and basic operational visibility.
Use the [discovery runbook](../../docs/src/how-to/discovery.md) to inspect leases,
routes, SMART, backup and replication jobs and to sample overlay paths.

`just probe-openbranch /private/connections.ini` checks the public database-backed
Blog path from Lenovo over native IPv6. The sample reports response validation,
TLS, Cloudflare cache status and latency. `just backup-status POINT` checks a
private production point's integrity and 24-hour age limit. No PR job contacts
a site.
