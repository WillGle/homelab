# Incident response and recovery

**Purpose and scope.** Owns triage, local recovery, geographic failover and
failback. The capture and disposable restore commands are implemented. The
site recovery procedure is **PROPOSED**. Execute mutating recovery steps only
during an authorized incident or rehearsal. See [failure matrix](../concepts/reliability.md#failure-scenario-matrix)
and [backup contract](../concepts/backup-and-dr.md).

## OpenBranch backup and isolated restore

On an operator-controlled receiver, create a private mode 0700 directory on
an approved filesystem. Check the mount source with `findmnt -T`. Pass the
known mount and source explicitly. The receiver uses its default SSH key or
agent and verifies the host key under the `pve-mini` alias. Keep artifacts
out of Git.

```sh
just backup vn /private/connections.ini /mounted/private/openbranch /mounted /dev/expected-device
just verify-backup /mounted/private/openbranch/openbranch-prod-POINT
just backup-status /mounted/private/openbranch/openbranch-prod-POINT
```

The capture passes when the filesystem matches, at least 11 GiB is free,
fewer than 30 points exist, each stream fits 64 MiB and the final checks pass.
It publishes a complete point under a new name. A changed live file-reference
set, changed images or unmatched data aborts the capture. Retry when the
condition clears. The capture includes production credentials and references
to user data. SSH protects transfer. Restrict disk access and encrypt any
approved copy outside the receiver's trust boundary.

For an isolated operator rehearsal, verify the private image archive
checksums. Run the restore with the archive directory. It resolves the
exact Docker image identities and loads any missing image:

```sh
cd /private/image-archive
sha256sum -c images.SHA256SUMS
cd /path/to/homelab
bash tests/reliability/restore-openbranch.sh /mounted/private/openbranch/openbranch-prod-POINT /private/image-archive
```

The rehearsal uses a disposable PostgreSQL 16 instance and the captured web
image ID. It restores roles and data, compares recovered file references to
the verified originals, exercises a rolled-back database write, and checks
the DB-backed public Blog page over loopback. The two containers share an
isolated namespace with no external interface or published port. Fixture
passwords are local. The rehearsal leaves production secrets, gateway and
workers unused and removes the two disposable containers and scratch data.
For an actual recovery, recover the environment, ingress token and origin
credentials from the sealed config archives. Reset role passwords by the
approved credential procedure before permitting application traffic.

**VERIFIED · 2026-11-29 lab run.** The 14:07:58 UTC point was 17m36s old
when verification began. It took 7 seconds including the preflight and 4
seconds after resolving images. The restored database matched all 10
file references and the DB-backed read succeeded. Host provisioning,
transfer, gateway recovery, credential retrieval and public traffic
switching are additional steps in site recovery.

## Incident procedure

1. Record the first bad external sample in UTC. Check public HTTPS from an independent network, then UI/API reachability, the reverse forward, app readiness, PostgreSQL and storage. Establish the affected layer and identify which origin can write.
2. Choose in-place repair when data is intact and the outage permits it. Before restoring or changing ingress, fence the previous writer using independently verified isolation. If control or fencing cannot be confirmed, keep the candidate isolated and escalate.
3. Select a checksum-verified consistent point. Calculate its age at the failure timestamp. Confirm destination capacity, host credentials, archived configuration and access to secrets. Use Ryzen for the local path if capacity is confirmed. Use Canada only with an approved usable copy and independent edge access.
4. Restore into an isolated guest. Verify PostgreSQL restoration, sample originals, application read/write acceptance against isolated data, worker state, application configuration and connector/reverse-forward readiness. Prevent job or email side effects during rehearsal.
5. After verification, fencing and approval, switch the reviewed proxied
   DNS record to the separate Canada tunnel. Keep the previous record.
   Test DNS, TLS and expected application behavior from outside the
   affected site. Confirm a single write-capable origin, observe errors
   and record elapsed service recovery and recovered point.
   [Edge policy](../decisions/ADR-008-edge-free-only.md)
6. For rollback before new writes, retain isolation and restore the previous route only to a healthy, verified sole writer. Once the recovery site has accepted writes, freeze or fence it, capture a final consistent transfer, restore and validate Vietnam, then return ingress and check single-writer operation again.

## Production failure and recovery flow

**PROPOSED · incident decision and site boundaries.** The local isolated
validation path is implemented. Live gateway recovery and Canada promotion
still require rehearsals. Branch labels describe trigger conditions.

```mermaid
flowchart TB
    E["External detection"] --> T["Triage and identify writer"]
    T --> F["Fence prior writer if activating a replacement"]
    F -->|"Local failure, viable survivor"| R
    F -->|"Vietnam lost, approved off-site copy"| C
    subgraph VN["Vietnam site"]
        M["Mini · in-place repair or failback target"]
        R["Ryzen · proposed guest restore<br/>Operator isolated restore implemented"]
    end
    subgraph CA["Canada site"]
        C["Lenovo · isolated geographic restore<br/>BLOCKED_APPROVAL"]
    end
    T -->|"In-place safe"| M
    R --> V["Validate data, app and ingress"]
    C --> V
    M --> V
    V -->|"Verified sole writer"| U["Expose route and verify externally"]
    V -->|"Failed gate"| H["Keep isolated and escalate"]
    U -->|"After geographic recovery"| B["Freeze and transfer new writes"]
    B --> M
```
