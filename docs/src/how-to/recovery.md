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

The capture requires the expected filesystem, an 11 GiB free-space reserve
plus its aggregate capture budget, and fewer than 30 points. Set
`OPENBRANCH_CAPTURE_MAX_MIB` and `OPENBRANCH_CAPTURE_STREAM_SECONDS` on the
receiver for the measured dataset and link. Defaults are 1024 MiB for one
complete capture and 900 seconds per stream. Capture rejects changed file
references, changed running images or mismatched originals. Failed captures
remove their partial files. Review retention at the 30-point limit and
keep a known-good point before pruning. The private receiver stores
production credentials and user data.

For a scheduled receiver, use a newly generated dedicated Ed25519 key.
After approval, run `install-openbranch-capture-key.yml` on Mini, passing
`openbranch_capture_public_key` as the absolute path to its public key.
The play installs a root-owned read dispatcher and an OpenSSH
`restrict,command=...` entry in the host-local secondary key file.
Set `OPENBRANCH_CAPTURE_IDENTITY` to
the receiver's private key path (0600). Verify the expected read streams
and rejection of arbitrary commands with that key. Require a delivered
failure notification before scheduling.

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
the DB-backed public Blog page over loopback. Separately, it restores the
exact worker image and checks extraction queue startup. The three containers
share an isolated namespace with no external interface or published port.
Fixture passwords are local. The rehearsal leaves production secrets and
gateway unused and removes disposable containers and scratch data.
For an actual recovery, recover the environment, ingress token and origin
credentials from the sealed config archives. Reset role passwords by the
approved credential procedure before permitting application traffic.

**VERIFIED · 2026-11-29 lab run.** The 14:07:58 UTC point was 17m36s old
when verification began. It took 7 seconds including the preflight and 4
seconds after resolving images. The restored database matched all 10
file references and the DB-backed read succeeded. Host provisioning,
transfer, gateway recovery, credential retrieval and public traffic
switching are additional steps in site recovery.

**VERIFIED · worker rehearsal.** On the operator's local Docker engine,
the same point restored the database and web checks again in five seconds
after image resolution. The exact worker image reached extraction queue
readiness in a further two seconds.

**VERIFIED · 2026-11-29 16:12:49 UTC production point.** The earlier ingress
archive lacked the dedicated relay account's authorized key. Capture now
includes the private relay authorization and SSH daemon configuration.
Point creation and sealing verify that the archived public key matches the
gateway's authorization for the loopback listener. The fresh point passed
all nine artifact checks, ten originals checks and three OCI identity
checks. Its isolated PostgreSQL and web restore took six seconds after
image resolution. Worker readiness took one more second. The archived
Caddy OpenBranch route passed a separate loopback test with a disposable
backend, including forwarded reads and HTTP-to-HTTPS redirect. A full
gateway rebuild, SSH reconnection, Tunnel recovery and Lenovo restore
remain pending.

### Encrypted Canada copy

Use an operator-approved `age` recipient file. Store the corresponding
private identity separately from Lenovo, the production site, and the
normal backup receiver. Ensure an authorized recovery operator can
retrieve an offline copy and confirm that it derives the expected public
recipient. Keep the printed ciphertext SHA-256 in that private recovery
record. Encrypt on the operator receiver before transferring sensitive
runtime or ingress archives.

```sh
bash infra/ansible/playbooks/files/seal-openbranch.sh \
  /private/openbranch-prod-POINT /private/image-archive /private/age-recipients /private/sealed
```

The destination must be mode 0700. The command checks the point's age,
capture manifest and gateway relay configuration. It also verifies all
three OCI archives against the captured running image identities. It publishes one
immutable `.tar.age` file and reports the ciphertext digest. For an
approved copy, use `copy-openbranch-ca.yml` from `infra/ansible`, the
canonical inventory and the private connection overlay. Pass
`openbranch_sealed_point` as the absolute path and
`openbranch_sealed_sha256` as its recorded digest. Target only
`pve-lenovo-m920q`. Its receiver is `/var/lib/plank-recovery` on
`/dev/mapper/pve-root`. Transfer expects up to 512 MiB, a 16 GiB free-space
reserve plus staging space, and throttles SFTP to 2,048 kbit/s. Budget
about 25 minutes for this point at that cap, plus overhead. Publication
uses an atomic hard link after verifying the staged digest. Any existing
point must match the expected digest. Retention and deletions are
operator-owned.

For an approved isolated recovery guest, copy the ciphertext out of the
Lenovo host-only directory. Compare its SHA-256 to the independently
stored one before decryption. In an owner-only scratch directory in that
guest, use `age --decrypt --identity /private/recovery-identity` to decrypt
and unpack with `tar --no-same-owner --no-same-permissions`. Verify both
`SHA256SUMS` and `images.SHA256SUMS`, then pass the extracted directory as
both arguments to the isolated restore command above. Remove the
decrypted scratch and offline identity from the disposable guest after
recording checks and durations. Recover live ingress and rotate
production credentials only during a separately approved promotion.

**VERIFIED · local encrypted restore rehearsal.** The production point and
three image archives yielded a 385,384,504-byte ciphertext in six seconds.
With a disposable identity and the local image cache, decryption through
verified web and worker readiness took 15 seconds. The restored point
matched all nine capture artifacts, ten original file references, and
three captured image identities. An attempted duplicate preserved the
original ciphertext. Operational key custody, transfer, and Lenovo
restore remain gated.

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
