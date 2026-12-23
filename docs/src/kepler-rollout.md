# Kepler rollout with OpenBranch online

Keep the customer service on Mini throughout this rollout. Build new services
on Ryzen, test with disposable data and switch one application at a time.
The existing hosts share a site. A host or network failure can still cause
an outage. This plan covers planned changes.

## Recovery point verified on 23 December 2026

Ryzen captured CT 108 from 04:37:32 to 04:37:42 Vietnam time.
The PostgreSQL dump started at 04:37:34 (22 December, 21:37:34 UTC).
The first successful timer point was `openbranch-prod-20261222T213742896787638Z`.
Use the newest verified point on the receiver during an incident.

| Check | Result |
|---|---|
| Capture | Nine artifacts passed SHA-256 checks. All nine active database references matched nine originals. The image list and file references stayed stable during capture. |
| Recovery files | The point includes PostgreSQL data, roles, originals, image identities, guest configuration, runtime files and ingress configuration. Treat it as confidential. |
| Operator copy | `backups/current` points to the verified directory. Keep this directory out of Git. |
| Ryzen copy | `/srv/openbranch-backups/production/current` points to the same version. The checksum list and all nine artifacts matched after transfer. |
| Recovery images | Ryzen holds the three verified archives in `/srv/openbranch-backups/production/images-20261222`. The previous prelaunch export and checksum are in `history/`. |
| Isolated restore | All three image archives passed checks. PostgreSQL, a rolled-back write and the web blog passed in 6 seconds after image loading. The worker connected to the recovered queue in 1 more second. |
| Live check | The public blog returned HTTP 200. Web, worker and database had 11 days of uptime. PostgreSQL reported healthy. |

The restore test used the point fetched back from Ryzen and no external network. It did not
rebuild the public gateway or measure a full site recovery. No customer data
went to Canada. Writes after the database snapshot need a newer point.
The November record lists ten references. This capture has nine. Check the
application history before discarding older versions.

## Rules for every change

1. Record the Git revision, exact image digests, current route and rollback
   command. Keep private values in the operator store. Lock deployments so
   two changes cannot touch the same service at once.
2. Before each production change, take a fresh [recovery point](how-to/recovery.md#openbranch-backup-and-isolated-restore).
   Verify age, checksums, references and ingress. Keep the previous version
   until the new one passes an isolated restore. Stop on any mismatch.
3. Record 15 minutes of normal latency, HTTP status, database health, queue
   activity, available RAM and storage. Probe the public blog from outside
   Vietnam and the origin from inside the guest every 30 seconds during
   the change and for 30 minutes afterward. Check for expected page content.
4. Stop on a failed customer request, unhealthy database, failed authentication
   check, unexpected write or sustained resource pressure. Confirm the
   failure from a second path. Revert the last change immediately if related.
   Keep the old service running until the checks pass. Watch for 24 hours
   before the next shared infrastructure change.
5. Never restore an old database over live writes to reverse a deployment.
   Keep a single production writer. If data integrity is in doubt, isolate
   the affected change, preserve both datasets and follow the
   [recovery procedure](how-to/recovery.md).
6. Save sanitized results in the change record. Record the start and end,
   target, previous version, checks, rollback outcome and next decision.

## Placement and limits

| Location | Role during rollout | Initial budget |
|---|---|---|
| Mini | Keep CT 100, CT 108, their relay and customer storage in place. Keep the stopped CT 106 rollback copy. | No new guests. Running guest limits already total 15.5 GiB. |
| Ryzen | Keep staging CT 106, stopped restore CT 107 and staging VM 110. Create separate unprivileged guests for the services below. | 22.4 GiB usable RAM. Running guests have 8 GiB assigned. |
| Lenovo | Check public availability without customer credentials. | No customer data or production secrets. |
| GPU station | Keep outside the production path. | No required capacity. |

| Proposed Ryzen guest | vCPU | RAM GiB | Disk GiB |
|---|---:|---:|---:|
| OpenBao | 1 | 1 | 8 |
| Kanidm | 1 | 1 | 8 |
| Glance | 1 | 0.5 | 8 |
| Loki | 2 | 2 | 32 |

These are starting limits. Check actual peaks before creating each guest.
The new guests would bring running RAM limits to 12.5 GiB. Starting CT 107
would raise that to 16.5 GiB. For a full Mini recovery, pause staging and
other optional services first. Keep at least 160 GiB of physical storage
free for the gateway and production roots. Check thin pool metadata, host
filesystem space and backup growth separately. Test that the remaining
capacity can run the gateway and production together.

## P0. Protect the current service and define the application format

- Refresh guest and disk inventory on both sites. Identify guests by host
  and VMID. Compare the two CT 106 records before selecting any target.
- Check the operator SSH alias against the pinned Mini host key. The
  December capture used the alias from the private connection inventory.
  Make the scheduled job use that verified identity.
- Schedule daily online captures with a restricted SSH key. Check each
  point before switching the current pointer. Alert on failure and on a
  point older than 24 hours. Test the alert and confirm delivery.
- Define app.yml fields for owner, environment, target, image digest,
  resource limits, routes, access, secret references, volumes, health
  checks and recovery. Generate inventory from these fields. Reject duplicate
  routes, unresolved references and production targets in staging jobs.
- Run Terraform plans against new resources only. Keep CT 100 and CT 108
  outside adoption. Reject any unexpected replacement, deletion or host
  network change.

**Pass when** a scheduled capture, a restore and a failure notification
have all been demonstrated. The first timer capture and restore passed on 23 December. The operator confirmed receipt of the failure and recovery test emails.
**Rollback** disables the new schedule and returns to verified manual capture.

### P0 change record

On 23 December, the operator started with revision `c02f811` plus local
changes. From 04:18:55 to 04:33:55 ICT, 31 checks passed. The slowest
request took 35 ms inside CT 108 and 991 ms from Canada. The operator
took a fresh point at 04:31 before installing the restricted capture key.
The key passed the allowed read and rejected an arbitrary command.

The first scheduled attempt at 04:35 stopped before reading customer data.
The service saw a bind mount inside the systemd sandbox. The receiver now
checks the exact bind path and backing device. The next run passed at 04:37.
A new missing-data rule initially fired before the first sample arrived.
The rule now requires two hours of continuous absence. Both backup alerts
cleared. Prometheus reported success and the correct database timestamp.

The rollout changed no customer route, image or database schema.
See the [operator checklist](https://github.com/WillGle/homelab/blob/main/infra/rollout/README.md) for rollback.
At 05:08 ICT the 30-minute check passed. The 62 samples covering the
change boundary and observation period showed no failures. The slowest
requests took 40 ms on Mini and 966 ms from Canada. At 05:16:25 ICT the Canada check returned an error. The origin returned
200 and the database and worker were healthy. The collector discarded the
failure details. A customer outage could not be confirmed or ruled out.
The next Canada sample passed at 05:16:55. Both public paths passed on
recheck. A second Canada check failed at 07:14:55. The next sample
passed at 07:15:25. At 09:00 the operator verified both public paths and
started a separate check that repeats public reads after each new failure.
The operator session ended and left a 64-second gap before the 09:32:59
sample. Monitoring resumed under the operator's systemd user manager.
At 09:37:59 the Canada probe timed out (curl exit 28) without an HTTP
status. Mini returned 200 and the database and worker were healthy.
Canada returned 200 on a separate check at 09:38:08 and Ryzen returned
200 at 09:38:10. The next regular sample passed at 09:38:29. A separate
Canada probe began measuring DNS, TCP, TLS and first-byte times at
09:39:29. It cannot identify the cause of the earlier timeout.
Keep all failed samples and the gap. Require 24 continuous hours from the
first successful sample after the last failure or gap before another shared change.
At 11:32:29 ICT the Canada probe timed out (curl exit 28) without an HTTP
status. Mini returned 200 with a healthy database and worker. A confirmation
check returned 200 from Canada at 11:32:39 and from Ryzen at 11:32:40.
The next regular sample passed at 11:32:59, so the continuous window
restarted at that sample and the earliest next decision is 24 December
at 11:32:59 ICT. The collector was set to expire before that decision.
The operator prepared a controlled handoff through a private wrapper that
waits for the existing collector process to exit, acquires the journal
lock and starts the next collector on the same append-only log. Only one
writer is active. The independent Draw file service changed at 11:14:16.
The 30-minute guard check after 11:44:16 included the failed 11:32:29
sample and did not pass. The public Draw editor, OpenBranch blog and
gateway page returned 200, anonymous file access returned 403 at the file
service, and the failed sample remains preserved. On 23 December the user
changed the Draw requirement: the editor only needs drawing and exporting
`.excalidraw` files to the user's device, with no server-side storage and
no long-lived session. The legacy file service and its Cloudflare Access
application are scheduled for removal after the P0 gate. Keep the legacy
`/srv/draw` volume and `/var/backups/kepler-draw` archives for old recovery
points.

## P1. Deploy OpenBao privately

**Current decision.** Prepare the isolated server. Leave it sealed and
uninitialized until separate custodians have provided their public keys.
The operator tested OpenBao 2.7.4 with TLS and a private Raft volume in a
disposable container. Before and after a restart, the server was sealed and
uninitialized. Docker reported no external network or published port.
The TLS directory was read-only. The offline Terraform plan creates CT 120 on Ryzen.
No production identity or secret has moved.

- Create a dedicated Ryzen guest with persistent storage. Allow management
  only from approved private clients. Enable TLS and audit logging.
- Initialize once. Store unseal shares and recovery instructions outside
  the cluster with separate custodians. Keep emergency Proxmox access
  independent of OpenBao and Kanidm.
- Create separate policies for staging and production. Give each app only
  its own paths. Use short-lived credentials. Keep secrets out of Compose
  files, Git, CI logs and Terraform state.
- Use a disposable service to test access, denial across apps, rotation,
  a sealed restart and snapshot recovery on an isolated guest.

**Pass when** the test app recovers and an unrelated app cannot read its
secrets. **Rollback** removes the test integration. Existing credentials
remain in place until each consumer has passed its own restart test.

## P2. Deploy Kanidm and test private file access

- Leave VM 110 as staging. Create a separate production identity guest.
  Verify DNS control, the TLS chain, issuer and callback URLs before
  publishing any sign-in route. Keep administration private.
- Enroll an administrator with a passkey and test emergency access.
  Create separate OIDC clients and groups for each service. Restore a
  Kanidm backup in isolation before adding users.
- Test Forgejo and OpenCloud with dummy accounts. Draw stores no
  server-side files: verify the public editor exports to the user's device
  and `/files/*` returns 404 with no Cloudflare Access application.
- Test anonymous drawing and export to a local device. Verify `/files/*`
  returns 404 at the edge and origin, the relay exposes only the editor
  port, and no Draw Cloudflare Access application or long-lived session
  exists. Keep the legacy 1 GiB volume and old archives for recovery.

**Pass when** the Draw no-storage checks and the remaining identity checks
pass and a sign-in outage leaves the public editor and OpenBranch reachable.
**Rollback** restores the previous identity client configuration and keeps
Draw file storage disabled.

## P3. Automate Docker Compose releases

- Use Ansible to install Docker, prepare volumes, render private runtime
  files and start a pinned release. Validate Compose and disk capacity
  first. Run the same play twice to check for unintended changes.
- Use GitHub Actions for validation, image tests and release records.
  Use a private deployment runner or operator pull for trusted revisions.
  Keep production credentials away from pull request jobs.
- Start with a disposable app. Run the candidate on a separate loopback
  port, test health, then switch its route. Keep the prior digest and
  configuration available.

**Pass when** a failed candidate leaves the current app reachable and a
rollback drill recovers the previous release. **Rollback** selects the
old port and digest and stops only the failed candidate.

### Local rollback drill on 23 December 2026

Run `bash tests/integration/rollout/release-smoke.sh` on a disposable Docker
host with ports 18950 to 18952 free. The second Ansible run made no changes.
A failed health check returned 404 and the proxy kept serving blue. After
green passed, Caddy switched to green and back to blue. Blue still served
requests after green stopped. The test checked two distinct image IDs and
verified the selected route after restarting the proxy on each slot.
A connection reset during startup cleared on retry. This test checks route
persistence. It does not prove uninterrupted service during a proxy restart.

The staging drill on Ryzen VM 110 passed on 23 December 2026 from 11:35:28
to 11:36:09 ICT using `release-compose.yml` in `/opt/kepler/staging` on
ports 18950 to 18952. The first blue run changed 3 tasks and the second
changed 0. The failed green candidate returned 404 and left blue reachable.
The green candidate passed, the route switched from blue to green and
persisted across a gateway restart. Rollback switched back to blue and
stopped only green; blue stayed reachable and persisted across another
gateway restart. The drill used two distinct pinned Caddy image digests
and cleaned up its disposable containers, release directory and network
while leaving the existing platform services untouched.

## P4. Automate routing, monitoring and backup

- Read the existing Cloudflare records and Tunnel configuration. Resolve
  missing API permissions before enabling writes. Limit the token to the
  required zone and account. Compare generated routes with the live set.
- Test a disposable hostname first. Validate the complete Caddy configuration
  and reload it gracefully. Preserve the OpenBranch host, relay, TLS and DNS.
  Check both new and existing routes after every reload.
- Register Prometheus targets. Deploy Loki with bounded retention and Alloy
  with filters for credentials and customer content. Test alert delivery
  from an independent host. Confirm logs stop growing at the configured limit.
- Use Restic for encrypted copies of verified exports and service snapshots.
  Keep keys separate. Start with dummy data. Test a restore and a missing
  target mount. Do not prune earlier customer points during migration.

**Pass when** DNS, HTTPS, private access, alerts and a restored sample all
pass. **Rollback** restores the saved Caddy configuration and changed DNS
records, then disables the affected collector or job.

## P5. Publish the private Glance dashboard

Add service links, health and backup age. Keep tokens, admin endpoints and
customer details out of public responses. Verify private access from an
approved device and denial from outside the tailnet.

**Pass when** links work and a dashboard outage leaves applications usable.
**Rollback** removes only the dashboard route.

## P6. Move existing applications one at a time

On 23 December the Ryzen receiver passed the read-only checks in
[restore-preflight.sh](https://github.com/WillGle/homelab/blob/main/infra/rollout/restore-preflight.sh).
CT 107 was stopped with no network interface. The operator repeated the
isolated restore locally with network checks. All nine references matched.
The database and blog passed in seven seconds after image loading. The
worker was ready one second later. A full rehearsal on CT 107 is pending.

1. Start with a disposable staging service, then media and the
   remaining staging tools. Draw needs no server-side data move because
   drawings stay on the user's device; keep the legacy volume and archives
   until no old recovery point is needed. Verify data, authentication and
   rollback after each move. Keep each old volume until its replacement is
   verified.
2. Rehearse OpenBranch on an isolated Ryzen target. Disable outbound mail,
   external jobs and production callbacks. Restore the exact images and
   compare database references, originals, blog content and worker readiness.
3. Keep production in place unless a release requires a change. For a web
   release, run the candidate against a compatible schema on a separate
   port. Use additive migrations only. Keep one active worker consumer
   during handover. Drain requests before retiring the old web process.
4. Switch the web route with a validated reload. Check real reads and an
   approved synthetic transaction. Revert the route and worker version on
   failure. Defer destructive schema changes until the rollback window closes.
5. If a database move or incompatible migration is required, stop here.
   Prepare a separate replication and cutover plan with measured lag,
   write fencing and a tested reverse path. A dump alone cannot preserve
   writes made during a live migration.

**Pass when** all application checks pass, the public probes remain healthy
and the next scheduled recovery point restores successfully. Keep emergency
access and recovery independent of Ryzen.
