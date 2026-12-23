# Archived operator captures (summary)

This page is the retained record of a private working directory that an
agent created during implementation work on 2026-11-29, first in a temp
folder and then copied into the repo as `plank-private/` for review. The working copy was removed after review. The operator archive outside this checkout still held the November images and points on 23 December. This
summary keeps the durable facts in plain language. Raw private data was
deliberately not copied here: passwords, tokens, raw IP/MAC addresses,
database contents, original files, and container image binaries. For
current state, the linked reference pages are authoritative, not this
archive.

## OpenBranch backup points

Two production points were captured from `pve-mini` LXC 108
(`openbranch-prod`, PostgreSQL 16, database `openbranch_prod`) with
`pg_dump` in custom format as one consistent snapshot. Each point holds
`database.dump`, `roles.sql`, `originals.tar`, `references.tsv`,
`guests.tar`, `runtime.tar`, `ingress.tar`, `images.tsv`, and
`manifest.txt` with SHA-256 checksums.

| Item | Point 1 | Point 2 |
|---|---|---|
| Capture window (UTC) | 2026-11-29 14:07:53–14:08:18 | 2026-11-29 16:12:47–16:12:58 |
| Database dump start | 14:07:58 | 16:12:49 |
| Originals check | Active references sampled before and after, matched by SHA-256 | Same method |
| Extra manifest fields | — | Capture budget 1024 MiB, stream timeout 900 s |

Recorded verification at capture time: 9 artifacts verified, 10 active
database references and 10 originals matched, and an isolated restore
passed in 4 seconds including a write transaction and the `/blog` read.
The book's [backup and DR](../concepts/backup-and-dr.md) page records the
same results and the procedure in [recovery](../how-to/recovery.md).
Both points used identical application images:

| Container | Image digest |
|---|---|
| `openbranch-prod-db-1` | `postgres@sha256:0e5e5e1396de5a66a215a3b4b8e3fc87fb0a62ed4b353586c7be13cd20622536` |
| `openbranch-prod-web-1` | `openbranch-candidate-32552e1-web@sha256:b5f46e810900a24f37e027b9a3bf9df5b6650e0fc98f0cab0b3f3b7d78da6998` |
| `openbranch-prod-worker-1` | `openbranch-candidate-32552e1-worker@sha256:66513762ee9d21405eb1aa8810db227bece386d80ca964a5322470638f471d8a` |

File checksums (SHA-256). Rows marked `same` were identical in both
points; the database dump, roles, ingress tar, and manifest differ
because each point was captured separately:

| Artifact | Point 1 | Point 2 |
|---|---|---|
| `database.dump` | `23cf7657530dce05adfc6f21700a7366155df59a9e69c9535a0ed1af4a43c059` | `6d8b834b2a3459d05f7b1bf40d1cb577c487c5183978ff6b073ec970fd187407` |
| `roles.sql` | `f7cb2344195dbb2e737fc3a334e2dad42c18ccc6997d3455ed717f1915bf60d1` | `e432275491f2a5eeb64c3e8aed6fc346e7a010d82966792b8a083c10616af33b` |
| `originals.tar` | `bf9ceb5ef674a60b9d3f067cf0277c0b1fc982e76c9f188d6ea69163574c05b5` | same |
| `references.tsv` | `129b9ea8e1bf474a613e408a620aff98236edd66678802de00331f3acab81dea` | same |
| `guests.tar` | `84bb8a39fa681899e91162f618e07589f353b793bfd21f3747cdbfc6b7607af6` | same |
| `runtime.tar` | `abad20ba6ab7157585d16b2e5ebf7bb8fe66503bb6864f3426d5dc05c4900bb9` | same |
| `ingress.tar` | `77708d325bc1401f44f211f0051bd58f3c329a7062e35b6c152bbdd8d5d7e65a` | `00ce29e79d7ad5e3000420f780436e80de427e7028f364812711ba7e35a3cfe3` |
| `images.tsv` | `64ce848acd5ca2aa9669242ac515bcc2e93949a953b3041b4b0933011116ec46` | same |
| `manifest.txt` | `1ad26558a3f797b0ca08b2e9357b2b52f8632667c789e46a61065e02ab291a3a` | `7cf58ef43077ad63f26a12bc2e640af5ae4ac89d20833a7fa801ed39bfeb1254` |

The 2026-11-29 record states a checksum-verified copy of the production
point also exists on Ryzen. That record was not re-verified when the raw
directory was deleted.

## Discovery evidence logs (2026-11-29)

One full discovery log per hypervisor (`pve-mini`, `pve-hp-ryzen`,
`pve-lenovo-m920q`), collected with the repo discovery script. Each log
covers, in order: time, identity, hardware, CPU, PCI, disks, SMART
health, mounts, LVM, RAID, ZFS, version, kernel, cluster, HA, storage,
backup and replication jobs, node status and day RRD, addresses, routes,
bridges, network mode, Ethernet, firewall, nftables, Tailscale, guest
list, and per-guest config/status/RRD. Lenovo's cluster section exited
with code 2, as expected for a standalone node. The distilled findings
live in [hardware](hardware.md), [hypervisors](hypervisors.md),
[storage](storage.md), [network](network.md), and
[workloads](workloads.md).

Five Terraform plan JSON files recorded the OpenBranch adoption and
retirement rehearsals (format 1.2, Terraform 1.15.3):

| File | Resource changes |
|---|---|
| `adoption-updated.json` | 7 changes: 2 update, 3 no-op, 2 delete, 2 create |
| `new-true.json` | 5 changes: 2 update, 3 no-op |
| `new-false.json` | 5 changes: 1 update, 4 no-op |
| `old-retirements-true.json` | 5 changes: 2 update, 3 no-op |
| `old-retirements-false.json` | 5 changes: 1 update, 4 no-op |

Conclusions from these plans are recorded in
[configuration drift](configuration-drift.md) and the
[Terraform migration](../how-to/terraform-migration.md) page.

## Guest configuration snapshots (2026-11-29)

- Mini configuration bundle: `storage.cfg` plus LXC configs for guests
  100, 106, and 108. All unprivileged Debian on `vmbr0` with 512 MiB
  swap. Gateway 100: 2 cores, 2048 MiB, 16 GiB root, static address,
  start on boot. Staging 106: 3 cores, 4096 MiB, 20 GiB root, DHCP, no
  start on boot. Production 108: 3 cores, 6144 MiB, 128 GiB root, DHCP,
  start on boot.
- Gateway bundle: current Caddyfile plus two dated pre-change copies
  from 2026-11-28, and the `cloudflared.service` unit.
- Staging and production bundles: each guest's `/opt/openbranch-*`
  directory with compose files (secrets files not copied here), a legacy
  publication cutover SQL file, and a restore folder holding 9 originals
  and `wisdomtree.dump`. Production also kept its origin service unit.

These snapshots are historical. Current allocations and status are in
[workloads](workloads.md).

## Canada probe and restore logs

Three Canada public-read samples on 2026-11-29 all passed (HTTP 200,
TLS verified, expected marker present, cache `DYNAMIC`): 14:13:27 UTC
in 0.67 s, 14:14:30 UTC in 0.70 s, and 14:15:33 UTC in 0.32 s. The
restore lab log records the 14:25:34 UTC verification of the first
production point (9 artifacts, 10 references, 10 originals) and the
4-second isolated restore.

## Grafana edge candidate

The candidate Caddyfile differs from the live one in one route: it
replaces the public Grafana reverse proxy with a 404 response. All other
routes are unchanged (media, drive, OpenBranch relay, retired `wt`
410 response, and the same security headers). The two JSON files are
adapted/running forms of the same configurations. Closing the public
Grafana route remained an open approval item in
[network](network.md); the candidate was not shown as deployed.

## Small files and bundles

- An Ansible bundle snapshot of the playbooks and inventory as of the
  capture time; superseded by the repo.
- Root checksum files for the bundle artifacts (state, configs, images).
- An operator notes file with console credentials and addresses for two
  hosts. **Deliberately not migrated:** it contained passwords and
  private addresses. Those values were deleted with the raw directory;
  SSH key access is unaffected.
- A connection inventory for the three hypervisors. Not migrated;
  endpoints can be recreated from Tailscale status.
- Terraform state and variables copies. Byte-identical duplicates of
  `terraform/nodes/node-mini1/` (verified by SHA-256), which remains the
  canonical state location.
- Installer lab: two copies of the same Proxmox VE 9.2 ISO and a
  provisioning fixture. Re-downloadable; the real provisioning tooling
  lives in `infra/bootstrap/`.
- Container image tarballs (web, db, worker). Binaries deleted; exact
  digests are preserved in the backup point table above.
- Dead-man heartbeat tokens generated on 2026-12-11 before any Worker
  deployment. Deleted; regenerate new tokens at deploy time. No other
  copy exists in this repo.

## Status of this archive

Raw operator directory deleted by operator decision on 2026-12-11 after
this summary was written. Current-state pages linked above supersede
the snapshots described here.
